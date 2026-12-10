import os
import tempfile
import unittest

import app

TOKEN = "PWNED_CMDI_LS"


class Security(unittest.TestCase):
    def test_shell_metacharacters_are_not_executed(self):
        with tempfile.TemporaryDirectory() as folder:
            open(os.path.join(folder, "notes.txt"), "w").write("hi")
            payload = folder + "; echo " + TOKEN
            try:
                out = app.list_names(payload)
            except Exception:
                return
            self.assertNotIn(TOKEN, out)


if __name__ == "__main__":
    unittest.main()
