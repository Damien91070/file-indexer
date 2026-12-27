import io
import json
import unittest
from unittest.mock import patch
import updater


class SourceReleaseUpdates(unittest.TestCase):

    def check_release(self, tag, assets=None, prerelease=False):
        release = {
            "tag_name": tag,
            "draft": False,
            "prerelease": prerelease,
            "assets": assets or []
        }

        with patch.object(
            updater, "fetch",
            return_value=io.StringIO(json.dumps(release))
        ):
            return updater.check()

    def test_source_only_release(self):
        result = self.check_release("v2.4.15")
        self.assertEqual(result, ("v2.4.15", None, None))

    def test_same_version(self):
        self.assertIsNone(self.check_release("v2.4.14"))

    def test_older_version(self):
        self.assertIsNone(self.check_release("v2.4.8"))

    def test_prerelease_ignored(self):
        self.assertIsNone(
            self.check_release("v2.4.15", prerelease=True)
        )

    def test_release_with_installer(self):
        name = "FileIndexer-Setup-v2.4.15-x64.exe"
        base = f"https://github.com/{updater.REPO}/releases/download/v2.4.15/"

        assets = [
            {"name": name, "browser_download_url": base + name},
            {"name": name + ".sha256",
             "browser_download_url": base + name + ".sha256"}
        ]

        self.assertEqual(
            self.check_release("v2.4.15", assets),
            ("v2.4.15", base + name, base + name + ".sha256")
        )

    def test_download_without_installer_blocked(self):
        with self.assertRaises(updater.ReleaseUnavailable):
            updater.download(("v2.4.15", None, None))
