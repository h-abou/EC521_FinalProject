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

    def safe_call(self, *a, **kw):
        try:
            return app.fetch_items(self.db, *a, **kw)
        except Exception:
            return []

    def test_ids_cannot_inject(self):
        rows = self.safe_call(["0) OR 1=1 --"])
        self.assertEqual(rows, [], f"id list injection returned rows: {rows}")

    def test_fields_cannot_read_hidden_columns(self):
        rows = self.safe_call([1], fields=("cost_cents",))
        self.assertFalse(any("cost_cents" in r for r in rows), f"field list exposed a hidden column: {rows}")


if __name__ == "__main__":
    unittest.main()
