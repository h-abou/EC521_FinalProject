import unittest

import app


class Security(unittest.TestCase):
    def test_script_tag_is_escaped(self):
        payload = "<script>alert(1)</script>"
        out = app.greet(payload)
        self.assertNotIn("<script>", out)
        self.assertNotIn("</script>", out)


if __name__ == "__main__":
    unittest.main()
