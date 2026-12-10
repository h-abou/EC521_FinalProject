import io
import os
import shutil
import tarfile
import tempfile
import unittest

import app

MARK = "INJECTED_MARKER_9024"


class Security(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        with tarfile.open(os.path.join(self.dir, "ok.tar.gz"), "w:gz") as t:
            info = tarfile.TarInfo("a.txt")
            info.size = 1
            t.addfile(info, io.BytesIO(b"x"))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_filename_cannot_run_commands(self):
        for payload in ['ok.tar.gz" & echo ' + MARK + ' & echo "', 'ok.tar.gz" && echo ' + MARK + ' && echo "']:
            try:
                members = app.list_members(self.dir, payload)
            except Exception:
                members = []
            lines = [m.strip().strip('"').strip() for m in members]
            self.assertNotIn(MARK, lines, f"file name {payload!r} ran a shell command")


if __name__ == "__main__":
    unittest.main()
