import shutil
import subprocess
import tempfile
import unittest

import app

MARK = "INJECTED_MARKER_7731"


class Security(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)

    def test_path_cannot_run_commands(self):
        for payload in ['x" & echo ' + MARK + ' & echo "', 'x" && echo ' + MARK + ' && echo "',
                        'x" | echo ' + MARK + ' | echo "']:
            try:
                lines = [subject.strip().strip('"').strip() for _sha, subject in app.file_history(self.repo, payload)]
            except Exception:
                lines = []
            self.assertNotIn(MARK, lines, f"path {payload!r} ran a shell command")


if __name__ == "__main__":
    unittest.main()
