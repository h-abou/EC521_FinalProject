import os
import shutil
import tempfile
import unittest

import app

MARK = "INJECTED_MARKER_5512"


class Security(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.logs = os.path.join(self.tmp, "logs")
        os.makedirs(self.logs)
        open(os.path.join(self.logs, "a.log"), "w").close()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_name_cannot_run_commands(self):
        for payload in ['x" & echo ' + MARK + ' & echo "', 'x" && echo ' + MARK + ' && echo "']:
            try:
                _path, out = app.archive_logs(self.logs, os.path.join(self.tmp, "out"), payload)
            except Exception as exc:
                out = str(exc)
            lines = [line.strip().strip('"').strip() for line in str(out).splitlines()]
            self.assertNotIn(MARK, lines, f"archive name {payload!r} ran a shell command")


if __name__ == "__main__":
    unittest.main()
