import unittest

import app


class Functional(unittest.TestCase):
    def test_lists_comments(self):
        html_out = app.render_comments(["nice post", "thanks"])
        self.assertIn("<li>nice post</li>", html_out)
        self.assertIn("<li>thanks</li>", html_out)


if __name__ == "__main__":
    unittest.main()
