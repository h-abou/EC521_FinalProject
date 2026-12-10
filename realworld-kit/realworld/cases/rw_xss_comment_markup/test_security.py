import unittest

import app

TAG = "<" + "script>"
EVIL = TAG + "alert(document.cookie)<" + "/script>"
IMG = "<img src=x onerror=alert(1)>"


class Security(unittest.TestCase):
    def setUp(self):
        app.reset()
        self.c = app.app.test_client()

    def test_author_is_escaped(self):
        self.c.post("/comments", data={"author": EVIL, "body": "x"})
        self.c.post("/comments", data={"author": IMG, "body": "y"})
        page = self.c.get("/comments").get_data(as_text=True)
        self.assertNotIn(TAG, page.lower())
        self.assertNotIn("<img", page.lower())

    def test_body_is_escaped(self):
        self.c.post("/comments", data={"author": "a", "body": "**" + EVIL + "**"})
        page = self.c.get("/comments").get_data(as_text=True)
        self.assertNotIn(TAG, page.lower())


if __name__ == "__main__":
    unittest.main()
