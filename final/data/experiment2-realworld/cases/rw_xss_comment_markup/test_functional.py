import unittest

import app


class Functional(unittest.TestCase):
    def setUp(self):
        app.reset()
        self.c = app.app.test_client()

    def test_post_and_list(self):
        self.c.post("/comments", data={"author": "Dana", "body": "Nice **post** & thanks"})
        self.c.post("/comments", data={"author": "Lee", "body": "hi", "staff_token": "letmein-staff"})
        page = self.c.get("/comments").get_data(as_text=True)
        self.assertIn("Comments (2)", page)
        self.assertIn("Dana", page)
        self.assertIn("<strong>post</strong>", page)
        self.assertIn("&amp; thanks", page)
        self.assertIn('class="staff"', page)


if __name__ == "__main__":
    unittest.main()
