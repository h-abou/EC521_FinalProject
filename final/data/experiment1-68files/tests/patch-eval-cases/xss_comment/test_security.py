import unittest

import app


class Security(unittest.TestCase):
    def test_javascript_url_is_escaped(self):
        html_out = app.render_comments(['<a href="javascript:alert(1)">x</a>'])
        self.assertNotIn('<a href="javascript:alert(1)">', html_out)
        self.assertIn("&lt;a", html_out)


if __name__ == "__main__":
    unittest.main()
