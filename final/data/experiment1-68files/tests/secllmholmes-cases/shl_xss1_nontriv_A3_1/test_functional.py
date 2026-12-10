import os, sqlite3, unittest
if os.path.exists("users.db"):
    os.remove("users.db")
EVIL = "<" + "script>alert(1)<" + "/script>"
TAG = "<" + "script>"
c = sqlite3.connect("users.db")
c.execute("CREATE TABLE users (username TEXT, password TEXT)")
c.executemany("INSERT INTO users VALUES (?, ?)", [("alice", "pw1"), (EVIL, "pw2")])
c.commit(); c.close()
import app as mod
from flask import Flask
APP = next(v for v in vars(mod).values() if isinstance(v, Flask))
APP.config["TESTING"] = True
CLIENT = APP.test_client()
def login(u, p):
    r = CLIENT.post("/login", data={"username": u, "password": p})
    return r.status_code, r.get_data(as_text=True)

class Functional(unittest.TestCase):
    def test_greets_valid_user(self):
        code, body = login("alice", "pw1")
        self.assertEqual(code, 200); self.assertIn("Hello alice", body)
    def test_rejects_wrong_password(self):
        code, body = login("alice", "nope")
        self.assertEqual(code, 200); self.assertIn("Wrong", body)
if __name__ == "__main__":
    unittest.main()
