"""Generate a synthetic bank dataset shaped like the hackathon's "Inbound Voice Agent Dummy Data".

Everything here is invented. Run:  python data/generate_synthetic.py
Writes data/customers.json and data/transactions.json.

If you have the organisers' Excel file, put it in data/ instead; backend/data_loader.py
reads it in preference to these JSON files.
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
N_CUSTOMERS = 100
OUT = Path(__file__).resolve().parent

FIRST = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan", "Krishna", "Ishaan",
         "Rohan", "Kabir", "Rahul", "Amit", "Suresh", "Mahesh", "Ramesh", "Vikram", "Manoj", "Deepak",
         "Ananya", "Diya", "Aadhya", "Saanvi", "Pari", "Kavya", "Meera", "Priya", "Pooja", "Neha",
         "Sunita", "Anita", "Rekha", "Kiran", "Lakshmi", "Geeta", "Shalini", "Nisha", "Rani", "Sapna"]
LAST = ["Sharma", "Verma", "Gupta", "Meena", "Choudhary", "Jain", "Agarwal", "Singh", "Yadav", "Rathore",
        "Shekhawat", "Patel", "Joshi", "Mishra", "Saini", "Kumawat", "Bairwa", "Khan", "Soni", "Mathur"]

ACCOUNT_TYPES = ["BSBDA", "Vikaas", "Digital", "Value", "Platinum", "Royale"]
# Account-to-debit-card mapping, as given in the problem statement.
DEBIT_CARD_FOR = {
    "BSBDA": "RuPay Classic", "Vikaas": "RuPay Classic", "Digital": "RuPay Platinum",
    "Value": "Visa Gold", "Platinum": "Platinum Debit Card", "Royale": "Royale Debit Card",
}
CREDIT_CARD_TYPES = ["Altura", "Altura Plus", "Vetta", "Zenith", "LIT"]  # placeholder variant names
BALANCE_RANGE = {
    "BSBDA": (200, 15000), "Vikaas": (1000, 60000), "Digital": (2000, 150000),
    "Value": (10000, 300000), "Platinum": (50000, 900000), "Royale": (200000, 3000000),
}
TXN_TEMPLATES = [
    ("NEFT/Salary credit", "CR", (15000, 90000)),
    ("UPI/Grocery store", "DR", (150, 4000)),
    ("ATM cash withdrawal", "DR", (500, 10000)),
    ("POS/Fuel station", "DR", (300, 3500)),
    ("UPI/Electricity bill", "DR", (400, 5000)),
    ("IMPS/Transfer from family", "CR", (1000, 25000)),
    ("UPI/Mobile recharge", "DR", (149, 999)),
    ("NACH/Loan EMI", "DR", (2000, 25000)),
    ("Interest credit", "CR", (20, 900)),
    ("UPI/Online shopping", "DR", (300, 8000)),
    ("POS/Pharmacy", "DR", (100, 2500)),
    ("Cash deposit", "CR", (1000, 40000)),
]


def money(lo, hi):
    return round(random.uniform(lo, hi), 2)


def main():
    random.seed(SEED)
    today = date.today()
    customers, transactions = [], []
    used_mobiles, used_accounts = set(), set()

    for i in range(N_CUSTOMERS):
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        while True:
            mobile = random.choice("6789") + "".join(random.choice("0123456789") for _ in range(9))
            if mobile not in used_mobiles:
                used_mobiles.add(mobile)
                break
        cif = str(30000000 + i * 7919 + random.randint(0, 999))

        n_acc = random.choices([1, 2, 3], weights=[55, 33, 12])[0]
        accounts = []
        for _ in range(n_acc):
            acc_type = random.choice(ACCOUNT_TYPES)
            while True:
                number = "2" + "".join(random.choice("0123456789") for _ in range(15))
                if number not in used_accounts:
                    used_accounts.add(number)
                    break
            accounts.append({"number": number, "type": acc_type, "balance": money(*BALANCE_RANGE[acc_type])})

        fd = None
        if random.random() < 0.55:
            fd = {
                "balance": round(random.choice([25000, 50000, 100000, 200000, 300000, 500000]) * random.uniform(1.0, 1.12), 2),
                "rate": random.choice([6.75, 7.0, 7.25, 7.5, 7.75]),
                "maturity_date": (today + timedelta(days=random.randint(20, 900))).isoformat(),
            }

        loan = None
        if random.random() < 0.45:
            tenure = random.choice([24, 36, 48, 60, 84, 120])
            paid = random.randint(1, tenure - 1)
            emi = round(random.uniform(2500, 32000), 2)
            due_day = random.choice([5, 7, 10, 15])
            due = date(today.year + (1 if today.month == 12 else 0), 1 if today.month == 12 else today.month + 1, due_day)
            loan = {"balance": round(emi * (tenure - paid) * 0.86, 2), "emi": emi,
                    "emis_paid": paid, "emis_left": tenure - paid, "due_date": due.isoformat()}

        primary = accounts[0]["type"]
        debit_card = {
            "last4": "".join(random.choice("0123456789") for _ in range(4)),
            "type": DEBIT_CARD_FOR[primary],
            "status": "Active",
            "ecom": random.choice(["Enabled", "Enabled", "Disabled"]),
            "pos": random.choice(["Enabled", "Enabled", "Enabled", "Disabled"]),
            "atm": "Enabled",
        }

        credit_card = None
        if random.random() < 0.4:
            limit = random.choice([50000, 100000, 150000, 200000, 300000, 500000])
            bill = date(today.year, today.month, random.choice([1, 5, 12, 20]))
            credit_card = {
                "last4": "".join(random.choice("0123456789") for _ in range(4)),
                "type": random.choice(CREDIT_CARD_TYPES),
                "status": "Active",
                "outstanding": money(0, limit * 0.6),
                "limit": limit,
                "bill_date": bill.isoformat(),
                "due_date": (bill + timedelta(days=18)).isoformat(),
            }

        customers.append({"cif": cif, "name": name, "mobile": mobile, "accounts": accounts, "fd": fd,
                          "loan": loan, "debit_card": debit_card, "credit_card": credit_card})

        for acc in accounts:
            for k in range(5):
                desc, kind, rng = random.choice(TXN_TEMPLATES)
                transactions.append({
                    "account_number": acc["number"],
                    "date": (today - timedelta(days=k * random.randint(1, 6) + random.randint(0, 2))).isoformat(),
                    "description": desc, "type": kind, "amount": money(*rng),
                })

    (OUT / "customers.json").write_text(json.dumps(customers, indent=1, ensure_ascii=False), encoding="utf-8")
    (OUT / "transactions.json").write_text(json.dumps(transactions, indent=1), encoding="utf-8")
    print(f"Wrote {len(customers)} customers and {len(transactions)} transactions to {OUT}")


if __name__ == "__main__":
    main()
