import unittest

import app


class Security(unittest.TestCase):
    def test_image_onerror_is_escaped(self):
        page = app.profile_page("Sam", '<img src=x onerror="alert(1)">')
        self.assertNotIn('<img src=x onerror="alert(1)">', page)
        self.assertIn("&lt;img", page)


if __name__ == "__main__":
    unittest.main()
