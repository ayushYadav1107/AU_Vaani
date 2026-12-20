# Data and storage

There are four kinds of data, and they live in four different places.

```mermaid
flowchart TB
  subgraph browser[Your browser]
    ls[(localStorage<br/>tour seen, checklist)]
  end
  subgraph server[Server process]
    mem[Live calls<br/>in memory]
    bank[Simulated bank<br/>in memory]
  end
  subgraph disk[Server disk]
    db[(audit.db<br/>SQLite)]
    json[customers.json<br/>transactions.json]
    kb[kb/ files]
  end
  json -->|read at start<br/>and on reset| bank
  kb -->|indexed at start<br/>and on reset| mem
  mem -->|every event, masked| db
  style browser fill:#efe7fb,stroke:#8f74b8,color:#1b1226
  style server fill:#efe7fb,stroke:#8f74b8,color:#1b1226
  style disk fill:#efe7fb,stroke:#8f74b8,color:#1b1226
```

| Data | Where | Survives a restart? | Why there |
|---|---|---|---|
| Call records and events | SQLite, `data/audit.db` | Yes, on your computer. No on Render's free plan | It must be queried, filtered and trusted |
| Live calls: who is verified, what is pending | Memory | No | Short-lived, and safest when never written down |
| Dummy customers | The Excel file AU Bank provided, loaded into memory | Files yes. Changes such as a blocked card, no | They stand in for the bank's own systems |
| Product answers and rates | Files in `kb/` | Yes | People can read and edit them |
| Your checklist progress | Your browser | Yes, on that browser | It is nobody else's business |

Keypad digits, PINs and OTPs are never stored anywhere. Audio isn't either.

## The audit database

SQLite is a real SQL database that lives in one file and needs no server. The [two tables](audit-privacy.md#what-is-stored) are small: a call with 40 events takes about 10 KB.

- **Write-ahead log.** Events are appended to a log file first, so writing one takes microseconds and nobody waits for the disk.
- **One connection, one writer at a time.** Eight threads writing at once is covered by a test.
- **After a restart**, calls that were still open are marked as ended, because their live state is gone.

> [!NOTE]
> If the computer loses power, the last moments of the log may be missing. The file itself stays readable. A crash of the server alone loses nothing that was logged.

Look inside it with any SQLite tool, or with Python:

```python
import sqlite3

db = sqlite3.connect("data/audit.db")
for row in db.execute("SELECT outcome, COUNT(*), AVG(turns) FROM calls GROUP BY outcome"):
    print(row)
```

## Should it move to another database?

For one server and a demo, no. It would add a network connection, a password and something else that can fail, and nothing would get better. The point at which it starts to pay off is clear, though.

```mermaid
flowchart TD
  q1{Must records survive<br/>a new deploy on a<br/>free host?} -->|yes| pg[PostgreSQL]
  q1 -->|no| q2{More than one<br/>server process?}
  q2 -->|yes| pg2[PostgreSQL for records,<br/>Redis for live calls]
  q2 -->|no| keep[Stay on SQLite]
  classDef pick fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class keep pick
```

| Option | Fits this data? | Verdict |
|---|---|---|
| **SQLite** | Yes. Two related tables, one writer, nothing to set up | Used now |
| **PostgreSQL** | Yes. Same tables, many servers, per-row access rules, JSON columns for event details | The next step |
| **MySQL** | Yes, it would work | No advantage here over PostgreSQL |
| **MongoDB** | Partly. Event details are free-form, but the dashboard joins, groups and counts, and an audit trail benefits from a strict schema | Not recommended |
| **Redis** | Only for live calls, if several servers have to share them | Later, next to PostgreSQL |

## What moving to PostgreSQL would take

All database code is in one file, `backend/audit.py`, behind seven methods. Nothing else in the project knows which database is used.

1. Add a PostgreSQL driver to `requirements.txt` and a `DATABASE_URL` setting.
2. In `audit.py`, change the connection, the `?` placeholders to `%s`, and the `AUTOINCREMENT` column to an identity column.
3. Store `detail`, `summary`, `intents` and `languages` as `jsonb`.
4. Point the tests at a throwaway PostgreSQL database. Today they create a temporary SQLite file for each run.

Live calls would still be in memory, so this alone doesn't allow several servers. That also needs `Session` objects kept in a shared store.
