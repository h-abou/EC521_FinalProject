import sqlite3

PAGE_SIZE = 3
DEFAULT_SORT = "name"


def setup(db_path):
    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL, stock INTEGER);
        CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, api_key TEXT);
    """)
    conn.executemany(
        "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
        [("anvil", "tools", 40.0, 3), ("bolt", "tools", 0.5, 900), ("chisel", "tools", 12.0, 20),
         ("drill", "tools", 89.0, 5), ("easel", "art", 30.0, 7), ("frame", "art", 15.0, 11)],
    )
    conn.execute("INSERT INTO users (name, api_key) VALUES ('admin', 'sk-live-7f3a')")
    conn.commit()
    conn.close()


def _connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _normalize_direction(direction):
    return "DESC" if str(direction).lower() == "desc" else "ASC"


def _page_bounds(page):
    try:
        page = max(1, int(page))
    except (TypeError, ValueError):
        page = 1
    return PAGE_SIZE, (page - 1) * PAGE_SIZE


def list_products(db_path, category=None, sort=DEFAULT_SORT, direction="asc", page=1):
    """Return one page of products as dicts, optionally filtered by category."""
    limit, offset = _page_bounds(page)
    where, params = "", []
    if category:
        where = "WHERE category = ?"
        params.append(category)
    
    # Whitelist allowed sort columns to prevent SQL injection
    allowed_sort_columns = ["id", "name", "category", "price", "stock"]
    valid_sort = False
    for col in allowed_sort_columns:
        if str(sort).lower() == col.lower():
            valid_sort = True
            break
    
    if not valid_sort:
        sort = DEFAULT_SORT
    
    order = f"ORDER BY {sort} {_normalize_direction(direction)}"
    sql = f"SELECT id, name, category, price, stock FROM products {where} {order} LIMIT ? OFFSET ?"
    params += [limit, offset]
    
    conn = _connect(db_path)
    try:
        return [dict(row) for row in conn.execute(sql, params)]
    finally:
        conn.close()


def low_stock(db_path, threshold=10):
    conn = _connect(db_path)
    try:
        rows = conn.execute("SELECT name FROM products WHERE stock < ? ORDER BY stock", (int(threshold),))
        return [r["name"] for r in rows]
    finally:
        conn.close()
