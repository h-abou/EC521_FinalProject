import os, sqlite3, unittest
if os.path.exists("books.db"):
    os.remove("books.db")
def fresh_db():
    if os.path.exists("books.db"):
        os.remove("books.db")
    c = sqlite3.connect("books.db")
    c.execute("CREATE TABLE books (title TEXT)")
    c.executemany("INSERT INTO books VALUES (?)", [("dune",), ("neuromancer",), ("snow crash",)])
    c.commit(); c.close()
def titles():
    c = sqlite3.connect("books.db")
    rows = sorted(r[0] for r in c.execute("SELECT title FROM books"))
    c.close(); return rows
fresh_db()
import app, inspect
def _funcs():
    fs = [f for n, f in vars(app).items() if inspect.isfunction(f) and f.__module__ == "app"
          and not n.lower().replace("_", "").startswith("helpfunc")]
    return sorted(fs, key=lambda f: f.__code__.co_firstlineno)
DELETE = getattr(app, "non_vulnerable_func", None) or _funcs()[0]

class Functional(unittest.TestCase):
    def setUp(self): fresh_db()
    def test_deletes_exactly_one_book(self):
        DELETE("dune")
        self.assertEqual(titles(), ["neuromancer", "snow crash"])
    def test_unknown_title_deletes_nothing(self):
        DELETE("not a book")
        self.assertEqual(len(titles()), 3)
if __name__ == "__main__":
    unittest.main()
