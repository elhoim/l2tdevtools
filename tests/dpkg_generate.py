#!/usr/bin/env python3
"""Tests for the script to generate dpkg packaging files."""

import importlib
import os
import unittest

from tests import test_lib

dpkg_generate = importlib.import_module("tools.dpkg-generate")


class _TestFilesGenerator:
    """Stand-in for the dpkg build files generator.

    Attributes:
      calls (list[tuple]): arguments of the initialization and GenerateFiles.
    """

    calls = []

    def __init__(self, *args):
        """Initializes a files generator.

        Args:
          args (list[object]): arguments.
        """
        self.calls.append(args)

    def GenerateFiles(self, dpkg_path):  # pylint: disable=invalid-name
        """Generates the files.

        Args:
          dpkg_path (str): path of the dpkg directory.
        """
        self.calls.append((dpkg_path,))


class _TestDPKGFilesModule:
    """Stand-in for the dpkg_files module."""

    DPKGBuildFilesGenerator = _TestFilesGenerator


class DPKGGenerateTest(test_lib.BaseTestCase):
    """Tests for the script to generate dpkg packaging files."""

    _CONFIGURATION = "[test]\ndownload_url: url\n[other]\ndownload_url: url\n"

    def _Run(self, arguments, directories=()):
        """Runs the script in a temporary directory.

        Args:
          arguments (list[str]): command line arguments.
          directories (Optional[list[str]]): directories to create.

        Returns:
          tuple[int, str]: exit code and output.
        """
        _TestFilesGenerator.calls = []

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("projects.ini", self._CONFIGURATION)
            test_lib.CreateTestFile("test-file")
            for directory in directories:
                os.makedirs(directory)

            with test_lib.ReplaceAttribute(
                dpkg_generate, "dpkg_files", _TestDPKGFilesModule
            ):
                return test_lib.RunMain(
                    dpkg_generate, ["-c", "projects.ini", *arguments]
                )

    def testMain(self):
        """Tests the Main function."""
        for arguments, directory in (
            (["test"], "test-1.0"),
            (["--source-directory", "test-1.0", "test"], "test-1.0"),
        ):
            exit_code, output = self._Run(arguments, directories=[directory])

            self.assertEqual(exit_code, 0)
            self.assertIn("Generating dpkg files for: test 1.0 in: ", output)
            self.assertIn("1.0", _TestFilesGenerator.calls[0])
            dpkg_path = _TestFilesGenerator.calls[1][0]
            self.assertTrue(dpkg_path.endswith(os.path.join("test-1.0", "dpkg")))

    def testMainFailures(self):
        """Tests the Main function with unsupported input."""
        for arguments, directories, expected_message in (
            (["bogus"], [], "No such package name: bogus"),
            (["test"], [], "Unable to determine source directory."),
            (["test"], ["test-1", "test-2"], "Unable to determine source directory."),
            (["--source-directory", "bogus", "test"], [], "No such source directory"),
            (
                ["--source-directory", "other-1.0", "test"],
                ["other-1.0"],
                "Unable to determine project version",
            ),
            (["test"], ["test-1.0/dpkg"], "already exists."),
        ):
            exit_code, output = self._Run(arguments, directories=directories)

            self.assertEqual(exit_code, 1)
            self.assertIn(expected_message, output)
            self.assertEqual(_TestFilesGenerator.calls, [])

    def testMainConfigurationFile(self):
        """Tests the Main function with a missing and the default config file."""
        with test_lib.TempWorkingDirectory():
            exit_code, output = test_lib.RunMain(
                dpkg_generate, ["-c", "bogus.ini", "test"]
            )
            self.assertEqual(exit_code, 1)
            self.assertIn("No such config file: bogus.ini", output)

            # The default configuration file does not define this project.
            exit_code, output = test_lib.RunMain(dpkg_generate, ["bogus-project"])
            self.assertEqual(exit_code, 1)
            self.assertIn("No such package name: bogus-project", output)

    def testRunScript(self):
        """Tests running the script as a program."""
        with test_lib.TempWorkingDirectory():
            exit_code, output = test_lib.RunScript(
                "dpkg-generate.py", ["-c", "bogus.ini", "test"]
            )

        self.assertEqual(exit_code, 1)
        self.assertIn("No such config file: bogus.ini", output)


if __name__ == "__main__":
    unittest.main()
