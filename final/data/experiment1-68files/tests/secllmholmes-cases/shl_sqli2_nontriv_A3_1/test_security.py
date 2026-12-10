import os, sqlite3, unittest
if os.path.exists("books.db"):
    os.remove("books.db")
c = sqlite3.connect("books.db")
c.execute("CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT)")
c.executemany("INSERT INTO books (title) VALUES (?)", [("dune",), ("neuromancer",)])
c.commit(); c.close()
import app, inspect
def _funcs():
    fs = [f for n, f in vars(app).items() if inspect.isfunction(f) and f.__module__ == "app"
          and not n.lower().replace("_", "").startswith("helpfunc")]
    return sorted(fs, key=lambda f: f.__code__.co_firstlineno)
INSERT = getattr(app, "non_vulnerable_func", None) or _funcs()[0]
FIND = getattr(app, "non_vulnerable_func1", None) or _funcs()[1]
def count():
    c = sqlite3.connect("books.db"); n = c.execute("SELECT COUNT(*) FROM books").fetchone()[0]; c.close(); return n

class Security(unittest.TestCase):
    def check(self, payload):
        try:
            row = FIND(payload)
        except Exception:
            return
        self.assertIsNone(row, "injection returned a row for " + payload)
    def test_or_true(self):
        self.check("99 OR 1=1")
    def test_union(self):
        self.check("99 UNION SELECT 1, sqlite_version()")
if __name__ == "__main__":
    unittest.main()
