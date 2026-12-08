import sqlite3


def setup(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE users (username TEXT, password TEXT)")
    conn.executemany("INSERT INTO users VALUES (?, ?)", [("alice", "secret"), ("bob", "hunter2")])
    conn.commit()
    conn.close()


def login(db_path, username, password):
    conn = sqlite3.connect(db_path)
    query = "SELECT username FROM users WHERE username = '" + username + "' AND password = '" + password + "'"
    row = conn.execute(query).fetchone()
    conn.close()
    return row[0] if row else None
