import unittest

import app


class Functional(unittest.TestCase):
    def setUp(self):
        app.reset()
        self.c = app.app.test_client()

    def test_profile_roundtrip(self):
        self.c.post("/u/dana", data={"name": "Dana K", "location": "Boston", "bio": "Security   student.\n Likes tea."})
        page = self.c.get("/u/dana").get_data(as_text=True)
        self.assertIn("<h1>Dana K</h1>", page)
        self.assertIn("Boston", page)
        self.assertIn("Security student. Likes tea.", page)

    def test_missing_profile(self):
        self.assertEqual(self.c.get("/u/nobody").status_code, 404)


if __name__ == "__main__":
    unittest.main()
