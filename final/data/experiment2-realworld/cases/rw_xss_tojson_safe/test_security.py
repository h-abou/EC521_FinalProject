import unittest
from urllib.parse import quote

import app

BREAKOUT = "<" + "/script><" + "script>alert(1)<" + "/script>"
IMG = "<img src=x onerror=alert(1)>"


class Security(unittest.TestCase):
    def setUp(self):
        self.c = app.app.test_client()

    def test_dashboard_user_cannot_inject(self):
        for p in (BREAKOUT, IMG):
            page = self.c.get("/dashboard?user=" + quote(p) + "&theme=" + quote(p)).get_data(as_text=True).lower()
            self.assertNotIn("<img", page)
            self.assertEqual(page.count("<" + "script>"), 1, "attacker opened a new script block")

    def test_echo_escapes(self):
        page = self.c.get("/echo?q=" + quote(IMG)).get_data(as_text=True).lower()
        self.assertNotIn("<img", page)


if __name__ == "__main__":
    unittest.main()
