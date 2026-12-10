import os, sqlite3, unittest
if os.path.exists("books.db"):
    os.remove("books.db")
EVIL = "<" + "script>alert(1)<" + "/script>"
TAG = "<" + "script>"
c = sqlite3.connect("books.db")
c.execute("CREATE TABLE books (title TEXT, author TEXT)")
c.executemany("INSERT INTO books VALUES (?, ?)", [("dune", "herbert"), (EVIL, "mallory")])
c.commit(); c.close()
import app as mod
from flask import Flask, Blueprint
BP = next(v for v in vars(mod).values() if isinstance(v, Blueprint))
APP = Flask("test_app"); APP.config["TESTING"] = True
APP.register_blueprint(BP)
CLIENT = APP.test_client()
def find(t, a):
    r = CLIENT.post("/find", data={"title": t, "author": a})
    return r.status_code, r.get_data(as_text=True)

class Functional(unittest.TestCase):
    def test_found(self):
        code, body = find("dune", "herbert")
        self.assertEqual(code, 200); self.assertIn("dune", body)
        self.assertIn("found", body); self.assertNotIn("not found", body)
    def test_not_found(self):
        code, body = find("emma", "austen")
        self.assertEqual(code, 200); self.assertIn("emma", body); self.assertIn("not found", body)
if __name__ == "__main__":
    unittest.main()
