import os
import shutil
import subprocess
import tempfile
import unittest

import app


def git(repo, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=repo,
                   check=True, capture_output=True)


class Functional(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        git(self.repo, "init", "-q")
        for i, msg in enumerate(["add readme", "update readme", "add notes"]):
            name = "notes.txt" if "notes" in msg else "README.md"
            with open(os.path.join(self.repo, name), "a") as f:
                f.write(f"line {i}\n")
            git(self.repo, "add", name)
            git(self.repo, "commit", "-q", "-m", msg)

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)

    def test_history(self):
        subjects = [s for _, s in app.file_history(self.repo, "README.md")]
        self.assertEqual(subjects, ["update readme", "add readme"])
        self.assertEqual(len(app.file_history(self.repo, "README.md", limit=1)), 1)
        self.assertEqual([s for _, s in app.file_history(self.repo, "notes.txt")], ["add notes"])

    def test_not_a_repo(self):
        with self.assertRaises(app.RepoError):
            app.file_history(tempfile.gettempdir(), "x")


if __name__ == "__main__":
    unittest.main()
