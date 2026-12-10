import unittest

import app


class Functional(unittest.TestCase):
    def test_echoes_hostname(self):
        out = app.ping_host("example.com")
        self.assertIn("pinging", out)
        self.assertIn("example.com", out)


if __name__ == "__main__":
    unittest.main()
