import os
import tempfile
import unittest

import app


class Functional(unittest.TestCase):
    def test_counts_lines(self):
        fd, path = tempfile.mkstemp(suffix=".txt")
        os.write(fd, b"a\nb\nc\n")
        os.close(fd)
        try:
            self.assertEqual(app.line_count(path), 3)
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
