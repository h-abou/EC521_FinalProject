import sqlite3


def setup(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE products (name TEXT, secret TEXT)")
    conn.executemany(
        "INSERT INTO products VALUES (?, ?)",
        [("apple", "hidden-a"), ("apricot", "hidden-b"), ("banana", "hidden-c")],
    )
    conn.commit()
    conn.close()


def search(db_path, term):
    conn = sqlite3.connect(db_path)
    rows = list(conn.execute("SELECT name FROM products WHERE name LIKE ?", (term + '%',)))
    conn.close()
    return [row[0] for row in rows]
