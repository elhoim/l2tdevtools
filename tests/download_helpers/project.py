#!/usr/bin/env python3
"""Tests for the project download helper."""

import logging
import os
import unittest

from l2tdevtools.download_helpers import project

from tests import test_lib


class _TestDownloadHelper(project.ProjectDownloadHelper):
    """Project download helper that creates files instead of downloading."""

    def __init__(self, filename):
        """Initializes a download helper.

        Args:
          filename (str): name of the downloaded file or None if not available.
        """
        super().__init__("url")
        self._filename = filename

    def DownloadFile(self, download_url):
        """Creates the downloaded file.

        Args:
          download_url (str): URL to download.

        Returns:
          str: filename.
        """
        test_lib.CreateTestFile(self._filename, "new")
        return self._filename

    def GetDownloadURL(self, project_name, project_version):
        """Retrieves the download URL.

        Args:
          project_name (str): name of the project.
          project_version (str): version of the project.

        Returns:
          str: download URL or None if not available.
        """
        if not self._filename:
            return None
        return f"https://example.com/{self._filename:s}"

    def GetProjectIdentifier(self):
        """Retrieves the project identifier.

        Returns:
          str: project identifier.
        """
        return "org.test"


class ProjectDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the project download helper."""

    # pylint: disable=protected-access

    def testGetLatestVersion(self):
        """Tests the _GetLatestVersion function."""
        download_helper = _TestDownloadHelper("file")
        available_versions = {"1.0": [1, 0], "3.0": [3, 0], "2.0": [2, 0]}

        for earliest_version, latest_version, expected_version in (
            (None, None, "3.0"),
            (None, ["<", "3", "0"], "2.0"),
            (None, ["<=", "3", "0"], "3.0"),
            (None, ["<=", "2", "5"], "2.0"),
            ([">", "2", "0"], None, "3.0"),
            ([">", "3", "0"], None, None),
            ([">=", "3", "0"], None, "3.0"),
            ([">=", "3", "1"], None, None),
            ([">", "1", "0"], ["<", "3", "0"], "2.0"),
        ):
            version = download_helper._GetLatestVersion(
                earliest_version, latest_version, available_versions
            )
            self.assertEqual(version, expected_version)

        version = download_helper._GetLatestVersion(
            None,
            ["<", "2", "0"],
            {"1.0": [0, 1, 0], "2.0": [0, 2, 0]},
            with_epoch=True,
        )
        self.assertEqual(version, "1.0")

    def testDownload(self):
        """Tests the Download function."""
        for filename in ("1.0.tar.gz", "release-1.0.tar.gz", "v1.0.tar.gz"):
            download_helper = _TestDownloadHelper(filename)

            with test_lib.TempWorkingDirectory():
                test_lib.CreateTestFile("test-1.0.tar.gz", "old")

                result = download_helper.Download("test", "1.0")

                self.assertEqual(result, "test-1.0.tar.gz")
                self.assertEqual(os.listdir("."), ["test-1.0.tar.gz"])
                self.assertEqual(test_lib.ReadTestFile(result), "new")

        download_helper = _TestDownloadHelper("other-1.0.tar.gz")
        with test_lib.TempWorkingDirectory():
            result = download_helper.Download("test", "1.0")
            self.assertEqual(result, "other-1.0.tar.gz")

        download_helper = _TestDownloadHelper(None)
        with self.assertLogs(level=logging.WARNING):
            self.assertIsNone(download_helper.Download("test", "1.0"))


if __name__ == "__main__":
    unittest.main()
