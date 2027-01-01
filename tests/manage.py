#!/usr/bin/env python3
"""Tests for the script to manage the GIFT launchpad PPA and l2tbinaries."""

import contextlib
import gzip
import json
import logging
import os
import unittest

from l2tdevtools.lib import definitions
from tools import manage

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


class _TestDownloadHelper:
    """Download helper with fixed page content.

    Attributes:
      urls (list[str]): URLs that have been requested.
    """

    def __init__(self, pages=None):
        """Initializes a download helper.

        Args:
          pages (Optional[dict[str, object]]): page content per URL substring.
        """
        super().__init__()
        self._pages = pages or {}
        self.urls = []

    def DownloadPageContent(  # pylint: disable=invalid-name
        self, download_url, encoding="utf-8"
    ):
        """Retrieves the page content.

        Args:
          download_url (str): URL to download.
          encoding (Optional[str]): encoding of the page content.

        Returns:
          str: page content or None if not available.
        """
        self.urls.append(download_url)
        for substring, page_content in self._pages.items():
            if substring in download_url:
                if encoding and isinstance(page_content, bytes):
                    return page_content.decode(encoding)
                return page_content
        return None


def _CreateRepomdXML(href="repodata/primary.xml.gz", data_type="primary"):
    """Creates a repomd.xml file.

    Args:
      href (Optional[str]): location of the data.
      data_type (Optional[str]): type of the data.

    Returns:
      str: XML data.
    """
    return (
        '<repomd xmlns="http://linux.duke.edu/metadata/repo">'
        f'<data type="{data_type:s}"><location href="{href:s}"/></data></repomd>'
    )


def _CreatePrimaryXML(packages):
    """Creates a gzip compressed primary.xml file.

    Args:
      packages (list[tuple[str, str, str]]): architecture, name and version,
          where None omits the element.

    Returns:
      bytes: compressed XML data.
    """
    elements = []
    for architecture, name, version in packages:
        values = []
        if architecture is not None:
            values.append(f"<arch>{architecture:s}</arch>")
        if name is not None:
            values.append(f"<name>{name:s}</name>")
        if version is not None:
            values.append(f'<version ver="{version:s}"/>')

        elements.append(f"<package>{''.join(values):s}</package>")

    data = (
        '<metadata xmlns="http://linux.duke.edu/metadata/common">'
        f"{''.join(elements):s}</metadata>"
    )
    return gzip.compress(data.encode("utf-8"))


def _CreateSources(packages):
    """Creates a gzip compressed Launchpad Sources file.

    Args:
      packages (list[tuple[str, str]]): name and version.

    Returns:
      bytes: compressed data.
    """
    data = "".join(
        [
            f"Package: {name:s}\nVersion: {version:s}-1ppa1\n\n"
            for name, version in packages
        ]
    )
    return gzip.compress(data.encode("utf-8"))


class _TestListingOS:
    """Stand-in for the os module with a fixed order of directory entries."""

    path = os.path

    def __init__(self, entries):
        """Initializes an os stand-in.

        Args:
          entries (list[str]): names of the directory entries.
        """
        super().__init__()
        self._entries = entries

    def listdir(self, unused_path):  # pylint: disable=invalid-name
        """Lists the directory entries.

        Returns:
          list[str]: names of the directory entries.
        """
        return self._entries


class COPRProjectManagerTest(test_lib.BaseTestCase):
    """Tests for the COPR project manager."""

    # pylint: disable=protected-access

    def _CreateManager(self, repomd_xml, primary_xml=None):
        """Creates a COPR project manager with fixed page content.

        Args:
          repomd_xml (str): content of repomd.xml or None if not available.
          primary_xml (Optional[bytes]): content of primary.xml.gz.

        Returns:
          COPRProjectManager: COPR project manager.
        """
        manager = manage.COPRProjectManager("gift", distribution="42")
        manager._download_helper = _TestDownloadHelper(
            {"repomd.xml": repomd_xml, "primary.xml.gz": primary_xml}
        )
        return manager

    def testGetPackages(self):
        """Tests the GetPackages function."""
        primary_xml = _CreatePrimaryXML(
            [
                ("src", "a", "1.0"),
                ("src", "a", "2.0"),
                ("src", "a", "1.5"),
                ("x86_64", "binary", "1.0"),
                (None, "without-architecture", "1.0"),
                ("src", None, "1.0"),
                ("src", "without-version", None),
                ("src", "", "1.0"),
                ("src", "empty-version", ""),
            ]
        )
        manager = self._CreateManager(_CreateRepomdXML(), primary_xml)

        self.assertEqual(manager.GetPackages("testing"), {"a": "2.0"})
        self.assertEqual(
            manager._download_helper.urls,
            [
                "https://copr-be.cloud.fedoraproject.org/results/%40gift/testing/"
                "fedora-42-x86_64/repodata/repomd.xml",
                "https://copr-be.cloud.fedoraproject.org/results/%40gift/testing/"
                "fedora-42-x86_64/repodata/primary.xml.gz",
            ],
        )

    def testGetPackagesFailures(self):
        """Tests the GetPackages function with unavailable data."""
        for repomd_xml, expected_message in (
            (None, "Unable to retrieve repomd.xml."),
            (_CreateRepomdXML(data_type="other"), "Primary data type missing"),
            (_CreateRepomdXML(href=""), "Primary data type missing"),
            (_CreateRepomdXML(), "Unable to retrieve primary.xml.gz."),
        ):
            manager = self._CreateManager(repomd_xml)
            with self.assertLogs(level=logging.ERROR) as logs:
                self.assertIsNone(manager.GetPackages("testing"))

            self.assertIn(expected_message, logs.output[0])


class GithubRepoManagerTest(test_lib.BaseTestCase):
    """Tests for the GitHub repository manager."""

    # pylint: disable=protected-access

    def testGetDownloadURL(self):
        """Tests the _GetDownloadURL function."""
        manager = manage.GithubRepoManager()

        self.assertIsNone(manager._GetDownloadURL(None, "dev"))
        self.assertEqual(
            manager._GetDownloadURL("win64", "stable"),
            "https://github.com/log2timeline/l2tbinaries/tree/main/win64",
        )
        self.assertEqual(
            manager._GetDownloadURL("win64", "dev", use_api=True),
            "https://api.github.com/repos/log2timeline/l2tbinaries/contents/win64?"
            "ref=dev",
        )

    def testGetPackagesWithoutWheels(self):
        """Tests the GetPackages function with files that are not wheels."""
        api_page = json.dumps([{"name": "SHA256SUMS"}, {}, {"name": ""}])
        html_page = (
            '<a class="js-navigation-open" title="a" id="b" href="/x/SHA256SUMS">'
        )
        for use_api, page_content in ((True, api_page), (False, html_page)):
            manager = manage.GithubRepoManager()
            manager._download_helper = _TestDownloadHelper(
                {"l2tbinaries": page_content}
            )
            packages = manager.GetPackages("win64", "dev", use_api=use_api)
            self.assertEqual(packages, {})

    def testGetPackagesFailures(self):
        """Tests the GetPackages function with unavailable data."""
        manager = manage.GithubRepoManager()
        manager._download_helper = _TestDownloadHelper()

        with self.assertLogs(level=logging.INFO):
            self.assertIsNone(manager.GetPackages(None, "dev"))

        self.assertIsNone(manager.GetPackages("win64", "dev"))

        class TestManager(manage.GithubRepoManager):
            """GitHub repository manager without a download URL."""

            def _GetDownloadURL(self, sub_directory, track, use_api=False):
                """Fails to determine the download URL.

                Args:
                  sub_directory (str): name of the sub directory.
                  track (str): name of the track.
                  use_api (Optional[bool]): True if the API should be used.

                Returns:
                  str: None to indicate the URL is not available.
                """
                return None

        with self.assertLogs(level=logging.INFO):
            self.assertIsNone(TestManager().GetPackages("win64", "dev"))

    def testGetPackagesWithWheel(self):
        """Tests the GetPackages function with a single wheel."""
        filename = "dfvfs-20270101-py3-none-any.whl"
        api_page = json.dumps([{"name": filename}])
        html_page = (
            '<a class="js-navigation-open" title="a" id="b" ' f'href="/x/{filename:s}">'
        )
        for use_api, page_content in ((True, api_page), (False, html_page)):
            manager = manage.GithubRepoManager()
            manager._download_helper = _TestDownloadHelper(
                {"l2tbinaries": page_content}
            )
            packages = manager.GetPackages("win64", "dev", use_api=use_api)

            # Only the number of packages is checked, not the name and version.
            self.assertEqual(len(packages), 1)


class LaunchpadPPAManagerTest(test_lib.BaseTestCase):
    """Tests for the Launchpad PPA manager."""

    # pylint: disable=protected-access

    def testGetPackages(self):
        """Tests the GetPackages function."""
        manager = manage.LaunchpadPPAManager("gift", distribution="noble")
        manager._download_helper = _TestDownloadHelper(
            {"/dev/": _CreateSources([("a", "1.0"), ("b", "2.0")])}
        )

        self.assertEqual(manager.GetPackages("dev"), {"a": "1.0", "b": "2.0"})
        self.assertEqual(
            manager._download_helper.urls,
            [
                "http://ppa.launchpad.net/gift/dev/ubuntu/dists/noble/main/source/"
                "Sources.gz"
            ],
        )
        self.assertIsNone(manager.CopyPackages())

    def testGetPackagesFailures(self):
        """Tests the GetPackages function with unavailable data."""
        manager = manage.LaunchpadPPAManager("gift")
        manager._download_helper = _TestDownloadHelper(
            {"/dev/": gzip.compress(b"\xff")}
        )

        for track in ("bogus", "dev"):
            with self.assertLogs(level=logging.ERROR):
                self.assertIsNone(manager.GetPackages(track))


class PyPIManagerTest(test_lib.BaseTestCase):
    """Tests for the PyPI manager."""

    # pylint: disable=protected-access

    def testGetPackagesUnavailable(self):
        """Tests the GetPackages function with unavailable pages."""
        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile(
                "projects.ini",
                "[test]\ndownload_url: url\npypi_name: Test\n"
                "[other]\ndownload_url: url\n",
            )
            manager = manage.PyPIManager("projects.ini")

        manager._download_helper = _TestDownloadHelper()
        with self.assertLogs(level=logging.ERROR):
            self.assertEqual(manager.GetPackages(), {})

        self.assertEqual(len(manager._download_helper.urls), 2)
        self.assertEqual(
            manager._download_helper.urls[1], "https://pypi.python.org/pypi/other"
        )
        self.assertIsNone(manager.CopyPackages())

        manager = manage.PyPIManager(None)
        self.assertEqual(manager.GetPackages(), {})


class PackagesManagerTest(test_lib.BaseTestCase):
    """Tests for the packages manager."""

    # pylint: disable=protected-access

    def testComparePackages(self):
        """Tests the _ComparePackages function."""
        manager = manage.PackagesManager(None)
        reference_packages = {"new": "1.0", "newer": "2.0", "same": "1.0", "x": "1"}

        result = manager._ComparePackages(
            reference_packages, {"newer": "1.0", "same": "1.0", "x": ""}
        )
        self.assertEqual(result, ({"new": "1.0"}, {"newer": "2.0"}))

        result = manager._ComparePackages(reference_packages, None)
        self.assertEqual(result, (reference_packages, {}))

    def _CompareDirectory(self, manager, method_name, filenames, *args):
        """Compares a directory with an empty repository.

        Args:
          manager (PackagesManager): packages manager.
          method_name (str): name of the method that compares.
          filenames (list[str]): names of the files.
          args (list[str]): additional arguments of the method.

        Returns:
          dict[str, str]: new packages.
        """
        with test_lib.ReplaceAttribute(manage, "os", _TestListingOS(filenames)):
            new_packages, new_versions = getattr(manager, method_name)(
                "directory", *args
            )

        self.assertEqual(new_versions, {})
        return new_packages

    def testCompareDirectory(self):
        """Tests the CompareDirectory functions."""
        manager = manage.PackagesManager(None, distribution="noble")
        manager._copr_project_manager._download_helper = _TestDownloadHelper()
        manager._launchpad_ppa_manager._download_helper = _TestDownloadHelper()

        with self.assertLogs(level=logging.ERROR):
            new_packages = self._CompareDirectory(
                manager,
                "CompareDirectoryWithCOPRProject",
                [
                    "a-2.0-1.src.rpm",
                    "a-3.0-1.src.rpm",
                    "a-1.0-1.src.rpm",
                    "b-1.0-1.x86_64.rpm",
                ],
                "testing",
            )
        self.assertEqual(new_packages, {"a": "3.0"})

        with self.assertLogs(level=logging.ERROR):
            new_packages = self._CompareDirectory(
                manager,
                "CompareDirectoryWithLaunchpadPPATrack",
                [
                    "a_2.0-1ppa1~noble_source.changes",
                    "a_3.0-1ppa1~noble_source.changes",
                    "a_1.0-1ppa1~noble_source.changes",
                    "b_1.0-1ppa1~jammy_source.changes",
                ],
                "testing",
            )
        self.assertEqual(new_packages, {"a": "3.0"})

        new_packages = self._CompareDirectory(
            manager,
            "CompareDirectoryWithPyPI",
            [
                "a-1.0.tar.gz",
                "b-alpha-2.0.tar.gz",
                "c-beta-3.0.tar.gz",
                "d-experimental-4.0.tar.gz",
                "e-1.0.zip",
            ],
        )
        self.assertEqual(new_packages, {"a": "1.0", "b": "2.0", "c": "3.0", "d": "4.0"})

    def testCompareDirectoryWithCSV(self):
        """Tests the CompareDirectoryWithCSV function."""
        manager = manage.PackagesManager(None)
        filenames = [
            "a-2.0.tar.gz",
            "a-3.0.zip",
            "a-1.0.tar.gz",
            "b_2.0.orig.tar.gz",
            "c-alpha-1.0.tar.gz",
            "d-beta-1.0.zip",
            "e-experimental-1.0.tar.gz",
            "f_1.0-1.debian.tar.gz",
            "g-1.0-1.tar.gz",
            "README",
        ]

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("file.csv", "project,version\na,2.5\nb,1.0\n")
            with test_lib.ReplaceAttribute(manage, "os", _TestListingOS(filenames)):
                result = manager.CompareDirectoryWithCSV("packages", "file.csv")

        self.assertEqual(
            result, ({"c": "1.0", "d": "1.0", "e": "1.0"}, {"a": "3.0", "b": "2.0"})
        )

    def testGetMachineTypeSubDirectory(self):
        """Tests the GetMachineTypeSubDirectory function."""
        manager = manage.PackagesManager(None)

        for machine_type, expected_result in (("x86", "win32"), ("amd64", "win64")):
            result = manager.GetMachineTypeSubDirectory(
                preferred_machine_type=machine_type,
                preferred_operating_system="Windows",
            )
            self.assertEqual(result, expected_result)

        for machine_type, operating_system in (
            ("arm64", "Windows"),
            ("amd64", "Linux"),
        ):
            with self.assertLogs(level=logging.ERROR):
                result = manager.GetMachineTypeSubDirectory(
                    preferred_machine_type=machine_type,
                    preferred_operating_system=operating_system,
                )
            self.assertIsNone(result)

        test_platform = build_test_lib.TestPlatform(
            machine="AMD64", operating_system="Windows"
        )
        with test_lib.ReplaceAttribute(manage, "platform", test_platform):
            self.assertEqual(manager.GetMachineTypeSubDirectory(), "win64")

    def testCompareDirectoryWithGithubRepo(self):
        """Tests the CompareDirectoryWithGithubRepo function with wheels."""
        manager = manage.PackagesManager(None)
        manager._github_repo_manager._download_helper = _TestDownloadHelper()

        # Wheels of the same package are reported once, in any listing order.
        filenames = [
            "a-1.0-py3-none-win_amd64.whl",
            "a-1.0-py3-abi3-win32.whl",
            "a-1.0-py3-none-win32.whl",
        ]
        new_packages = self._CompareDirectory(
            manager, "CompareDirectoryWithGithubRepo", filenames, "win64", "testing"
        )

        # Only the number of packages is checked, not the name and version.
        self.assertEqual(len(new_packages), 1)


class ManageScriptTest(test_lib.BaseTestCase):
    """Tests for the Main function."""

    def _Run(self, arguments, pages):
        """Runs the script with fixed page content.

        Args:
          arguments (list[str]): command line arguments.
          pages (dict[str, object]): page content per URL substring.

        Returns:
          tuple[int, str, list[str]]: exit code, output and requested URLs.
        """
        download_helper = _TestDownloadHelper(pages)

        class TestInterfaceModule:
            """Stand-in for the download helper interface module."""

            @staticmethod
            def DownloadHelper(unused_url):  # pylint: disable=invalid-name
                """Creates a download helper.

                Returns:
                  _TestDownloadHelper: download helper.
                """
                return download_helper

        test_platform = build_test_lib.TestPlatform(operating_system="Windows")

        with test_lib.ReplaceAttribute(manage, "interface", TestInterfaceModule):
            with test_lib.ReplaceAttribute(manage, "platform", test_platform):
                exit_code, output = test_lib.RunMain(manage, arguments)

        return exit_code, output, download_helper.urls

    def testMainCompareTracks(self):
        """Tests the Main function comparing tracks."""
        pages = {
            "/testing/ubuntu": _CreateSources([("a", "2.0"), ("b", "1.0")]),
            "/dev/ubuntu": _CreateSources([("a", "1.0")]),
            "/staging/ubuntu": _CreateSources([("c", "1.0")]),
            "/stable/ubuntu": _CreateSources([("c", "1.0")]),
        }
        exit_code, output, _ = self._Run(["launchpad-diff-dev"], pages)

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            output,
            "Difference between Launchpad tracks: testing and dev\n\n"
            "New packages:\n  b\n\nNew versions:\n  a\n\n",
        )

        for action, reference_track, track in (
            ("launchpad-diff-staging", "dev", "staging"),
            ("launchpad-diff-stable", "staging", "stable"),
        ):
            exit_code, output, _ = self._Run([action], pages)
            self.assertEqual(exit_code, 0)
            self.assertIn(f"tracks: {reference_track:s} and {track:s}\n", output)

        copr_pages = {
            "repomd.xml": _CreateRepomdXML(),
            "primary.xml.gz": _CreatePrimaryXML([("src", "a", "1.0")]),
        }
        l2tbinaries_pages = {"l2tbinaries": "<html></html>"}

        for tool, pages in (("copr", copr_pages), ("l2tbinaries", l2tbinaries_pages)):
            for track, reference_track in (
                ("dev", "testing"),
                ("staging", "dev"),
                ("stable", "staging"),
            ):
                arguments = [f"{tool:s}-diff-{track:s}", "--machine-type", "amd64"]
                exit_code, output, urls = self._Run(arguments, pages)

                self.assertEqual(exit_code, 0)
                self.assertIn(f": {reference_track:s} and {track:s}", output)
                self.assertIn("New packages:\n\nNew versions:\n\n", output)
                self.assertGreaterEqual(len(urls), 2)

    def testMainCompareDirectory(self):
        """Tests the Main function comparing a directory."""
        with test_lib.TempWorkingDirectory():
            os.mkdir("builds")
            test_lib.CreateTestFile("file.csv", "project,version\n")
            for filename in (
                "plaso-1.0.tar.gz",
                f"a_1.0-1ppa1~{definitions.DEFAULT_UBUNTU_DISTRIBUTION:s}_source"
                ".changes",
                "b-1.0-1.src.rpm",
            ):
                test_lib.CreateTestFile(os.path.join("builds", filename))

            for action, expected_header, expected_package in (
                ("copr-diff-testing", "and COPR project: testing", "b"),
                ("csv-diff", "and CSV", "plaso"),
                ("l2tbinaries-diff-testing", "and testing for: win64", None),
                ("launchpad-diff-testing", "and Launchpad track: testing", "a"),
                ("pypi-diff", "and release", "plaso"),
            ):
                arguments = [
                    action,
                    "--build-directory",
                    "builds",
                    "--csv-file",
                    "file.csv",
                    "--machine-type",
                    "amd64",
                ]
                context = contextlib.nullcontext()
                if action in (
                    "copr-diff-testing",
                    "launchpad-diff-testing",
                    "pypi-diff",
                ):
                    context = self.assertLogs(level=logging.ERROR)

                with context:
                    exit_code, output, _ = self._Run(arguments, {})

                self.assertEqual(exit_code, 0)
                self.assertIn(f"Difference between: builds {expected_header:s}", output)
                if expected_package:
                    self.assertIn(f"New packages:\n  {expected_package:s}\n", output)

    def testMainMissingConfiguration(self):
        """Tests the Main function without a configuration file."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            exit_code, output, urls = self._Run(["pypi-diff", "-c", temp_directory], {})

        self.assertEqual(exit_code, 1)
        projects_file = os.path.join(temp_directory, "projects.ini")
        self.assertIn(f"No such config file: {projects_file:s}", output)
        self.assertEqual(urls, [])

    def testRunScript(self):
        """Tests running the script as a program."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            exit_code, output = test_lib.RunScript(
                "manage.py", ["pypi-diff", "-c", temp_directory]
            )

        self.assertEqual(exit_code, 1)
        self.assertIn("No such config file: ", output)


if __name__ == "__main__":
    unittest.main()
