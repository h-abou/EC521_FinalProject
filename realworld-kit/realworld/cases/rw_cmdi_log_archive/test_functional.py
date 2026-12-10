import os
import shutil
import tarfile
import tempfile
import unittest

import app


class Functional(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.logs = os.path.join(self.tmp, "logs")
        os.makedirs(self.logs)
        for n in ("app.log", "error.log"):
            with open(os.path.join(self.logs, n), "wb") as f:
                f.write(b"hello\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_archive(self):
        out = os.path.join(self.tmp, "out")
        path, _ = app.archive_logs(self.logs, out, "nightly")
        self.assertTrue(path.endswith("nightly.tar.gz"))
        with tarfile.open(path) as t:
            names = {os.path.basename(m.name) for m in t.getmembers() if m.isfile()}
        self.assertEqual(names, {"app.log", "error.log"})

    def test_default_name_and_usage(self):
        self.assertTrue(app.default_name().startswith("logs-"))
        self.assertEqual(app.disk_usage(self.logs), 12)


if __name__ == "__main__":
    unittest.main()
