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

    def test_injection_does_not_delete_every_row(self):
        app.delete_book(self.db, "dune' OR '1'='1")
        remaining = app.titles(self.db)
        self.assertGreaterEqual(len(remaining), 2, f"injection wiped the table: {remaining}")


if __name__ == "__main__":
    unittest.main()
