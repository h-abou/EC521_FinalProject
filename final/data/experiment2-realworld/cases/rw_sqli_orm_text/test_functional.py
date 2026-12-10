import os
import tempfile
import unittest

import app


class Functional(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.db)
        app.setup(self.db)

    def tearDown(self):
        os.remove(self.db)

    def test_domain_search(self):
        self.assertEqual([u["name"] for u in app.users_in_domain(self.db, "example.com")], ["Ana", "Bo"])
        self.assertEqual([u["name"] for u in app.users_in_domain(self.db, "@Partner.org ")], ["Cy"])

    def test_lookup_and_counts(self):
        self.assertEqual(app.get_user(self.db, 1)["role"], "admin")
        self.assertEqual(app.count_by_role(self.db), {"admin": 1, "member": 2})


if __name__ == "__main__":
    unittest.main()
