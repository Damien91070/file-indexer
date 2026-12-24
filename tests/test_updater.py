import unittest
from unittest.mock import patch
import updater

class Updates(unittest.TestCase):
    def test_execution_blocked(self):
        with patch('subprocess.Popen') as popen:
            with self.assertRaises(RuntimeError):
                updater.launch('setup.exe', True)
            popen.assert_not_called()
    def test_versions(self):
        self.assertGreater(updater.version('v2.4.10'), updater.version(updater.VERSION))
        self.assertIsNone(updater.version('v2.4.5-beta'))
