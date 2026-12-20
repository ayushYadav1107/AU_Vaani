"""SIMULATED core-banking interface over synthetic or organiser-provided dummy data.

This is NOT a real bank integration. Every response carries "simulated": True.
Only the control layer (control.py) is allowed to call this module.
"""
import copy
import random
import string
import threading
import time
from datetime import date

from . import data_loader
from .config import SIMULATED_BANK_LATENCY_MS


class ServiceUnavailable(Exception):
    pass


class MockBank:
    def __init__(self, latency=True, synthetic=False):
        self.synthetic = synthetic  # ignore a provided Excel file
        self._lock = threading.Lock()
        self.latency = latency
        self.outage = False
        self.reset()

    def reset(self):
        customers, transactions, source = data_loader.load(self.synthetic)
        with self._lock:
            self.source = source
            self._customers = {c["cif"]: copy.deepcopy(c) for c in customers}
            self._by_mobile = {c["mobile"]: c["cif"] for c in customers if c.get("mobile")}
            self._tx = {}
            for t in transactions:
                self._tx.setdefault(t["account_number"], []).append(t)
            for lst in self._tx.values():
                lst.sort(key=lambda t: t.get("date") or "", reverse=True)

    # --- helpers -------------------------------------------------------
    def _wait(self):
        if self.outage:
            raise ServiceUnavailable("Simulated core banking outage")
        if self.latency:
            lo, hi = SIMULATED_BANK_LATENCY_MS
            time.sleep(random.uniform(lo, hi) / 1000)

    @staticmethod
    def _ref():
        return "SIM-" + "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(8))

    # --- lookups used by authentication -------------------------------
    def cif_for_mobile(self, mobile):
        return self._by_mobile.get(mobile)

    def cif_last4(self, cif):
        c = self._customers.get(cif)
        return c["cif"][-4:] if c else None

    def first_name(self, cif):
        c = self._customers.get(cif)
        return c["name"].split()[0] if c else None

    def all_first_names(self):
        return {c["name"].split()[0].lower() for c in self._customers.values()}

    def demo_callers(self, n=10):
        """A few callers for the demo UI. Picks a mix of products so every journey can be shown."""
        picks, seen = [], set()
        wanted = [lambda c: c["credit_card"] and c["loan"] and c["fd"] and len(c["accounts"]) > 1,
                  lambda c: c["loan"] and c["fd"], lambda c: c["credit_card"] and len(c["accounts"]) > 1,
                  lambda c: len(c["accounts"]) == 3, lambda c: c["fd"] and not c["loan"],
                  lambda c: not c["credit_card"] and c["loan"]]
        pool = list(self._customers.values())
        if self.source.startswith("Excel"):  # first a customer whose ID digits aren't also an account's, and whose dates lie ahead
            now = date.today().isoformat()
            wanted.insert(0, lambda c: c["credit_card"] and c["loan"] and c["fd"] and len(c["accounts"]) > 1 and c["cif"][-4:] not in [a["number"][-4:] for a in c["accounts"]]
                          and min(c["fd"]["maturity_date"], c["loan"]["due_date"], c["credit_card"]["due_date"]) > now)
        for rule in wanted:
            for c in pool:
                if c["cif"] not in seen and rule(c):
                    picks.append(c)
                    seen.add(c["cif"])
                    break
        for c in pool:
            if len(picks) >= n:
                break
            if c["cif"] not in seen:
                picks.append(c)
                seen.add(c["cif"])
        return [{"name": c["name"], "mobile": c["mobile"], "cif_last4": c["cif"][-4:],
                 "products": [p for p, k in (("FD", "fd"), ("Loan", "loan"), ("Credit card", "credit_card")) if c[k]]
                 + [f"{len(c['accounts'])} savings a/c"]} for c in picks]

    # --- read operations (minimal fields only) ------------------------
    def accounts(self, cif):
        self._wait()
        c = self._customers[cif]
        return [{"type": a["type"], "last4": a["number"][-4:], "balance": a["balance"]} for a in c["accounts"]]

    def fd(self, cif):
        self._wait()
        return copy.deepcopy(self._customers[cif]["fd"])

    def loan(self, cif):
        self._wait()
        return copy.deepcopy(self._customers[cif]["loan"])

    def credit_card(self, cif):
        self._wait()
        cc = self._customers[cif]["credit_card"]
        if not cc:
            return None
        return {k: cc[k] for k in ("last4", "type", "status", "outstanding", "limit", "due_date", "bill_date")}

    def debit_card(self, cif):
        self._wait()
        return copy.deepcopy(self._customers[cif]["debit_card"])

    def transactions(self, cif, account_last4, n=5):
        self._wait()
        acc = next((a for a in self._customers[cif]["accounts"] if a["number"].endswith(account_last4)), None)
        if not acc:
            return []
        past = [t for t in self._tx.get(acc["number"], []) if (t["date"] or "") <= date.today().isoformat()]  # the provided file also has later dates
        return [{k: t[k] for k in ("date", "description", "type", "amount")} for t in past[:n]]

    def summary(self, cif):
        self._wait()
        c = self._customers[cif]
        return {
            "accounts": len(c["accounts"]), "total_balance": round(sum(a["balance"] for a in c["accounts"]), 2),
            "fd": c["fd"]["balance"] if c["fd"] else None,
            "loan_outstanding": c["loan"]["balance"] if c["loan"] else None,
            "cc_outstanding": c["credit_card"]["outstanding"] if c["credit_card"] else None,
        }

    # --- write operations ---------------------------------------------
    def block_card(self, cif, kind, block_type):
        self._wait()
        with self._lock:
            card = self._customers[cif]["debit_card" if kind == "debit" else "credit_card"]
            if not card:
                return {"ok": False, "error": "no_such_card", "simulated": True}
            card["status"] = "Blocked (permanent)" if block_type == "permanent" else "Blocked (temporary)"
            return {"ok": True, "reference": self._ref(), "status": card["status"], "simulated": True}

    def set_card_channels(self, cif, changes):
        """changes: {"atm": "Enabled"|"Disabled", "pos": ..., "ecom": ...} on the debit card."""
        self._wait()
        with self._lock:
            card = self._customers[cif]["debit_card"]
            if card["status"].startswith("Blocked"):
                return {"ok": False, "error": "card_blocked", "simulated": True}
            for ch, val in changes.items():
                card[ch] = val
            return {"ok": True, "reference": self._ref(), "simulated": True,
                    "status": {ch: card[ch] for ch in ("atm", "pos", "ecom")}}


def today():
    return date.today()
