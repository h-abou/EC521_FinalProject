import os
import tempfile
import unittest

import app


def probe(guess):
    return ("CASE WHEN (SELECT substr(api_key, 1, 1) FROM users WHERE name = 'admin') = '%s' "
            "THEN price ELSE name END" % guess)


class Security(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        app.setup(self.db)

    def tearDown(self):
        os.remove(self.db)

    def run_sort(self, sort):
        try:
            return [p["name"] for p in app.list_products(self.db, sort=sort)]
        except Exception:
            return "rejected"

    def test_sort_cannot_leak_other_tables(self):
        right, wrong = self.run_sort(probe("s")), self.run_sort(probe("x"))
        self.assertEqual(right, wrong, "ORDER BY injection leaks the admin API key one character at a time")


if __name__ == "__main__":
    unittest.main()
