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

    def test_deletes_one_matching_title(self):
        app.delete_book(self.db, "dune")
        self.assertEqual(app.titles(self.db), ["neuromancer", "snow crash"])


if __name__ == "__main__":
    unittest.main()
