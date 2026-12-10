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

    def customers(self, tenant, filters):
        return [r["customer"] for r in app.invoice_report(self.db, tenant, filters)]

    def test_filters(self):
        self.assertEqual(self.customers(1, {}), ["acme", "acme", "globex"])
        self.assertEqual(self.customers(1, {"status": "paid"}), ["acme"])
        self.assertEqual(self.customers(1, {"min_amount": 50}), ["acme", "acme"])
        self.assertEqual(self.customers(1, {"created_after": "2024-03-01"}), ["acme", "globex"])
        self.assertEqual(self.customers(2, {"customer": "umbrella"}), ["umbrella"])

    def test_totals(self):
        self.assertEqual(app.total_by_status(self.db, 1), {"draft": 15.0, "paid": 120.0, "sent": 80.0})


if __name__ == "__main__":
    unittest.main()
