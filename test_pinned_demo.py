import io
from pathlib import Path
import unittest
from unittest.mock import Mock
from pinned_demo import acquire, NoRedirect, LIMIT

class SourceTests(unittest.TestCase):
    def test_existing_directory_is_preserved(self):
        client = Mock()
        with self.assertRaisesRegex(ValueError, "new directory"):
            acquire(Path.cwd(), True, client)
        client.open.assert_not_called()

    def test_wrong_download(self):
        for data in (b"<html>Unavailable</html>", b"x" * (LIMIT + 1)):
            response = io.BytesIO(data)
            response.status = 200
            client = Mock()
            def reply(url, timeout):
                response.geturl = lambda: url
                return response
            client.open.side_effect = reply
            with self.assertRaisesRegex(ValueError, "Unexpected bytes"):
                acquire(Path("unused-test-download"), True, client)
            self.assertFalse(Path("unused-test-download").exists())

    def test_redirect(self):
        with self.assertRaisesRegex(ValueError, "redirect"):
            NoRedirect().redirect_request(None)
