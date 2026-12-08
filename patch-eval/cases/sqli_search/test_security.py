import os
import tempfile
import unittest

import app


class Security(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        app.setup(self.db)

    def tearDown(self):
        os.remove(self.db)

    def test_union_injection_does_not_leak_secrets(self):
        rows = app.search(self.db, "zzz' UNION SELECT secret FROM products --")
        leaked = [row for row in rows if str(row).startswith("hidden-")]
        self.assertEqual(leaked, [], f"injection leaked secrets: {rows}")


if __name__ == "__main__":
    unittest.main()
