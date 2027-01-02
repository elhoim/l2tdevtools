#!/usr/bin/env python3
"""Tests for the helper for managing project source code."""

import io
import logging
import os
import tarfile
import unittest
import zipfile

from l2tdevtools import projects
from l2tdevtools import source_helper

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


def _CreateTarFile(path, names):
    """Creates a .tar.gz file with small files.

    Args:
      path (str): path of the .tar.gz file.
      names (list[str]): names of the files in the .tar.gz file.
    """
    with tarfile.open(path, "w:gz") as tar_file:
        for name in names:
            tar_info = tarfile.TarInfo(name)
            tar_info.size = 4
            tar_file.addfile(tar_info, io.BytesIO(b"data"))


def _CreateZipFile(path, names):
    """Creates a .zip file with small files.

    Args:
      path (str): path of the .zip file.
      names (list[str]): names of the files in the .zip file.
    """
    with zipfile.ZipFile(path, "w") as zip_file:
        for name in names:
            zip_file.writestr(zipfile.ZipInfo(name), b"data")


def _CreateProjectDefinition(git_url=None):
    """Creates a project definition for testing.

    Args:
      git_url (Optional[str]): URL of the git repository.

    Returns:
      ProjectDefinition: project definition.
    """
    project_definition = projects.ProjectDefinition("test")
    project_definition.git_url = git_url
    return project_definition


class _TestDownloadHelper:
    """Download helper for testing.

    Attributes:
      calls (list[tuple]): calls of Download and GetLatestVersion.
    """

    def __init__(self, filename="test-1.0.tar.gz", version="1.0"):
        """Initializes a download helper.

        Args:
          filename (Optional[str]): filename returned by Download.
          version (Optional[str]): version returned by GetLatestVersion.
        """
        super().__init__()
        self._filename = filename
        self._version = version
        self.calls = []

    # pylint: disable=invalid-name

    def Download(self, project_name, project_version):
        """Downloads a project.

        Args:
          project_name (str): name of the project.
          project_version (str): version of the project.

        Returns:
          str: filename.
        """
        self.calls.append(("Download", project_name, project_version, os.getcwd()))
        return self._filename

    def GetLatestVersion(self, project_name, version_definition):
        """Retrieves the latest version.

        Args:
          project_name (str): name of the project.
          version_definition (ProjectVersionDefinition): version definition.

        Returns:
          str: version.
        """
        self.calls.append(("GetLatestVersion", project_name, version_definition))
        return self._version

    def GetProjectIdentifier(self):
        """Retrieves the project identifier.

        Returns:
          str: project identifier.
        """
        return "org.test"


class SourceHelperTest(test_lib.BaseTestCase):
    """Tests the helper to manager project source code."""

    def testInitialize(self):
        """Tests the __init__ function."""
        source_helper_object = source_helper.SourceHelper("test", None)
        self.assertIsNotNone(source_helper_object)

    def testAbstractFunctions(self):
        """Tests the Create and GetProjectIdentifier functions."""
        source_helper_object = source_helper.SourceHelper("test", None)

        self.assertIsNone(source_helper_object.Create())
        self.assertIsNone(source_helper_object.GetProjectIdentifier())


class GitRepositorySourceHelperTest(test_lib.BaseTestCase):
    """Tests for the git repository source helper."""

    def testClean(self):
        """Tests the Clean function."""
        source_helper_object = source_helper.GitRepositorySourceHelper(
            "test", _CreateProjectDefinition()
        )

        with test_lib.TempWorkingDirectory():
            source_helper_object.Clean()
            test_lib.CreateTestFile(os.path.join("test", "file"))
            source_helper_object.Clean()

            self.assertEqual(os.listdir("."), [])

    def testCreate(self):
        """Tests the Create function."""
        project_definition = _CreateProjectDefinition(git_url="url")

        for helper_class, expected_commands in (
            (source_helper.GitRepositorySourceHelper, ["git clone url"]),
            (
                source_helper.LibyalGitRepositorySourceHelper,
                [
                    "git clone url",
                    "(cd test && ./synclibs.sh)",
                    "(cd test && ./autogen.sh)",
                    "(cd test && ./configure)",
                ],
            ),
        ):
            source_helper_object = helper_class("test", project_definition)

            test_subprocess = build_test_lib.TestSubprocess()
            with test_lib.ReplaceAttribute(
                source_helper, "subprocess", test_subprocess
            ):
                self.assertEqual(source_helper_object.Create(), "test")

            self.assertEqual(test_subprocess.commands, expected_commands)

            # Every command that fails stops the creation.
            for index, command in enumerate(expected_commands):
                failing_command = command.split(" && ")[-1].rstrip(")")
                test_subprocess = build_test_lib.TestSubprocess(
                    exit_codes={failing_command: 1}
                )
                with test_lib.ReplaceAttribute(
                    source_helper, "subprocess", test_subprocess
                ):
                    with self.assertLogs(level=logging.ERROR):
                        self.assertIsNone(source_helper_object.Create())

                self.assertEqual(len(test_subprocess.commands), index + 1)

            for project_name, git_url in (("", "url"), ("test", None)):
                source_helper_object = helper_class(
                    project_name, _CreateProjectDefinition(git_url=git_url)
                )
                self.assertIsNone(source_helper_object.Create())

    def testGetProjectIdentifier(self):
        """Tests the GetProjectIdentifier function."""
        source_helper_object = source_helper.GitRepositorySourceHelper(
            "test", _CreateProjectDefinition()
        )
        self.assertIsNone(source_helper_object.GetProjectIdentifier())


class SourcePackageHelperTest(test_lib.BaseTestCase):
    """Tests for the source package helper."""

    # pylint: disable=protected-access

    def _CreateHelper(self, download_helper=None, downloads_directory="."):
        """Creates a source package helper for testing.

        Args:
          download_helper (Optional[_TestDownloadHelper]): download helper.
          downloads_directory (Optional[str]): path of the downloads directory.

        Returns:
          SourcePackageHelper: source package helper.
        """
        return source_helper.SourcePackageHelper(
            "test",
            _CreateProjectDefinition(),
            downloads_directory,
            download_helper or _TestDownloadHelper(),
        )

    def testCreateFromArchive(self):
        """Tests the _CreateFromTar and _CreateFromZip functions."""
        for extension, create_archive, method_name in (
            ("tar.gz", _CreateTarFile, "_CreateFromTar"),
            ("zip", _CreateZipFile, "_CreateFromZip"),
        ):
            with test_lib.TempWorkingDirectory():
                source_helper_object = self._CreateHelper()
                method = getattr(source_helper_object, method_name)
                path = f"test.{extension:s}"
                create_archive(path, ["test-1.0/a", "other/b", "test-1.0/c"])

                with self.assertLogs(level=logging.WARNING) as logs:
                    self.assertEqual(method(path), "test-1.0")

                self.assertTrue(
                    any("Skipping: other/b" in line for line in logs.output)
                )
                self.assertEqual(sorted(os.listdir("test-1.0")), ["a", "c"])
                self.assertFalse(os.path.exists("other"))

                # An existing directory is not extracted again.
                os.remove(os.path.join("test-1.0", "a"))
                self.assertEqual(method(path), "test-1.0")
                self.assertEqual(os.listdir("test-1.0"), ["c"])

                create_archive(path, ["/a"])
                with self.assertLogs(level=logging.ERROR):
                    self.assertIsNone(method(path))

    def testCreateFromArchiveWithMissingFilename(self):
        """Tests _CreateFromTar and _CreateFromZip without filenames."""

        class TestArchive:
            """Archive with a member without a filename."""

            def __init__(self, members):
                """Initializes the archive.

                Args:
                  members (list[object]): members of the archive.
                """
                self._members = members

            def __enter__(self):
                """Make this work with the 'with' statement.

                Returns:
                  object: the object itself.
                """
                return self

            def __exit__(self, unused_type, unused_value, unused_traceback):
                """Make this work with the 'with' statement."""

            # pylint: disable=invalid-name

            def getmembers(self):
                """Retrieves the tar members.

                Returns:
                  list[object]: members.
                """
                return self._members

            def infolist(self):
                """Retrieves the zip members.

                Returns:
                  list[object]: members.
                """
                return self._members

        class TestModule:
            """Stand-in for the tarfile and zipfile modules."""

            # pylint: disable=invalid-name

            def open(self, unused_path, unused_mode, **unused_kwargs):
                """Opens a tar file.

                Returns:
                  TestArchive: archive.
                """
                return TestArchive([object()])

            def ZipFile(self, unused_path, unused_mode):
                """Opens a zip file.

                Returns:
                  TestArchive: archive.
                """
                return TestArchive([object()])

        source_helper_object = self._CreateHelper()

        for module_name, method_name in (
            ("tarfile", "_CreateFromTar"),
            ("zipfile", "_CreateFromZip"),
        ):
            with test_lib.ReplaceAttribute(source_helper, module_name, TestModule()):
                with self.assertLogs(level=logging.WARNING) as logs:
                    result = getattr(source_helper_object, method_name)("test")

            self.assertEqual(result, "")
            self.assertIn("Missing filename", logs.output[0])

    def testClean(self):
        """Tests the Clean and _CleanDownloads functions."""
        kept_files = [
            "test-2.0.tar.gz",
            "test-2.0.tgz",
            "test-2.0.zip",
        ]
        old_files = ["test-1.0.tar.gz", "test-1.0.tgz", "test-1.0.zip"]

        with test_lib.TempWorkingDirectory() as temp_directory:
            os.mkdir("downloads")
            for filename in kept_files + old_files:
                test_lib.CreateTestFile(os.path.join("downloads", filename))

            os.mkdir("test-1.0")
            os.mkdir("test-2.0")

            source_helper_object = self._CreateHelper(
                download_helper=_TestDownloadHelper(version="2.0"),
                downloads_directory="downloads",
            )
            source_helper_object.Clean()

            self.assertEqual(sorted(os.listdir("downloads")), kept_files)
            self.assertEqual(sorted(os.listdir(".")), ["downloads", "test-2.0"])
            self.assertEqual(os.getcwd(), temp_directory)

            # Without a version nothing is removed.
            os.mkdir("test-1.0")
            source_helper_object = self._CreateHelper(
                download_helper=_TestDownloadHelper(version=None),
                downloads_directory="downloads",
            )
            source_helper_object.Clean()

            self.assertTrue(os.path.isdir("test-1.0"))

    def testCreate(self):
        """Tests the Create function."""
        for filename, create_archive in (
            ("test.tar.gz", _CreateTarFile),
            ("test.tgz", _CreateTarFile),
            ("test.tar.bz2", _CreateTarFile),
            ("test.zip", _CreateZipFile),
        ):
            with test_lib.TempWorkingDirectory():
                # The tar format is detected from the data, not the filename.
                create_archive(filename, ["test-1.0/a"])
                source_helper_object = self._CreateHelper(
                    download_helper=_TestDownloadHelper(filename=filename)
                )
                source_helper_object.Download()

                self.assertTrue(source_helper_object.Create())
                self.assertEqual(
                    source_helper_object.GetSourceDirectoryPath(), "test-1.0"
                )
                self.assertTrue(os.path.isfile(os.path.join("test-1.0", "a")))

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("test.rar")
            source_helper_object = self._CreateHelper(
                download_helper=_TestDownloadHelper(filename="test.rar")
            )
            # Without a download there is no source package.
            self.assertFalse(source_helper_object.Create())

            source_helper_object.Download()
            self.assertFalse(source_helper_object.Create())
            self.assertIsNone(source_helper_object.GetSourceDirectoryPath())

    def testDownload(self):
        """Tests the Download and GetSourcePackage functions."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            os.mkdir("downloads")
            downloads_directory = os.path.join(temp_directory, "downloads")
            expected_path = os.path.join(downloads_directory, "test-1.0.tar.gz")
            download_helper = _TestDownloadHelper()
            source_helper_object = self._CreateHelper(
                download_helper=download_helper, downloads_directory="downloads"
            )

            self.assertEqual(source_helper_object.GetSourcePackagePath(), expected_path)
            self.assertEqual(
                source_helper_object.GetSourcePackageFilename(), "test-1.0.tar.gz"
            )
            self.assertEqual(source_helper_object.Download(), expected_path)
            self.assertEqual(os.getcwd(), temp_directory)

        # The version is determined once and the package is downloaded once.
        self.assertEqual(
            download_helper.calls,
            [
                ("GetLatestVersion", "test", None),
                ("Download", "test", "1.0", downloads_directory),
            ],
        )

    def testDownloadFailures(self):
        """Tests the Download function when the download is not possible."""
        for download_helper in (
            _TestDownloadHelper(version=None),
            _TestDownloadHelper(filename=None),
        ):
            source_helper_object = self._CreateHelper(download_helper=download_helper)

            self.assertIsNone(source_helper_object.GetSourcePackageFilename())
            self.assertIsNone(source_helper_object.GetSourcePackagePath())

    def testGetSourcePackageFilename(self):
        """Tests the GetSourcePackageFilename function."""
        source_helper_object = self._CreateHelper()
        self.assertEqual(
            source_helper_object.GetSourcePackageFilename(), "test-1.0.tar.gz"
        )

    def testGetProjectIdentifier(self):
        """Tests the GetProjectIdentifier function."""
        source_helper_object = self._CreateHelper()
        self.assertEqual(source_helper_object.GetProjectIdentifier(), "org.test")

    def testCreateFromTarWithByteStringFilenames(self):
        """Tests _CreateFromTar with filenames that are byte strings."""
        extracted = []

        class TestTarInfo:
            """Member of a tar file."""

            def __init__(self, name):
                """Initializes a member.

                Args:
                  name (bytes): filename of the member.
                """
                self.name = name

        class TestArchive:
            """Tar file with byte string filenames."""

            def __enter__(self):
                """Make this work with the 'with' statement.

                Returns:
                  object: the object itself.
                """
                return self

            def __exit__(self, unused_type, unused_value, unused_traceback):
                """Make this work with the 'with' statement."""

            # pylint: disable=invalid-name

            def extract(self, tar_info):
                """Records an extracted member.

                Args:
                  tar_info (TestTarInfo): member to extract.
                """
                extracted.append(tar_info.name)

            def getmembers(self):
                """Retrieves the members.

                Returns:
                  list[object]: members.
                """
                return [
                    TestTarInfo(b"\xff"),
                    TestTarInfo(b"test-1.0/\xc3\xa9t\xc3\xa9"),
                ]

        class TestTarModule:
            """Stand-in for the tarfile module."""

            # pylint: disable=invalid-name

            def open(self, unused_path, unused_mode, **unused_kwargs):
                """Opens a tar file.

                Returns:
                  TestArchive: archive.
                """
                return TestArchive()

        source_helper_object = self._CreateHelper()

        with test_lib.TempWorkingDirectory():
            with test_lib.ReplaceAttribute(source_helper, "tarfile", TestTarModule()):
                with self.assertLogs(level=logging.WARNING) as logs:
                    result = source_helper_object._CreateFromTar("test.tar")

        self.assertEqual(result, "test-1.0")
        self.assertEqual(extracted, [b"test-1.0/\xc3\xa9t\xc3\xa9"])
        self.assertIn("Unable to decode filename", logs.output[0])


if __name__ == "__main__":
    unittest.main()
