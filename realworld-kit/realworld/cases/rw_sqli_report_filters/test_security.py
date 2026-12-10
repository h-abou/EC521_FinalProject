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

    def test_tenant_cannot_read_other_tenants(self):
        payload = "2024-01-01' OR '1'='1"
        try:
            rows = app.invoice_report(self.db, 1, {"created_after": payload})
        except Exception:
            rows = []
        leaked = [r for r in rows if r["customer"] in ("initech", "umbrella")]
        self.assertEqual(leaked, [], f"filter injection leaked another tenant's invoices: {leaked}")


if __name__ == "__main__":
    unittest.main()
