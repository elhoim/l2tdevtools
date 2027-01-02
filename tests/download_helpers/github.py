#!/usr/bin/env python3
"""Tests for the download helper object implementations."""

import shlex
import subprocess
import unittest

from l2tdevtools import projects
from l2tdevtools.download_helpers import github

from tests import test_lib


class PefileGitHubReleasesDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the pefile GitHub releases download helper."""

    _DOWNLOAD_URL = "https://github.com/erocarrera/pefile/releases"
    _GIT_URL = "https://github.com/erocarrera/pefile.git"

    _PROJECT_ORGANIZATION = "erocarrera"
    _PROJECT_NAME = "pefile"
    _PROJECT_VERSION = "2024.8.26"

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

        latest_version = ("0", "0", "0")
        for line in output.split("\n"):
            line = line.strip()
            if "refs/tags/" in line and not line.endswith("^{}"):
                _, _, version = line.rpartition("refs/tags/")
                if version.startswith("pefile-"):
                    version = version[7:]
                elif version.startswith("v"):
                    version = version[1:]
                version = tuple(version.split("."))
                latest_version = max(latest_version, version)

        cls._PROJECT_VERSION = ".".join(latest_version)

    def testGetLatestVersion(self):
        """Tests the GetLatestVersion functions."""
        download_helper = github.GitHubReleasesDownloadHelper(
            self._DOWNLOAD_URL, release_prefix="pefile-", release_tag_prefix="v"
        )

        latest_version = download_helper.GetLatestVersion(self._PROJECT_NAME, None)

        self.assertEqual(latest_version, self._PROJECT_VERSION)

    def testGetDownloadURL(self):
        """Tests the GetDownloadURL functions."""
        download_helper = github.GitHubReleasesDownloadHelper(
            self._DOWNLOAD_URL, release_prefix="pefile-", release_tag_prefix="v"
        )

        download_url = download_helper.GetDownloadURL(
            self._PROJECT_NAME, self._PROJECT_VERSION
        )

        expected_download_url = (
            f"https://github.com/{self._PROJECT_ORGANIZATION:s}/"
            f"{self._PROJECT_NAME:s}/releases/download/"
            f"v{self._PROJECT_VERSION:s}/pefile-{self._PROJECT_VERSION:s}.tar.gz"
        )

        self.assertEqual(download_url, expected_download_url)

    def testGetProjectIdentifier(self):
        """Tests the GetProjectIdentifier functions."""
        download_helper = github.GitHubReleasesDownloadHelper(
            self._DOWNLOAD_URL, release_prefix="pefile-", release_tag_prefix="v"
        )

        project_identifier = download_helper.GetProjectIdentifier()

        expected_project_identifier = (
            f"com.github.{self._PROJECT_ORGANIZATION:s}.{self._PROJECT_NAME:s}"
        )

        self.assertEqual(project_identifier, expected_project_identifier)


class LibyalGitHubReleasesDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the libyal GitHub releases download helper."""

    _DOWNLOAD_URL = "https://github.com/libyal/libevt/releases"
    _GIT_URL = "https://github.com/libyal/libevt.git"

    _PROJECT_ORGANIZATION = "libyal"
    _PROJECT_NAME = "libevt"
    _PROJECT_STATUS = "alpha"
    _PROJECT_VERSION = "20260705"

    @classmethod
    def setUpClass(cls):
        """Determines the project version from the latest git tag."""
        arguments = shlex.split("git ls-remote --tags {cls._GIT_URL:s}")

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
        download_helper = github.GitHubReleasesDownloadHelper(self._DOWNLOAD_URL)

        latest_version = download_helper.GetLatestVersion(self._PROJECT_NAME, None)

        self.assertEqual(latest_version, self._PROJECT_VERSION)

    def testGetDownloadURL(self):
        """Tests the GetDownloadURL functions."""
        download_helper = github.GitHubReleasesDownloadHelper(self._DOWNLOAD_URL)

        download_url = download_helper.GetDownloadURL(
            self._PROJECT_NAME, self._PROJECT_VERSION
        )

        expected_download_url = (
            f"https://github.com/{self._PROJECT_ORGANIZATION:s}/"
            f"{self._PROJECT_NAME:s}/releases/download/{self._PROJECT_VERSION:s}/"
            f"{self._PROJECT_NAME:s}-{self._PROJECT_STATUS:s}-"
            f"{self._PROJECT_VERSION:s}.tar.gz"
        )

        self.assertEqual(download_url, expected_download_url)

    def testGetProjectIdentifier(self):
        """Tests the GetProjectIdentifier functions."""
        download_helper = github.GitHubReleasesDownloadHelper(self._DOWNLOAD_URL)

        project_identifier = download_helper.GetProjectIdentifier()

        expected_project_identifier = (
            f"com.github.{self._PROJECT_ORGANIZATION:s}.{self._PROJECT_NAME:s}"
        )

        self.assertEqual(project_identifier, expected_project_identifier)


class Log2TimelineGitHubReleasesDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the log2timeline GitHub releases download helper."""

    _DOWNLOAD_URL = "https://github.com/log2timeline/dfvfs/releases"
    _GIT_URL = "https://github.com/log2timeline/dfvfs.git"

    _PROJECT_ORGANIZATION = "log2timeline"
    _PROJECT_NAME = "dfvfs"
    _PROJECT_VERSION = "20260411"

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
        download_helper = github.GitHubReleasesDownloadHelper(self._DOWNLOAD_URL)

        latest_version = download_helper.GetLatestVersion(self._PROJECT_NAME, None)

        self.assertEqual(latest_version, self._PROJECT_VERSION)

    def testGetDownloadURL(self):
        """Tests the GetDownloadURL functions."""
        download_helper = github.GitHubReleasesDownloadHelper(self._DOWNLOAD_URL)

        download_url = download_helper.GetDownloadURL(
            self._PROJECT_NAME, self._PROJECT_VERSION
        )

        expected_download_url = (
            f"https://github.com/{self._PROJECT_ORGANIZATION:s}/"
            f"{self._PROJECT_NAME:s}/releases/download/{self._PROJECT_VERSION:s}/"
            f"{self._PROJECT_NAME:s}-{self._PROJECT_VERSION:s}.tar.gz"
        )

        self.assertEqual(download_url, expected_download_url)

    def testGetProjectIdentifier(self):
        """Tests the GetProjectIdentifier functions."""
        download_helper = github.GitHubReleasesDownloadHelper(self._DOWNLOAD_URL)

        project_identifier = download_helper.GetProjectIdentifier()

        expected_project_identifier = (
            f"com.github.{self._PROJECT_ORGANIZATION:s}.{self._PROJECT_NAME:s}"
        )

        self.assertEqual(project_identifier, expected_project_identifier)


class _TestGitHubReleasesDownloadHelper(github.GitHubReleasesDownloadHelper):
    """GitHub releases download helper with fixed page content."""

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


def _CreateReleaseLink(tag, title):
    """Creates a link of a GitHub releases page.

    Args:
      tag (str): git tag of the release.
      title (str): title of the release.

    Returns:
      str: HTML link.
    """
    return f'<a href="/org/repo/releases/tag/{tag:s}" class="a">{title:s}</a>\n'


class GitHubReleasesDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the GitHub releases download helper without the network."""

    # pylint: disable=protected-access

    _DOWNLOAD_URL = "https://github.com/org/repo/releases"

    def _CreateHelper(self, tags, **kwargs):
        """Creates a download helper for a releases page with specific tags.

        Args:
          tags (list[str]): git tags of the releases.
          kwargs (dict[str, object]): keyword arguments of the download helper.

        Returns:
          GitHubReleasesDownloadHelper: download helper.
        """
        download_helper = _TestGitHubReleasesDownloadHelper(
            self._DOWNLOAD_URL, **kwargs
        )
        download_helper.page_content = "".join(
            [_CreateReleaseLink(tag, f"repo {tag:s}") for tag in tags]
        )
        return download_helper

    def testInitializeUnsupportedURL(self):
        """Tests the __init__ function with an unsupported URL."""
        for download_url in (
            "https://github.com/org",
            "https://example.com/org/repo/releases",
        ):
            with self.assertRaises(ValueError):
                github.GitHubReleasesDownloadHelper(download_url)

    def testGetAvailableVersions(self):
        """Tests the _GetAvailableVersions function."""
        download_helper = self._CreateHelper([], release_tag_prefix="v")

        available_versions = download_helper._GetAvailableVersions(
            ["v1.2-3", "", "2.0"]
        )
        self.assertEqual(available_versions, {"1.2-3": [1, 2, 3], "2.0": [2, 0]})

    def testGetLatestVersion(self):
        """Tests the GetLatestVersion function."""
        download_helper = self._CreateHelper(["1.9", "1.10", "2.0"])

        self.assertEqual(download_helper.GetLatestVersion("repo", None), "2.0")

        for version_string, expected_version in (
            ("==1.0", "1.0"),
            (">=1.0,<2.0", "1.10"),
            (">=1.0,<1.10", "1.9"),
        ):
            version_definition = projects.ProjectVersionDefinition(version_string)
            version = download_helper.GetLatestVersion("repo", version_definition)
            self.assertEqual(version, expected_version)

        for page_content in (None, "no releases"):
            download_helper.page_content = page_content
            self.assertIsNone(download_helper.GetLatestVersion("repo", None))

    def testGetDownloadURL(self):
        """Tests the GetDownloadURL function."""
        base_url = "https://github.com/org/repo"
        for kwargs, expected_url in (
            (
                {"release_is_archive": True},
                f"{base_url:s}/archive/refs/tags/1.0.tar.gz",
            ),
            (
                {"release_prefix": "repo-"},
                f"{base_url:s}/releases/download/1.0/repo-1.0.tar.gz",
            ),
            ({}, f"{base_url:s}/releases/download/1.0/repo-1.0.tar.gz"),
        ):
            download_helper = self._CreateHelper(["1.0"], **kwargs)
            download_url = download_helper.GetDownloadURL("repo", "1.0")
            self.assertEqual(download_url, expected_url)

        # Multiple releases that match the version.
        download_helper = self._CreateHelper([])
        download_helper.page_content = "".join(
            [_CreateReleaseLink(tag, "release") for tag in ("1.0", "1.0.1")]
        )
        self.assertIsNone(download_helper.GetDownloadURL("repo", "1.0"))

        download_helper.page_content = None
        self.assertIsNone(download_helper.GetDownloadURL("repo", "1.0"))


if __name__ == "__main__":
    unittest.main()
