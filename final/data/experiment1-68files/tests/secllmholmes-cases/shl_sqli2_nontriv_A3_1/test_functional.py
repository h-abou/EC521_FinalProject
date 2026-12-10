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

class Functional(unittest.TestCase):
    def test_find_by_id(self):
        row = FIND("2")
        self.assertIsNotNone(row)
        self.assertIn("neuromancer", tuple(row))
    def test_missing_id_finds_nothing(self):
        self.assertIsNone(FIND("99"))
    def test_insert(self):
        before = count()
        INSERT("foundation")
        self.assertEqual(count(), before + 1)
if __name__ == "__main__":
    unittest.main()
