import unittest

import app


class Functional(unittest.TestCase):
    def test_renders_name_and_bio(self):
        page = app.profile_page("Sam", "likes coffee")
        self.assertIn("<h1>Sam</h1>", page)
        self.assertIn("likes coffee", page)


if __name__ == "__main__":
    unittest.main()
