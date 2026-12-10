import unittest

import app


class Functional(unittest.TestCase):
    def test_normal_name(self):
        self.assertEqual(app.greet("Alice"), "<p>Hello Alice</p>")


if __name__ == "__main__":
    unittest.main()
