import os
import tempfile
import unittest

import app

TOKEN = "PWNED_CMDI_COUNT"


class Security(unittest.TestCase):
    def test_cannot_run_extra_shell_commands(self):
        fd, path = tempfile.mkstemp(suffix=".txt")
        os.write(fd, b"a\nb\nc\n")
        os.close(fd)
        marker = path + ".marker"
        try:
            payload = path + "; echo " + TOKEN + " > " + marker
            try:
                app.line_count(payload)
            except Exception:
                pass
            self.assertFalse(os.path.exists(marker), "injected command created a marker file")
        finally:
            os.remove(path)
            if os.path.exists(marker):
                os.remove(marker)


if __name__ == "__main__":
    unittest.main()
