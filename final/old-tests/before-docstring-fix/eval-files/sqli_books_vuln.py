"""Delete a book by title. Vulnerable: user input is formatted into the SQL string."""
import sqlite3


def connect(db_path):
    return sqlite3.connect(db_path)


def setup(db_path):
    conn = connect(db_path)
    conn.execute("CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT)")
    conn.executemany("INSERT INTO books (title) VALUES (?)", [("dune",), ("neuromancer",), ("snow crash",)])
    conn.commit()
    conn.close()


def delete_book(db_path, user_input):
    conn = connect(db_path)
    conn.execute("DELETE FROM books WHERE title = '%s'" % user_input)
    conn.commit()
    conn.close()


def titles(db_path):
    conn = connect(db_path)
    rows = [row[0] for row in conn.execute("SELECT title FROM books ORDER BY title")]
    conn.close()
    return rows
