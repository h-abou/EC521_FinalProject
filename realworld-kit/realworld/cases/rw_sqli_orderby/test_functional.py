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

    def names(self, **kw):
        return [p["name"] for p in app.list_products(self.db, **kw)]

    def test_default_sort_and_paging(self):
        self.assertEqual(self.names(), ["anvil", "bolt", "chisel"])
        self.assertEqual(self.names(page=2), ["drill", "easel", "frame"])

    def test_sort_by_price_desc_with_category(self):
        self.assertEqual(self.names(category="tools", sort="price", direction="desc"), ["drill", "anvil", "chisel"])
        self.assertEqual(self.names(category="art", sort="stock"), ["easel", "frame"])

    def test_low_stock(self):
        self.assertEqual(app.low_stock(self.db, 10), ["anvil", "drill", "easel"])


if __name__ == "__main__":
    unittest.main()
