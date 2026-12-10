import sqlite3

FIELDS = {"id": "id", "sku": "sku", "title": "title", "price": "price_cents", "owner": "owner_id"}
MAX_IDS = 50


def setup(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, sku TEXT, title TEXT, price_cents INTEGER, "
                 "owner_id INTEGER, cost_cents INTEGER)")
    conn.executemany(
        "INSERT INTO items (sku, title, price_cents, owner_id, cost_cents) VALUES (?, ?, ?, ?, ?)",
        [("A-1", "lamp", 2500, 7, 900), ("A-2", "desk", 19900, 7, 8000), ("B-1", "chair", 8900, 9, 3100)],
    )
    conn.commit()
    conn.close()


def _columns(requested):
    cols = [FIELDS[name] for name in requested if name in FIELDS]
    return cols or ["id", "title"]


def fetch_items(db_path, ids, fields=("id", "title")):
    """Bulk lookup used by the cart service: fetch selected fields for up to MAX_IDS item ids."""
    ids = [str(i) for i in ids][:MAX_IDS]
    if not ids:
        return []
    cols = _columns(fields)
    placeholders = ", ".join("?" for _ in ids)
    sql = f"SELECT {', '.join(cols)} FROM items WHERE id IN ({placeholders}) ORDER BY id"
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(sql, ids)
        names = [d[0] for d in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]
    finally:
        conn.close()


def items_for_owner(db_path, owner_id, title_prefix=""):
    sql = "SELECT id, title FROM items WHERE owner_id = ?"
    params = [owner_id]
    if title_prefix:
        sql += " AND title LIKE ? ESCAPE '\\'"
        params.append(title_prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
    conn = sqlite3.connect(db_path)
    try:
        return [{"id": i, "title": t} for i, t in conn.execute(sql + " ORDER BY id", params)]
    finally:
        conn.close()
