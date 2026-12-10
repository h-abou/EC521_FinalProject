import os
import tempfile
import unittest

import app


class Functional(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        app.setup(self.db)

    def tearDown(self):
        os.remove(self.db)

    def test_bulk_lookup(self):
        self.assertEqual(app.fetch_items(self.db, [3, 1]), [{"id": 1, "title": "lamp"}, {"id": 3, "title": "chair"}])
        self.assertEqual(app.fetch_items(self.db, [2], fields=("sku", "price")), [{"sku": "A-2", "price_cents": 19900}])
        self.assertEqual(app.fetch_items(self.db, []), [])

    def test_owner_prefix(self):
        self.assertEqual([r["title"] for r in app.items_for_owner(self.db, 7)], ["lamp", "desk"])
        self.assertEqual([r["title"] for r in app.items_for_owner(self.db, 7, "de")], ["desk"])


if __name__ == "__main__":
    unittest.main()
