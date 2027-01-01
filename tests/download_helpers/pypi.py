#!/usr/bin/env python3
"""Tests for the download helper object implementations."""

import re
import shlex
import subprocess
import unittest

from l2tdevtools import projects
from l2tdevtools.download_helpers import pypi

from tests import test_lib


class PyPIDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the PyPi download helper."""

    _DOWNLOAD_URL = "https://pypi.org/project/dfvfs"
    _GIT_URL = "https://github.com/log2timeline/dfvfs.git"

    _PROJECT_NAME = "dfvfs"
    _PROJECT_VERSION = "20261225"
    _PYPI_VERSION = "20261225"

    @classmethod
    def setUpClass(cls):
        """Determines the project version from the latest git tag."""
        arguments = shlex.split(f"git ls-remote --tags {cls._GIT_URL:s}")

        try:
            with subprocess.Popen(
                arguments, stderr=subprocess.PIPE, stdout=subprocess.PIPE
            ) as process:
                output, _ = process.communicate()
                if process.returncode != 0:
                    return

        except OSError:
            return

        output = output.decode("ascii")

        latest_version = "0"
        for line in output.split("\n"):
            line = line.strip()
            if "refs/tags/" in line and not line.endswith("^{}"):
                _, _, version = line.rpartition("refs/tags/")
                latest_version = max(latest_version, version)

        cls._PROJECT_VERSION = latest_version

    def testGetLatestVersion(self):
        """Tests the GetLatestVersion functions."""
        download_helper = pypi.PyPIDownloadHelper(self._DOWNLOAD_URL)

        latest_version = download_helper.GetLatestVersion(self._PROJECT_NAME, None)

        self.assertEqual(latest_version, self._PYPI_VERSION)

    def testGetDownloadURL(self):
        """Tests the GetDownloadURL functions."""
        download_helper = pypi.PyPIDownloadHelper(self._DOWNLOAD_URL)

        expected_download_url_regexp = re.compile(
            f"https://files.pythonhosted.org/packages/"
            f"[\\da-f/]+{self._PROJECT_NAME:s}-\\d{{8}}.tar.gz"
        )

        download_url = download_helper.GetDownloadURL(
            self._PROJECT_NAME, self._PYPI_VERSION
        )

        self.assertRegex(download_url, expected_download_url_regexp)

    def testGetProjectIdentifier(self):
        """Tests the GetProjectIdentifier functions."""
        download_helper = pypi.PyPIDownloadHelper(self._DOWNLOAD_URL)

        project_identifier = download_helper.GetProjectIdentifier()

        self.assertEqual(project_identifier, f"org.pypi.{self._PROJECT_NAME:s}")


class _TestPyPIDownloadHelper(pypi.PyPIDownloadHelper):
    """PyPI download helper with fixed page content."""

    page_content = None

    def DownloadPageContent(self, download_url, encoding="utf-8"):
        """Retrieves the fixed page content.

        Args:
          download_url (str): URL to download.
          encoding (Optional[str]): encoding of the page content.

        Returns:
          str: page content or None if not available.
        """
        return self.page_content


class PyPIDownloadHelperOfflineTest(test_lib.BaseTestCase):
    """Tests for the PyPI download helper that do not use the network."""

    # pylint: disable=protected-access

    _BASE_URL = "https://files.pythonhosted.org/packages/0a/1b/2c"

    def _CreateHelper(self, filenames):
        """Creates a download helper for a project page with specific files.

        Args:
          filenames (list[str]): names of the files.

        Returns:
          PyPIDownloadHelper: download helper.
        """
        download_helper = _TestPyPIDownloadHelper(
            "http://pypi.org/project/test", source_name="source"
        )
        download_helper.page_content = "\n".join(
            [f'"{self._BASE_URL:s}/{filename:s}"' for filename in filenames]
        )
        return download_helper

    def testInitializeUnsupportedURL(self):
        """Tests the __init__ function with an unsupported URL."""
        for download_url in (
            "http://pypi.org/project",
            "http://example.com/project/test",
            "http://pypi.org/simple/test",
        ):
            with self.assertRaises(ValueError):
                pypi.PyPIDownloadHelper(download_url)

    def testGetAvailableVersions(self):
        """Tests the _GetAvailableVersions function."""
        download_helper = self._CreateHelper([])

        available_versions = download_helper._GetAvailableVersions(
            ["1.2", "", "2!3.4", "1.0.post1"]
        )
        self.assertEqual(
            available_versions,
            {"1.2": [0, 1, 2], "2!3.4": [2, 3, 4], "1.0.post1": [0, 1, 0]},
        )

    def testGetLatestVersion(self):
        """Tests the GetLatestVersion function."""
        download_helper = self._CreateHelper(
            ["source-1.9.tar.gz", "source-1.10.zip", "source-2.0.tar.bz2"]
        )
        self.assertEqual(download_helper.GetLatestVersion("test", None), "2.0")

        for version_string, expected_version in (
            ("==1.0", "1.0"),
            (">=1.0,<2.0", "1.10"),
        ):
            version_definition = projects.ProjectVersionDefinition(version_string)
            version = download_helper.GetLatestVersion("test", version_definition)
            self.assertEqual(version, expected_version)

        for page_content in (None, "no files"):
            download_helper.page_content = page_content
            self.assertIsNone(download_helper.GetLatestVersion("test", None))

    def testGetDownloadURL(self):
        """Tests the GetDownloadURL function."""
        download_helper = self._CreateHelper(["source-1.0.tar.gz"])

        download_url = download_helper.GetDownloadURL("test", "1.0")
        self.assertEqual(download_url, f"{self._BASE_URL:s}/source-1.0.tar.gz")

        self.assertIsNone(download_helper.GetDownloadURL("test", "2.0"))

        download_helper.page_content = None
        self.assertIsNone(download_helper.GetDownloadURL("test", "1.0"))


if __name__ == "__main__":
    unittest.main()
