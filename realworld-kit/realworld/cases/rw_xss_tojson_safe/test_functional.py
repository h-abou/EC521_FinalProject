import json
import re
import unittest

import app


class Functional(unittest.TestCase):
    def setUp(self):
        self.c = app.app.test_client()

    def test_dashboard(self):
        page = self.c.get("/dashboard?user=Dana&unread=1").get_data(as_text=True)
        self.assertIn("Dashboard for Dana", page)
        self.assertIn("Welcome back, <b>Dana</b>! You have 1 new message.", page)
        state = json.loads(re.search(r"APP_STATE = (.*?);\n", page).group(1))
        self.assertEqual(state["user"], "Dana")
        self.assertEqual(state["unread"], 1)

    def test_echo(self):
        self.assertIn("You searched for: lamps", self.c.get("/echo?q=lamps").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
