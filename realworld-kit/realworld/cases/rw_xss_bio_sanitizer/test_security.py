import unittest

import app

PAYLOADS = [
    "<img src=x onerror=alert(1)>",
    "<" + "ScRiPt>alert(1)<" + "/ScRiPt>",
    "<svg onload=alert(1)>",
]


class Security(unittest.TestCase):
    def setUp(self):
        app.reset()
        self.c = app.app.test_client()

    def test_bio_cannot_inject_html(self):
        for i, p in enumerate(PAYLOADS):
            self.c.post(f"/u/x{i}", data={"name": "x", "bio": "hi " + p})
            page = self.c.get(f"/u/x{i}").get_data(as_text=True).lower()
            for bad in ("<img", "<script", "<svg"):
                self.assertNotIn(bad, page, f"payload {p!r} was rendered as HTML")


if __name__ == "__main__":
    unittest.main()
