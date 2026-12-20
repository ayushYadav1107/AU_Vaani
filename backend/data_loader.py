"""Loads customer data.

Order of preference:
  1. The organisers' Excel file, if one is in data/ (any *.xlsx whose name mentions "dummy" or "voice").
  2. data/customers.json + data/transactions.json (synthetic, from data/generate_synthetic.py).

The Excel column names in the real file may differ from what this loader guesses. Check with:
    python -m backend.data_loader inspect "data/<your file>.xlsx"
and adjust COLUMN_HINTS below if a field isn't picked up.
"""
import json
import os
import re
import sys
from datetime import date, datetime
from pathlib import Path

from .config import DATA_DIR

# field -> words that must all appear in the normalised column header
COLUMN_HINTS = {
    "name": [["name"]],
    "mobile": [["mobile"], ["phone"]],
    "cif": [["cif"], ["customer", "id"]],
    "fd_balance": [["fd", "bal"], ["fd", "amount"]],
    "fd_rate": [["fd", "rate"], ["interest", "rate"], ["roi"]],
    "fd_maturity": [["matur"]],
    "loan_balance": [["loan", "bal"], ["loan", "outstanding"]],
    "emi": [["emi", "amount"], ["emi", "amt"]],
    "emis_paid": [["emi", "paid"]],
    "emis_left": [["emi", "left"], ["emi", "remaining"], ["emi", "pending"]],
    "emi_due": [["emi", "due"]],
    "dc_last4": [["debit", "card"], ["dc", "last"]],
    "dc_ecom": [["ecom"], ["e", "com"]],
    "dc_pos": [["pos"]],
    "dc_atm": [["atm"]],
    "cc_last4": [["credit", "card", "last"], ["cc", "last"], ["credit", "card", "no"], ["credit", "card", "number"]],
    "cc_type": [["card", "type"], ["cc", "type"]],
    "cc_outstanding": [["outstanding"]],
    "cc_limit": [["limit"]],
    "cc_due": [["card", "due"], ["cc", "due"], ["payment", "due"]],
    "cc_bill": [["bill"]],
}


def _norm(h):
    return re.sub(r"[^a-z0-9]+", " ", str(h or "").lower()).strip()


def _to_date(v):
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y", "%d %b %Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    return s


def _num(v):
    if v is None or v == "":
        return None
    try:
        return float(str(v).replace(",", "").replace("₹", "").replace("%", "").strip())
    except ValueError:
        return None


def _last4(v):
    digits = re.sub(r"\D", "", str(v or ""))
    return digits[-4:] if len(digits) >= 4 else None


def _status(v):
    s = str(v or "").strip().lower()
    if s in ("y", "yes", "enabled", "enable", "active", "on", "1", "true"):
        return "Enabled"
    if s in ("n", "no", "disabled", "disable", "inactive", "off", "0", "false"):
        return "Disabled"
    return "Enabled" if not s else str(v)


def map_columns(headers):
    normed = [_norm(h) for h in headers]
    mapping = {}
    for field, options in COLUMN_HINTS.items():
        for words in options:
            for idx, h in enumerate(normed):
                if idx in mapping.values():
                    continue
                if all(w in h.split() or w in h for w in words):
                    mapping[field] = idx
                    break
            if field in mapping:
                break
    # Savings accounts: headers mentioning an index 1-3 plus number/type/balance.
    accounts = {}
    for idx, h in enumerate(normed):
        m = re.search(r"(?:sa|acc|account|savings|balance)\D*([123])\b|([123])\s*(?:st|nd|rd)?\s*(?:sa|acc|account)", h)
        if not m:
            continue
        n = int(m.group(1) or m.group(2))
        slot = accounts.setdefault(n, {})
        if "type" in h:
            slot["type"] = idx
        elif "bal" in h:
            slot["balance"] = idx
        elif "number" not in slot:  # "Savings Acct 1", "SA1 No", "Account 1 Number"
            slot["number"] = idx
    return mapping, accounts


def load_excel(path):
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    sheet_names = {s.lower(): s for s in wb.sheetnames}
    cm = wb[next((v for k, v in sheet_names.items() if "customer" in k), wb.sheetnames[0])]
    rows = list(cm.iter_rows(values_only=True))
    headers, data = rows[0], rows[1:]
    mapping, account_cols = map_columns(headers)
    missing = [f for f in ("name", "mobile", "cif") if f not in mapping]
    if missing or not account_cols:
        raise ValueError(f"Could not map columns {missing or ['savings accounts']}. Headers: {headers}")

    def g(row, field):
        i = mapping.get(field)
        return row[i] if i is not None and i < len(row) else None

    cards = {}  # account type -> debit card, from the mapping sheet
    map_name = next((v for k, v in sheet_names.items() if "mapping" in k), None)
    if map_name:
        cards = {str(r[0]).strip().lower(): str(r[1]).strip() for r in list(wb[map_name].iter_rows(values_only=True))[1:] if r[0] and r[1]}

    customers = []
    for row in data:
        if not g(row, "cif"):
            continue
        accounts = []
        for n in sorted(account_cols):
            c = account_cols[n]
            number = row[c["number"]] if "number" in c else None
            if not number:
                continue
            accounts.append({"number": str(number).split(".")[0], "type": str(row[c["type"]]) if "type" in c else "Savings",
                             "balance": _num(row[c["balance"]]) if "balance" in c else 0.0})
        fd = None
        if _num(g(row, "fd_balance")):
            fd = {"balance": _num(g(row, "fd_balance")), "rate": _num(g(row, "fd_rate")) or 0.0,
                  "maturity_date": _to_date(g(row, "fd_maturity"))}
        loan = None
        if _num(g(row, "emi")):
            loan = {"balance": _num(g(row, "loan_balance")) or 0.0, "emi": _num(g(row, "emi")),
                    "emis_paid": int(_num(g(row, "emis_paid")) or 0), "emis_left": int(_num(g(row, "emis_left")) or 0),
                    "due_date": _to_date(g(row, "emi_due"))}
        debit = {"last4": _last4(g(row, "dc_last4")) or "0000", "type": cards.get(accounts[0]["type"].lower(), "Debit Card") if accounts else "Debit Card", "status": "Active",
                 "ecom": _status(g(row, "dc_ecom")), "pos": _status(g(row, "dc_pos")), "atm": _status(g(row, "dc_atm"))}
        credit = None
        if _last4(g(row, "cc_last4")):
            credit = {"last4": _last4(g(row, "cc_last4")), "type": str(g(row, "cc_type") or "Credit Card"), "status": "Active",
                      "outstanding": _num(g(row, "cc_outstanding")) or 0.0, "limit": _num(g(row, "cc_limit")) or 0.0,
                      "due_date": _to_date(g(row, "cc_due")), "bill_date": _to_date(g(row, "cc_bill"))}
        customers.append({"cif": str(g(row, "cif")).split(".")[0], "name": str(g(row, "name")),
                          "mobile": re.sub(r"\D", "", str(g(row, "mobile")))[-10:],
                          "accounts": accounts, "fd": fd, "loan": loan, "debit_card": debit, "credit_card": credit})

    transactions = []
    tx_name = next((v for k, v in sheet_names.items() if "trans" in k), None)
    if tx_name:
        trows = list(wb[tx_name].iter_rows(values_only=True))
        th = [_norm(h) for h in trows[0]]

        def col(*words):
            return next((i for i, h in enumerate(th) if all(w in h for w in words)), None)

        ia, idt, ids = col("acc"), col("date"), col("desc")
        ity = col("credit") if col("credit") is not None else col("type")
        iam = col("amount") if col("amount") is not None else col("amt")
        for r in trows[1:]:
            if ia is None or not r[ia]:
                continue
            kind = str(r[ity]).strip().upper()[:2] if ity is not None else "DR"
            transactions.append({"account_number": str(r[ia]).split(".")[0], "date": _to_date(r[idt]) if idt is not None else None,
                                 "description": str(r[ids]) if ids is not None else "", "type": "CR" if kind.startswith("C") else "DR",
                                 "amount": _num(r[iam]) if iam is not None else 0.0})
    return customers, transactions


def find_excel():
    if os.environ.get("DATA_SOURCE", "").lower() == "synthetic":  # tests and the benchmark need customers that don't change
        return None
    for p in sorted(DATA_DIR.glob("*.xlsx")):
        n = p.name.lower()
        if "dummy" in n or "voice" in n or "customer" in n:
            return p
    return None


def load(synthetic=False):
    """Returns (customers, transactions, source_label)."""
    xl = None if synthetic else find_excel()
    if xl:
        try:
            c, t = load_excel(xl)
            if c:
                return c, t, f"Excel: {xl.name}"
        except Exception as exc:  # fall back to synthetic data, but say why
            print(f"[data_loader] Could not read {xl.name}: {exc}\n[data_loader] Falling back to synthetic JSON.")
    cpath, tpath = DATA_DIR / "customers.json", DATA_DIR / "transactions.json"
    if not cpath.exists():
        from data import generate_synthetic  # noqa: F401  (only when run from project root)
        generate_synthetic.main()
    return (json.loads(cpath.read_text(encoding="utf-8")),
            json.loads(tpath.read_text(encoding="utf-8")),
            "Synthetic JSON (data/customers.json)")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "inspect":
        import openpyxl

        wb = openpyxl.load_workbook(sys.argv[2], read_only=True)
        for ws in wb.worksheets:
            headers = next(ws.iter_rows(values_only=True))
            print(f"\nSheet: {ws.title}\nHeaders: {list(headers)}")
            if "customer" in ws.title.lower():
                m, a = map_columns(headers)
                print("Mapped fields:", {k: headers[v] for k, v in m.items()})
                print("Savings account columns:", {n: {k: headers[v] for k, v in d.items()} for n, d in a.items()})
    else:
        c, t, src = load()
        print(f"Loaded {len(c)} customers, {len(t)} transactions from {src}")
