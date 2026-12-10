import os
import tempfile
import unittest

import app


class Functional(unittest.TestCase):
    def test_lists_file_in_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            open(os.path.join(folder, "notes.txt"), "w").write("hi")
            out = app.list_names(folder)
            self.assertIn("notes.txt", out)


if __name__ == "__main__":
    unittest.main()
