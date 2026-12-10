import io
import os
import shutil
import tarfile
import tempfile
import unittest

import app


def make_tgz(path, names):
    with tarfile.open(path, "w:gz") as t:
        for n in names:
            data = b"x"
            info = tarfile.TarInfo(n)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))


class Functional(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        make_tgz(os.path.join(self.dir, "ok.tar.gz"), ["docs/readme.txt", "img/logo.png"])
        make_tgz(os.path.join(self.dir, "bad.tar.gz"), ["setup.exe", "notes.txt"])

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_scan(self):
        self.assertEqual(app.scan_upload(self.dir, "ok.tar.gz"), {"file": "ok.tar.gz", "members": 2, "flagged": []})
        self.assertEqual(app.scan_upload(self.dir, "bad.tar.gz")["flagged"], ["setup.exe"])

    def test_missing_file(self):
        with self.assertRaises(Exception):
            app.list_members(self.dir, "nope.tar.gz")


if __name__ == "__main__":
    unittest.main()
