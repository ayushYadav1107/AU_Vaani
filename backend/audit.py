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

    def stats(self):
        with self._conn() as c:
            calls = [dict(r) for r in c.execute("SELECT * FROM calls WHERE outcome != 'in_progress'")]
            block_reasons = {}
            for r in c.execute("SELECT label FROM events WHERE kind='control' AND status='blocked'"):
                name = r["label"].split(":")[-1 if r["label"].startswith("Blocked:") else 0].strip()
                block_reasons[name] = block_reasons.get(name, 0) + 1
            blocks = sum(block_reasons.values())
            actions = c.execute("SELECT COUNT(*) FROM events WHERE kind='action' AND label LIKE 'Outcome verified%'").fetchone()[0]
            kb_cited = c.execute("SELECT COUNT(*) FROM events WHERE kind='kb' AND status='ok'").fetchone()[0]
            intents = {}
            for r in c.execute("SELECT label FROM events WHERE kind='nlu'"):
                name = r["label"].split(" ")[0]
                if name == "LLM":
                    continue
                intents[name] = intents.get(name, 0) + 1
            unresolved = {}
            for r in c.execute("SELECT escalation_reason FROM calls WHERE escalation_reason IS NOT NULL"):
                unresolved[r[0]] = unresolved.get(r[0], 0) + 1
        langs, outcomes = {}, {}
        for call in calls:
            for lang in json.loads(call["languages"] or "[]"):
                langs[lang] = langs.get(lang, 0) + 1
            outcomes[call["outcome"]] = outcomes.get(call["outcome"], 0) + 1
        n = len(calls)
        resolved = outcomes.get("resolved", 0)
        turn_ms = [c["avg_turn_ms"] for c in calls if c["avg_turn_ms"]]
        return {
            "total_calls": n,
            "resolved_by_vaani": resolved,
            "containment_pct": round(100 * resolved / n, 1) if n else 0.0,
            "transferred": outcomes.get("transferred", 0),
            "abandoned": outcomes.get("ended", 0),
            "control_blocks": blocks,
            "avg_turns": round(sum(c["turns"] or 0 for c in calls) / n, 1) if n else 0.0,
            "avg_turn_ms": round(sum(turn_ms) / len(turn_ms), 1) if turn_ms else 0.0,
            "intents": dict(sorted(intents.items(), key=lambda kv: -kv[1])),
            "languages": langs,
            "escalation_reasons": unresolved,
            "block_reasons": dict(sorted(block_reasons.items(), key=lambda kv: -kv[1])),
            "effort": {
                "handled_end_to_end": resolved,
                "actions_completed_and_verified": actions,
                "kb_answers_with_citation": kb_cited,
                "warm_transfers_with_summary": outcomes.get("transferred", 0),
                "transfers_already_verified": sum(1 for c in calls if c["outcome"] == "transferred" and c["verified"]),
                "agent_minutes_saved_est": round(resolved * AGENT_AHT_MIN + outcomes.get("transferred", 0) * HANDOFF_SAVED_MIN, 1),
                "assumptions": {"agent_aht_min": AGENT_AHT_MIN, "handoff_saved_min": HANDOFF_SAVED_MIN},
            },
        }

    def clear(self):
        with self._conn() as c:
            c.execute("DELETE FROM events")
            c.execute("DELETE FROM calls")
