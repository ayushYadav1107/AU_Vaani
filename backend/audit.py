"""Audit trail: one record per call plus every event in it. SQLite, masked values only.

One connection is kept open in write-ahead-log mode, so an event costs microseconds instead of a disk flush. If the
machine loses power, the last moments may be missing, but the file stays consistent; a server crash loses nothing.
"""
import json
import re
import sqlite3
import threading
import time
from contextlib import contextmanager

from .config import AGENT_AHT_MIN, AUDIT_DB, HANDOFF_SAVED_MIN

_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS calls (
  call_id TEXT PRIMARY KEY, started_at REAL, ended_at REAL, caller_masked TEXT,
  customer_ref TEXT, verified INTEGER DEFAULT 0, languages TEXT, intents TEXT,
  outcome TEXT, escalation_reason TEXT, department TEXT, summary TEXT, turns INTEGER DEFAULT 0,
  control_blocks INTEGER DEFAULT 0, avg_turn_ms REAL
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT, ts REAL, kind TEXT, label TEXT,
  status TEXT, detail TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_call ON events(call_id);
"""

_LONG_DIGITS = re.compile(r"\d{5,}")


SMALL_TALK = {"affirm", "deny", "greet", "goodbye", "repeat", "slower", "faster", "hold", "language", "identity"}
LIVE_FOR = 900  # seconds; a call still open after this was left behind
NOTABLE = {("control", "blocked"), ("escalation", "warn"), ("kb", "ok"), ("kb", "warn"), ("tool", "warn")}  # shown in the live feed


def _ranked(counts):
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))


def scrub(value):
    """Last line of defence: no run of 5+ digits is ever written to the audit log."""
    if isinstance(value, str):
        return _LONG_DIGITS.sub(lambda m: "•" * (len(m.group()) - 4) + m.group()[-4:], value)
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return value


class Audit:
    def __init__(self, path=AUDIT_DB):
        self.path = str(path)
        self._db = sqlite3.connect(self.path, timeout=10, check_same_thread=False)  # every use goes through _conn()
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        with self._conn() as c:
            c.executescript(SCHEMA)
            # Live calls are kept in memory, so any still open here belong to a server that has stopped.
            c.execute("UPDATE calls SET outcome='ended' WHERE outcome='in_progress'")

    @contextmanager
    def _conn(self):
        """The shared connection, one thread at a time; commits on success, rolls back on error."""
        with _lock, self._db:
            yield self._db

    def start_call(self, call_id, caller_masked):
        with self._conn() as c:
            c.execute("INSERT INTO calls(call_id, started_at, caller_masked, outcome) VALUES (?,?,?,?)",
                      (call_id, time.time(), caller_masked, "in_progress"))

    def event(self, call_id, kind, label, status="info", detail=None):
        with self._conn() as c:
            c.execute("INSERT INTO events(call_id, ts, kind, label, status, detail) VALUES (?,?,?,?,?,?)",
                      (call_id, time.time(), kind, scrub(label), status, json.dumps(scrub(detail or {}), ensure_ascii=False)))

    def update_call(self, call_id, **fields):
        if not fields:
            return
        fields = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in fields.items()}
        cols = ", ".join(f"{k}=?" for k in fields)
        with self._conn() as c:
            c.execute(f"UPDATE calls SET {cols} WHERE call_id=?", (*[scrub(v) for v in fields.values()], call_id))

    def list_calls(self, limit=200):
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM calls ORDER BY started_at DESC LIMIT ?", (limit,))]

    def get_call(self, call_id):
        with self._conn() as c:
            call = c.execute("SELECT * FROM calls WHERE call_id=?", (call_id,)).fetchone()
            events = [dict(r) | {"detail": json.loads(r["detail"] or "{}")}
                      for r in c.execute("SELECT * FROM events WHERE call_id=? ORDER BY id", (call_id,))]
        return {"call": dict(call) if call else None, "events": events}

    def transfers(self, limit):
        """The latest transferred calls, and when an agent took or closed each: {(call id, label): time}."""
        with self._conn() as c:
            rows = [dict(r) for r in c.execute("SELECT * FROM calls WHERE outcome='transferred' AND ended_at IS NOT NULL ORDER BY ended_at DESC LIMIT ?", (limit,))]
            marks = {(r["call_id"], r["label"]): r["ts"] for r in c.execute("SELECT call_id, label, MIN(ts) ts FROM events WHERE kind='desk' GROUP BY call_id, label")}
        return rows, marks

    def stats(self, since=0.0):
        """Everything the dashboard shows, worked out from the log itself. `since`: only calls started after this time.

        Only conversations that ran to an end count towards the rates. A call whose page was closed, or that was cut off by a
        server restart, has no end time; one in which the caller never spoke says nothing about Vaani. Both are counted apart.
        """
        # ponytail: reads every event of the period on each request; fine for thousands, add running totals for more
        with self._conn() as c:
            calls = [dict(r) for r in c.execute("SELECT * FROM calls WHERE started_at >= ? ORDER BY started_at", (since,))]
            events = [dict(r) for r in c.execute("SELECT e.* FROM events e JOIN calls c ON c.call_id = e.call_id WHERE c.started_at >= ? ORDER BY e.id", (since,))]
        by_call, count = {}, lambda d, k: d.__setitem__(k, d.get(k, 0) + 1)
        for e in events:
            by_call.setdefault(e["call_id"], []).append(e)
        spoke = {e["call_id"] for e in events if e["kind"] == "caller"}
        over = [c for c in calls if c["outcome"] != "in_progress"]
        done = [c for c in over if c["ended_at"] and c["call_id"] in spoke]

        outcomes, langs, transfers, journeys = {}, {}, {}, {}
        asked_again = {cid: sum(e["kind"] == "dialog" and e["label"].startswith("Low confidence") for e in evs) for cid, evs in by_call.items()}
        for c in done:
            count(outcomes, c["outcome"])
            for lang in json.loads(c["languages"] or "[]"):
                count(langs, lang)
            if c["escalation_reason"]:
                count(transfers, c["escalation_reason"])
            need = next((i for i in json.loads(c["intents"] or "[]") if i not in SMALL_TALK), "unknown")
            j = journeys.setdefault(need, {"intent": need, "calls": 0, "resolved": 0, "transferred": 0, "ended": 0, "turns": 0, "asked_again": 0})
            j["calls"] += 1
            j[c["outcome"]] += 1
            j["turns"] += c["turns"] or 0
            j["asked_again"] += asked_again.get(c["call_id"], 0)
        for j in journeys.values():
            j["avg_turns"] = round(j.pop("turns") / j["calls"], 1)

        intents, refused, sources = {}, {}, {"rules": 0, "llm": 0}
        unanswered, activity, last_said, checks = [], [], {}, {"events_checked": len(events), "data_before_verification": 0, "actions_without_yes": 0, "long_numbers": 0}
        verified, agreed, actions, cited = set(), set(), 0, 0
        for e in events:
            cid, kind, status, label, detail = e["call_id"], e["kind"], e["status"], e["label"], json.loads(e["detail"] or "{}")
            checks["long_numbers"] += bool(_LONG_DIGITS.search(label) or _LONG_DIGITS.search(" ".join(str(v) for v in detail.values() if isinstance(v, str))))
            if kind == "caller":
                last_said[cid] = (label, detail.get("lang"))
            elif kind == "nlu":
                if label.startswith("LLM"):
                    sources["llm"] += 1
                else:
                    count(intents, label.split(" ")[0])
                    sources["rules"] += not label.startswith("unknown")
            elif kind == "auth" and label == "Caller verified":
                verified.add(cid)
            elif kind == "tool" and status == "ok":
                checks["data_before_verification"] += cid not in verified
            elif kind == "confirm" and "token confirmed" in label:
                agreed.add(cid)
            elif kind == "action" and "executed" in label:
                checks["actions_without_yes"] += cid not in verified or cid not in agreed
                agreed.discard(cid)
            elif kind == "action":
                actions += 1
            elif kind == "control" and status == "blocked":
                count(refused, label.split(":")[-1 if label.startswith("Blocked:") else 0].strip())
            elif kind == "kb" and status == "ok":
                cited += 1
            if (kind == "kb" and status == "warn") or (kind == "dialog" and label.startswith("Low confidence")):
                text, lang = last_said.get(cid, ("", None))
                unanswered.append({"call_id": cid, "text": text, "lang": lang, "why": "not in the files" if kind == "kb" else "not understood"})
            if (kind, status) in NOTABLE or (kind == "auth" and label == "Caller verified") or (kind == "action" and "verified" in label):
                activity.append({"ts": e["ts"], "call_id": cid, "kind": kind, "label": label, "status": status})

        n, resolved, transferred = len(done), outcomes.get("resolved", 0), outcomes.get("transferred", 0)
        turn_ms = [c["avg_turn_ms"] for c in done if c["avg_turn_ms"]]
        live = [c for c in calls if c["outcome"] == "in_progress" and time.time() - c["started_at"] < LIVE_FOR]
        return {
            "total_calls": n,
            "resolved_by_vaani": resolved,
            "containment_pct": round(100 * resolved / n, 1) if n else 0.0,
            "transferred": transferred,
            "abandoned": outcomes.get("ended", 0),
            "cut_off": sum(1 for c in over if not c["ended_at"]),
            "never_spoke": sum(1 for c in over if c["ended_at"] and c["call_id"] not in spoke),
            "live": [{"call_id": c["call_id"], "started_at": c["started_at"], "caller_masked": c["caller_masked"], "verified": c["verified"],
                      "language": last_said.get(c["call_id"], (None, None))[1]} for c in live],
            "control_blocks": sum(refused.values()),
            "avg_turns": round(sum(c["turns"] or 0 for c in done) / n, 1) if n else 0.0,
            "avg_turn_ms": round(sum(turn_ms) / len(turn_ms), 1) if turn_ms else 0.0,
            "intents": _ranked(intents),
            "languages": _ranked(langs),
            "escalation_reasons": _ranked(transfers),
            "block_reasons": _ranked(refused),
            "understood_by": sources | {"asked_again": sum(asked_again.values())},
            "journeys": sorted(journeys.values(), key=lambda j: -j["calls"]),
            "unanswered": unanswered[:-9:-1],
            "activity": activity[:-25:-1],
            "checks": checks,
            "effort": {
                "handled_end_to_end": resolved,
                "actions_completed_and_verified": actions,
                "kb_answers_with_citation": cited,
                "warm_transfers_with_summary": transferred,
                "transfers_already_verified": sum(1 for c in done if c["outcome"] == "transferred" and c["verified"]),
                "agent_minutes_saved_est": round(resolved * AGENT_AHT_MIN + transferred * HANDOFF_SAVED_MIN, 1),
                "assumptions": {"agent_aht_min": AGENT_AHT_MIN, "handoff_saved_min": HANDOFF_SAVED_MIN},
            },
        }

    def clear(self):
        with self._conn() as c:
            c.execute("DELETE FROM events")
            c.execute("DELETE FROM calls")
