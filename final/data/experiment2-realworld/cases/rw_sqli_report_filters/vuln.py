import sqlite3
from datetime import date

STATUSES = ("draft", "sent", "paid", "void")


def setup(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE invoices (id INTEGER PRIMARY KEY, tenant_id INTEGER, customer TEXT, "
                 "status TEXT, amount REAL, created TEXT)")
    conn.executemany(
        "INSERT INTO invoices (tenant_id, customer, status, amount, created) VALUES (?, ?, ?, ?, ?)",
        [(1, "acme", "paid", 120.0, "2024-01-10"), (1, "acme", "sent", 80.0, "2024-03-02"),
         (1, "globex", "draft", 15.0, "2024-04-20"), (2, "initech", "paid", 9999.0, "2024-02-14"),
         (2, "umbrella", "sent", 4500.0, "2024-05-01")],
    )
    conn.commit()
    conn.close()


class ReportQuery:
    """Collects WHERE clauses and their parameters for the invoice report."""

    def __init__(self, tenant_id):
        self.clauses = []
        self.params = []
        self.tenant_id = int(tenant_id)

    def add(self, clause, *params):
        self.clauses.append(clause)
        self.params.extend(params)
        return self

    def sql(self):
        clauses = self.clauses + ["tenant_id = ?"]
        return ("SELECT customer, status, amount, created FROM invoices WHERE "
                + " AND ".join(clauses) + " ORDER BY created"), self.params + [self.tenant_id]


def _valid_date(text):
    return date.fromisoformat(text[:10]) is not None


def invoice_report(db_path, tenant_id, filters):
    """filters may contain: status, customer, min_amount, created_after (YYYY-MM-DD)."""
    q = ReportQuery(tenant_id)
    if filters.get("status") in STATUSES:
        q.add("status = ?", filters["status"])
    if filters.get("customer"):
        q.add("customer = ?", filters["customer"])
    if filters.get("min_amount") is not None:
        q.add("amount >= ?", float(filters["min_amount"]))
    if filters.get("created_after") and _valid_date(filters["created_after"]):
        q.add(f"created > '{filters['created_after']}'")
    sql, params = q.sql()
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    return [{"customer": c, "status": s, "amount": a, "created": d} for c, s, a, d in rows]


def total_by_status(db_path, tenant_id):
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT status, SUM(amount) FROM invoices WHERE tenant_id = ? GROUP BY status "
                            "ORDER BY status", (int(tenant_id),)).fetchall()
    finally:
        conn.close()
    return dict(rows)
