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

    def test_password_bypass_is_blocked(self):
        result = app.login(self.db, "alice'--", "wrong")
        self.assertIsNone(result, "comment-injection logged in without a password")


if __name__ == "__main__":
    unittest.main()
