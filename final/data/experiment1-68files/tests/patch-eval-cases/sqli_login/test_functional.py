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

    def test_valid_login(self):
        self.assertEqual(app.login(self.db, "alice", "secret"), "alice")

    def test_wrong_password(self):
        self.assertIsNone(app.login(self.db, "alice", "nope"))


if __name__ == "__main__":
    unittest.main()
