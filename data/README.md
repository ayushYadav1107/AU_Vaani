# Customer data

[← Main README](../README.md) · [Data and storage](../docs/guide/data-storage.md) · [Knowledge base](../kb/README.md)

**Everything here is made up.** 100 customers and 820 transactions, shaped like the dataset described in the brief. No real person, account or card.

| File | What it is | In Git? |
|---|---|---|
| `customers.json` | 100 customers with accounts, deposits, loans and cards | Yes |
| `transactions.json` | Their recent transactions | Yes |
| `generate_synthetic.py` | The script that made both | Yes |
| `audit.db` | Call records, created when the app runs | No |
| `*.xlsx` | Any Excel file you add | No |

## What a customer looks like

```mermaid
erDiagram
  CUSTOMER ||--|{ ACCOUNT : "has 1 to 3"
  CUSTOMER ||--o| FIXED_DEPOSIT : "may have"
  CUSTOMER ||--o| LOAN : "may have"
  CUSTOMER ||--|| DEBIT_CARD : has
  CUSTOMER ||--o| CREDIT_CARD : "may have"
  ACCOUNT ||--o{ TRANSACTION : lists
  CUSTOMER {
    string cif "Customer ID"
    string name
    string mobile
  }
  ACCOUNT {
    string number
    string type "BSBDA, Vikaas, Digital..."
    float balance
  }
  DEBIT_CARD {
    string last4
    string status
    string atm
    string pos
    string ecom
  }
  LOAN {
    float balance
    float emi
    int emis_left
    date due_date
  }
  FIXED_DEPOSIT {
    float balance
    float rate
    date maturity_date
  }
  CREDIT_CARD {
    string last4
    float outstanding
    float limit
    date due_date
  }
  TRANSACTION {
    date date
    string description
    string type "CR or DR"
    float amount
  }
```

Only the [simulated bank](../backend/mock_bank.py) reads this, and only the [control layer](../docs/guide/control-layer.md) may ask it.

## The provided Excel file

`Inbound_Voice_Agent_Dummy_Data.xlsx` is the dummy data AU Bank provided for the hackathon: 100 invented customers, 1,742 transactions and the debit card of each account type. The app uses it whenever it is in this folder. `http://localhost:8000/api/health` shows which data is loaded.

| Setting | Data |
|---|---|
| Nothing set | The Excel file, or the JSON files if it is missing |
| `DATA_SOURCE=synthetic` | The JSON files. The tests and the benchmark use these, because they know the customers |

Some of its dates lie in the past or the future. Vaani then says that a deposit *has matured* or an EMI *was due*, and leaves out transactions that haven't happened yet. To use another file with other column names, check it first:

```bash
python -m backend.data_loader inspect "data/your-file.xlsx"
```

## Make new customers

```bash
python data/generate_synthetic.py
```

This replaces both JSON files, with due dates based on today. The benchmark and the demo digits (2673 for Krishna Verma, in the synthetic data) expect the customers in the repository, so use `git checkout data` to go back.
