#!/usr/bin/env python3
"""Tests for the update tool."""

import glob
import json
import logging
import os
import sys
import unittest

from l2tdevtools import projects
from tools import update

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


class GithubRepoDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the GitHub repo download helper class."""

    # pylint: disable=protected-access

    _DOWNLOAD_URL = "https://github.com/ForensicArtifacts/artifacts/releases"

    _PROJECT_NAME = "artifacts"
    _PROJECT_VERSION = "20260421"

    def testGetPackageDownloadURLs(self):
        """Tests the GetPackageDownloadURLs function."""
        download_helper = update.GithubRepoDownloadHelper(
            self._DOWNLOAD_URL, branch="dev"
        )
        package_download_urls = download_helper.GetPackageDownloadURLs(
            preferred_machine_type="amd64", preferred_operating_system="Windows"
        )
        if (sys.version_info[0], sys.version_info[1]) not in (
            download_helper._SUPPORTED_PYTHON_VERSIONS
        ):
            self.assertIsNone(package_download_urls)

        else:
            self.assertIsNotNone(package_download_urls)

            expected_url = (
                f"https://github.com/log2timeline/l2tbinaries/raw/dev/win64/"
                f"{self._PROJECT_NAME:s}-{self._PROJECT_VERSION:s}-py3-none-any.whl"
            )
            self.assertIn(expected_url, package_download_urls)


class DependencyUpdaterTest(test_lib.BaseTestCase):
    """Tests for the dependency updater class."""

    # pylint: disable=protected-access

    _PROJECT_NAME = "dfvfs"
    _PROJECT_VERSION = "20260924"

    def testGetAvailableWheelPackages(self):
        """Tests the _GetAvailableWheelPackages function."""
        dependency_updater = update.DependencyUpdater(
            download_track="dev",
            preferred_machine_type="amd64",
            preferred_operating_system="Windows",
        )
        available_packages = dependency_updater._GetAvailableWheelPackages()

        if (sys.version_info[0], sys.version_info[1]) not in (
            update.GithubRepoDownloadHelper._SUPPORTED_PYTHON_VERSIONS
        ):
            self.assertEqual(available_packages, [])

        else:
            self.assertNotEqual(available_packages, [])

            for package_download in available_packages:
                if package_download.name == self._PROJECT_NAME:
                    expected_package_filename = (
                        f"{self._PROJECT_NAME:s}-{self._PROJECT_VERSION:s}-"
                        f"py3-none-any.whl"
                    )
                    self.assertEqual(
                        package_download.filename, expected_package_filename
                    )

                    expected_package_version = [self._PROJECT_VERSION]
                    self.assertEqual(package_download.version, expected_package_version)

    def testUpdatePackages(self):
        """Tests the UpdatePackages function."""
        projects_file = os.path.join("data", "projects.ini")

        if (sys.version_info[0], sys.version_info[1]) in (
            update.GithubRepoDownloadHelper._SUPPORTED_PYTHON_VERSIONS
        ):
            with test_lib.TempDirectory() as temp_directory:
                dependency_updater = update.DependencyUpdater(
                    download_directory=temp_directory,
                    download_only=True,
                    download_track="dev",
                    preferred_machine_type="amd64",
                    preferred_operating_system="Windows",
                )
                dependency_updater.UpdatePackages(projects_file, [self._PROJECT_NAME])

                glob_results = sorted(glob.glob(os.path.join(temp_directory, "*.whl")))

                self.assertEqual(len(glob_results), 1)

                expected_filename = (
                    f"{self._PROJECT_NAME:s}-{self._PROJECT_VERSION:s}-"
                    f"py3-none-any.whl"
                )
                expected_path = os.path.join(temp_directory, expected_filename)
                self.assertEqual(glob_results[0], expected_path)


class _TestSys:
    """Stand-in for the sys module with a fixed Python version."""

    executable = "python"

    def __init__(self, major_version=3, minor_version=12):
        """Initializes a sys stand-in.

        Args:
          major_version (Optional[int]): major version of Python.
          minor_version (Optional[int]): minor version of Python.
        """
        super().__init__()
        self.version_info = (major_version, minor_version, 0)


class _TestRepoDownloadHelper(update.GithubRepoDownloadHelper):
    """GitHub repository download helper with fixed content.

    Attributes:
      downloads (list[tuple[str, str]]): downloaded URL and working directory.
    """

    def __init__(self, page_content=None, package_urls=None):
        """Initializes a download helper.

        Args:
          page_content (Optional[str]): fixed page content.
          package_urls (Optional[list[str]]): fixed package download URLs.
        """
        super().__init__("url")
        self._package_urls = package_urls
        self._page_content = page_content
        self.downloads = []

    def DownloadFile(self, download_url):
        """Records a download.

        Args:
          download_url (str): URL to download.
        """
        self.downloads.append((download_url, os.getcwd()))

    def DownloadPageContent(self, download_url, encoding="utf-8"):
        """Retrieves the fixed page content.

        Args:
          download_url (str): URL to download.
          encoding (Optional[str]): encoding of the page content.

        Returns:
          str: page content or None if not available.
        """
        return self._page_content

    def GetPackageDownloadURLs(self, **kwargs):  # pylint: disable=arguments-differ
        """Retrieves the package download URLs.

        Args:
          kwargs (dict[str, object]): keyword arguments of the base class.

        Returns:
          list[str]: package download URLs.
        """
        if self._package_urls is not None:
            return self._package_urls
        return super().GetPackageDownloadURLs(**kwargs)


def _CreateEmbeddedDataPage(paths):
    """Creates a GitHub tree page.

    Args:
      paths (list[str]): paths of the items in the tree.

    Returns:
      str: page content.
    """
    json_data = json.dumps(
        {
            "payload": {
                "codeViewTreeRoute": {
                    "tree": {"items": [{"path": path} for path in paths]}
                }
            }
        },
        separators=(",", ":"),
    )
    return (
        '<script type="application/json" data-target="react-app.embeddedData">'
        f"{json_data:s}</script>"
    )


class GithubRepoDownloadHelperOfflineTest(test_lib.BaseTestCase):
    """Tests for the GitHub repo download helper without the network."""

    # pylint: disable=protected-access

    def testGetDownloadURL(self):
        """Tests the _GetDownloadURL function."""
        download_helper = update.GithubRepoDownloadHelper("url", branch="dev")

        with test_lib.ReplaceAttribute(update, "sys", _TestSys()):
            url = download_helper._GetDownloadURL(
                preferred_machine_type="x86", preferred_operating_system="Windows"
            )
            self.assertEqual(
                url, "https://github.com/log2timeline/l2tbinaries/tree/dev/win32"
            )

            url = download_helper._GetDownloadURL(
                preferred_machine_type="amd64",
                preferred_operating_system="Windows",
                use_api=True,
            )
            self.assertEqual(
                url,
                "https://api.github.com/repos/log2timeline/l2tbinaries/contents/"
                "win64?ref=dev",
            )

    def testGetDownloadURLUnsupported(self):
        """Tests the _GetDownloadURL function with unsupported systems."""
        download_helper = update.GithubRepoDownloadHelper("url")

        for test_sys, machine_type, operating_system, expected_message in (
            (_TestSys(), "amd64", "Linux", "Operating system: Linux"),
            (_TestSys(3, 9), "amd64", "Windows", "Python version: 3.9"),
            (_TestSys(), "arm64", "Windows", "CPU architecture: arm64"),
        ):
            with test_lib.ReplaceAttribute(update, "sys", test_sys):
                with self.assertLogs(level=logging.INFO) as logs:
                    urls = download_helper.GetPackageDownloadURLs(
                        preferred_machine_type=machine_type,
                        preferred_operating_system=operating_system,
                    )

            self.assertIsNone(urls)
            self.assertIn(expected_message, logs.output[0])

    def testGetMachineTypeSubDirectoryOfHost(self):
        """Tests _GetMachineTypeSubDirectory without preferred values."""
        test_platform = build_test_lib.TestPlatform(
            machine="AMD64", operating_system="Windows"
        )
        download_helper = update.GithubRepoDownloadHelper("url")

        with test_lib.ReplaceAttribute(update, "sys", _TestSys()):
            with test_lib.ReplaceAttribute(update, "platform", test_platform):
                result = download_helper._GetMachineTypeSubDirectory()

        self.assertEqual(result, "win64")

    def testGetPackageDownloadURLsFromPage(self):
        """Tests the GetPackageDownloadURLs function with fixed content."""
        arguments = {
            "preferred_machine_type": "amd64",
            "preferred_operating_system": "Windows",
        }
        for page_content, use_api, expected_urls in (
            (None, False, None),
            ("<html></html>", False, []),
            (
                _CreateEmbeddedDataPage(["win64/a.whl"]),
                False,
                ["https://github.com/log2timeline/l2tbinaries/raw/main/win64/a.whl"],
            ),
            (json.dumps([{"download_url": "a"}, {}]), True, ["a"]),
        ):
            download_helper = _TestRepoDownloadHelper(page_content=page_content)
            with test_lib.ReplaceAttribute(update, "sys", _TestSys()):
                urls = download_helper.GetPackageDownloadURLs(
                    use_api=use_api, **arguments
                )

            self.assertEqual(urls, expected_urls)

    def testGetPackageDownloadURLsWithoutSubDirectory(self):
        """Tests GetPackageDownloadURLs if the sub directory becomes unknown."""

        class TestDownloadHelper(_TestRepoDownloadHelper):
            """Download helper that determines the sub directory once."""

            sub_directories = ["win64", None]

            def _GetMachineTypeSubDirectory(
                self, **unused_kwargs
            ):  # pylint: disable=arguments-differ
                """Determines the sub directory.

                Returns:
                  str: name of the sub directory or None if not available.
                """
                return self.sub_directories.pop(0)

        download_helper = TestDownloadHelper(
            page_content=_CreateEmbeddedDataPage(["win64/a.whl"])
        )
        self.assertIsNone(download_helper.GetPackageDownloadURLs())


class DependencyUpdaterOfflineTest(test_lib.BaseTestCase):
    """Tests for the dependency updater class without the network."""

    # pylint: disable=protected-access

    def _CreatePackage(self, name, version="1.0"):
        """Creates a package download.

        Args:
          name (str): name of the package.
          version (Optional[str]): version of the package.

        Returns:
          PackageDownload: package download.
        """
        filename = f"{name:s}-{version:s}-py3-none-any.whl"
        return update.PackageDownload(
            name, version.split("."), filename, f"https://example.com/{filename:s}"
        )

    def _CreateProjectDefinitions(self, names):
        """Creates project definitions.

        Args:
          names (list[str]): names of the projects.

        Returns:
          dict[str, ProjectDefinition]: project definitions.
        """
        return {name: projects.ProjectDefinition(name) for name in names}

    def testInitialize(self):
        """Tests the __init__ function."""
        dependency_updater = update.DependencyUpdater(
            preferred_machine_type="AMD64", preferred_operating_system="Windows"
        )
        self.assertEqual(dependency_updater.operating_system, "Windows")
        self.assertEqual(dependency_updater._preferred_machine_type, "amd64")

        dependency_updater = update.DependencyUpdater()
        self.assertIsNotNone(dependency_updater.operating_system)
        self.assertIsNone(dependency_updater._preferred_machine_type)

    def testGetAvailableWheelPackagesFromURLs(self):
        """Tests the _GetAvailableWheelPackages function with fixed URLs."""
        filenames = [
            "A-2.0-py3-none-any.whl",
            "a-1.0-py3-none-any.whl",
            "a-3.0-py2.py3-none-any.whl",
            "b-1.0-cp312-cp312-win_amd64.whl",
            "c-1.0-cp310-abi3-win_amd64.whl",
            "d-1.0-cp310-cp310-win_amd64.whl",
            "SHA256SUMS",
        ]
        dependency_updater = update.DependencyUpdater()
        dependency_updater._download_helper = _TestRepoDownloadHelper(
            package_urls=[f"https://example.com/{name:s}" for name in filenames]
        )

        with test_lib.ReplaceAttribute(update, "sys", _TestSys()):
            packages = dependency_updater._GetAvailableWheelPackages()

        self.assertEqual(
            [(package.name, package.version) for package in packages],
            [("a", ["3", "0"]), ("b", ["1", "0"]), ("c", ["1", "0"])],
        )

        dependency_updater._download_helper = _TestRepoDownloadHelper(package_urls=[])
        with self.assertLogs(level=logging.ERROR):
            self.assertEqual(dependency_updater._GetAvailableWheelPackages(), [])

    def testGetWheelPackageFilenamesAndVersions(self):
        """Tests the _GetWheelPackageFilenamesAndVersions function."""
        download_helper = _TestRepoDownloadHelper()
        dependency_updater = update.DependencyUpdater()
        dependency_updater._download_helper = download_helper

        project_definitions = self._CreateProjectDefinitions(
            ["a", "bencode", "present"]
        )
        available_packages = [
            self._CreatePackage("a"),
            self._CreatePackage("bencode_py"),
            self._CreatePackage("present"),
            self._CreatePackage("unknown"),
        ]

        with test_lib.TempWorkingDirectory() as temp_directory:
            present_filename = available_packages[2].filename
            test_lib.CreateTestFile(os.path.join("build", present_filename))

            with self.assertLogs(level=logging.ERROR):
                filenames, package_versions = (
                    dependency_updater._GetWheelPackageFilenamesAndVersions(
                        project_definitions, available_packages, []
                    )
                )

            self.assertEqual(os.getcwd(), temp_directory)

        self.assertEqual(sorted(filenames), ["a", "bencode_py", "present"])
        self.assertEqual(package_versions["a"], ["1", "0"])
        # Existing packages are not downloaded again.
        build_directory = os.path.join(temp_directory, "build")
        self.assertEqual(
            download_helper.downloads,
            [
                (available_packages[0].url, build_directory),
                (available_packages[1].url, build_directory),
            ],
        )

    def testGetWheelPackageFilenamesAndVersionsSelection(self):
        """Tests the selection of _GetWheelPackageFilenamesAndVersions."""
        project_definitions = self._CreateProjectDefinitions(["a", "b", "bencode"])
        available_packages = [
            self._CreatePackage("a"),
            self._CreatePackage("b"),
            self._CreatePackage("bencode.py"),
        ]

        for exclude_packages, names, expected_names in (
            (False, ["a"], ["a"]),
            (True, ["a"], ["b", "bencode.py"]),
            (False, ["bencode_py"], ["bencode.py"]),
        ):
            dependency_updater = update.DependencyUpdater(
                exclude_packages=exclude_packages
            )
            dependency_updater._download_helper = _TestRepoDownloadHelper()

            with test_lib.TempWorkingDirectory():
                os.mkdir("build")
                filenames, _ = dependency_updater._GetWheelPackageFilenamesAndVersions(
                    project_definitions, available_packages, names
                )

            self.assertEqual(sorted(filenames), expected_names)

    def testGetUserDefinedWheelPackageNames(self):
        """Tests the _GetUserDefinedWheelPackageNames function."""
        dependency_updater = update.DependencyUpdater()
        project_definitions = self._CreateProjectDefinitions(["a", "python-lz4"])
        project_definitions["a"].wheel_name = "A_Wheel"

        with self.assertLogs(level=logging.ERROR):
            package_names = dependency_updater._GetUserDefinedWheelPackageNames(
                project_definitions, ["a", "lz4", "bogus"]
            )

        self.assertEqual(package_names, ["a_wheel", "lz4"])

    def testInstallWheelPackagesWindows(self):
        """Tests the _InstallWheelPackagesWindows function."""
        dependency_updater = update.DependencyUpdater(download_directory="build")
        path = os.path.join("build", "a.whl")

        for exit_code in (0, 1):
            test_subprocess = build_test_lib.TestSubprocess(
                exit_codes={"pip": exit_code}
            )
            with test_lib.ReplaceAttribute(update, "subprocess", test_subprocess):
                with self.assertLogs(level=logging.INFO):
                    result = dependency_updater._InstallWheelPackagesWindows(
                        {"a": "a.whl"}, {"a": ["1"]}
                    )

            self.assertEqual(result, exit_code == 0)
            self.assertEqual(
                test_subprocess.commands,
                [f"{sys.executable:s} -m pip install {path:s}"],
            )

        test_subprocess = build_test_lib.TestSubprocess()
        with test_lib.ReplaceAttribute(update, "subprocess", test_subprocess):
            self.assertTrue(dependency_updater._InstallWheelPackagesWindows({}, {}))

        self.assertEqual(test_subprocess.commands, [])

    def testExpandPresets(self):
        """Tests the ExpandPresets function."""
        dependency_updater = update.DependencyUpdater()
        first = update.presets.PresetDefinition("first")
        first.preset_names = []
        first.project_names = ["a"]
        second = update.presets.PresetDefinition("second")
        second.preset_names = ["first", "bogus"]
        second.project_names = ["b"]

        project_names = dependency_updater.ExpandPresets(
            {"first": first, "second": second}, ["second"]
        )
        self.assertEqual(project_names, {"a", "b"})

    def testUpdatePackagesWithFixedURLs(self):
        """Tests the UpdatePackages function with fixed URLs."""
        for download_only, exit_code, expected_result in (
            (True, 1, True),
            (False, 0, True),
            (False, 1, False),
        ):
            dependency_updater = update.DependencyUpdater(download_only=download_only)
            dependency_updater._download_helper = _TestRepoDownloadHelper(
                package_urls=["https://example.com/a-1.0-py3-none-any.whl"]
            )
            test_subprocess = build_test_lib.TestSubprocess(
                exit_codes={"pip": exit_code}
            )

            with test_lib.TempWorkingDirectory():
                test_lib.CreateTestFile("projects.ini", "[a]\ndownload_url: url\n")
                with test_lib.ReplaceAttribute(update, "subprocess", test_subprocess):
                    with self.assertLogs(level=logging.INFO):
                        result = dependency_updater.UpdatePackages("projects.ini", [])

                self.assertTrue(os.path.isdir("build"))

            self.assertEqual(result, expected_result)
            self.assertEqual(len(test_subprocess.commands), 0 if download_only else 1)

        dependency_updater._download_helper = _TestRepoDownloadHelper(package_urls=[])
        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("projects.ini", "")
            with self.assertLogs(level=logging.ERROR):
                self.assertFalse(dependency_updater.UpdatePackages("projects.ini", []))


class UpdateScriptTest(test_lib.BaseTestCase):
    """Tests for the Main function."""

    def _Run(self, arguments, result=True, configuration_files=("presets", "projects")):
        """Runs the script with a stand-in dependency updater.

        Args:
          arguments (list[str]): command line arguments.
          result (Optional[bool]): result of UpdatePackages.
          configuration_files (Optional[list[str]]): configuration files.

        Returns:
          tuple[int, str, list]: exit code, output and project names per update.
        """
        updates = []

        class TestDependencyUpdater(update.DependencyUpdater):
            """Dependency updater that does not update."""

            def UpdatePackages(self, projects_file, user_defined_project_names):
                """Records an update.

                Args:
                  projects_file (str): path of the projects file.
                  user_defined_project_names (list[str]): names of the projects to
                      update.

                Returns:
                  bool: True if successful.
                """
                updates.append(sorted(user_defined_project_names))
                return result

        with test_lib.TempWorkingDirectory():
            if "presets" in configuration_files:
                test_lib.CreateTestFile("presets.ini", "[p]\nprojects: a,b\n")
            if "projects" in configuration_files:
                test_lib.CreateTestFile("projects.ini", "")

            with test_lib.ReplaceAttribute(
                update, "DependencyUpdater", TestDependencyUpdater
            ):
                exit_code, output = test_lib.RunMain(update, ["-c", ".", *arguments])

        return exit_code, output, updates

    def testMain(self):
        """Tests the Main function."""
        for arguments, expected_names in (
            ([], []),
            (["b", "a"], ["a", "b"]),
            (["--preset", "p"], ["a", "b"]),
        ):
            exit_code, _, updates = self._Run(arguments)

            self.assertEqual(exit_code, 0)
            self.assertEqual(updates, [expected_names])

        exit_code, _, _ = self._Run([], result=False)
        self.assertEqual(exit_code, 1)

    def testMainFailures(self):
        """Tests the Main function with unsupported input."""
        for arguments, configuration_files, expected_message in (
            (["--preset", "q"], ["presets", "projects"], "Undefined preset: q"),
            (["--preset", "p"], ["projects"], "presets.ini"),
            ([], [], "projects.ini"),
        ):
            exit_code, output, updates = self._Run(
                arguments, configuration_files=configuration_files
            )

            self.assertEqual(exit_code, 1)
            self.assertIn(expected_message, output)
            self.assertEqual(updates, [])

    def testMainDefaultConfiguration(self):
        """Tests the Main function with the default configuration path."""
        updates = []

        class TestDependencyUpdater(update.DependencyUpdater):
            """Dependency updater that does not update."""

            def UpdatePackages(self, projects_file, user_defined_project_names):
                """Records an update.

                Args:
                  projects_file (str): path of the projects file.
                  user_defined_project_names (list[str]): names of the projects to
                      update.

                Returns:
                  bool: True if successful.
                """
                updates.append(projects_file)
                return True

        with test_lib.ReplaceAttribute(
            update, "DependencyUpdater", TestDependencyUpdater
        ):
            exit_code, _ = test_lib.RunMain(update, [])

        self.assertEqual(exit_code, 0)
        self.assertTrue(updates[0].endswith(os.path.join("data", "projects.ini")))

    def testRunScript(self):
        """Tests running the script as a program."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            exit_code, output = test_lib.RunScript("update.py", ["-c", temp_directory])

        self.assertEqual(exit_code, 1)
        self.assertIn("No such config file: ", output)


if __name__ == "__main__":
    unittest.main()
