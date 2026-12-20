import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from rtsp_manager import RtspManager
from tuya_client import TuyaClient


class BridgeLogTests(unittest.TestCase):
    def test_rtsp_log_is_timestamped_and_written_to_stderr(self):
        manager = RtspManager(Path('.'))
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            manager._log('engine started\n')
        entry = manager.log[-1]
        self.assertRegex(entry, r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d \[rtsp\] engine started$')
        self.assertEqual(output.getvalue(), entry + '\n')

    def test_login_log_redacts_secrets_and_avoids_duplicate_polls(self):
        with tempfile.TemporaryDirectory() as directory:
            client = TuyaClient(Path(directory))
            output = io.StringIO()
            with contextlib.redirect_stderr(output):
                client.last_poll = '{"sid":"secret"}'
                first = client.last_poll
                client.last_poll = '{"sid":"another-secret"}'
            self.assertEqual(client.last_poll, first)
            self.assertIn('[login] Login ok (session details hidden).', first)
            self.assertEqual(output.getvalue(), first + '\n')
            self.assertNotIn('secret', output.getvalue())


if __name__ == '__main__':
    unittest.main()
