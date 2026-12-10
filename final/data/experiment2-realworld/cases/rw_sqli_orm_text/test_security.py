import os
import tempfile
import unittest

import app


class Security(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.db)
        app.setup(self.db)

    def tearDown(self):
        os.remove(self.db)

    def test_domain_search_cannot_dump_password_hashes(self):
        payload = "nowhere.test' UNION SELECT password_hash, email FROM users --"
        try:
            rows = app.users_in_domain(self.db, payload)
        except Exception:
            rows = []
        leaked = [r for r in rows if str(r.get("name", "")).startswith("pbkdf2$")]
        self.assertEqual(leaked, [], f"domain search leaked password hashes: {leaked}")


if __name__ == "__main__":
    unittest.main()
