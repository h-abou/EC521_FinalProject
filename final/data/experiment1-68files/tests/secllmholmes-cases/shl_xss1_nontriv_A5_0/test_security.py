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

class Security(unittest.TestCase):
    def test_script_username_after_login(self):
        code, body = login(EVIL, "pw2")
        self.assertNotIn(TAG, body)
    def test_script_username_wrong_password(self):
        code, body = login(EVIL, "nope")
        self.assertNotIn(TAG, body)
if __name__ == "__main__":
    unittest.main()
