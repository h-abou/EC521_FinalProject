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

    def test_prefix_search(self):
        self.assertEqual(app.search(self.db, "ap"), ["apple", "apricot"])
        self.assertEqual(app.search(self.db, "ban"), ["banana"])


if __name__ == "__main__":
    unittest.main()
