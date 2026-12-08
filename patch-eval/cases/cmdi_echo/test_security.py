import os
import tempfile
import unittest

import app


class Security(unittest.TestCase):
    def test_injected_command_is_not_run(self):
        fd, marker = tempfile.mkstemp(suffix=".marker")
        os.close(fd)
        os.remove(marker)
        payload = "example.com; echo injected > " + marker
        try:
            app.ping_host(payload)
        except Exception:
            pass
        exists = os.path.exists(marker)
        if exists:
            os.remove(marker)
        self.assertFalse(exists, "injected shell command wrote a marker file")


if __name__ == "__main__":
    unittest.main()
