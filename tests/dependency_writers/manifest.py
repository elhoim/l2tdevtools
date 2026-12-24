#!/usr/bin/env python3
"""Tests for the MANIFEST.in and MANIFEST.test_data.in writers."""

import os
import unittest

from l2tdevtools import dependencies
from l2tdevtools import project_config
from l2tdevtools.dependency_writers import manifest
from tests import test_lib


class ManifestWriterTestCase(test_lib.BaseTestCase):
    """The MANIFEST.in and MANIFEST.test_data.in writer test case."""

    _TESTS_RULES = [
        "# The test scripts are not required in a binary distribution package they",
        "# are considered source distribution files and excluded by find_package().",
        "recursive-include tests *.py",
    ]

    def _CreateWriter(self, writer_class, project_name):
        """Creates a writer.

        Args:
          writer_class (type): class of the writer.
          project_name (str): name of the project.

        Returns:
          DependencyFileWriter: writer.
        """
        project_definition = project_config.ProjectDefinition()
        project_definition.name = project_name
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )
        return writer_class(os.getcwd(), project_definition, dependency_helper)

    def _WriteFile(self, writer, paths):
        """Writes a file in a temporary directory.

        Args:
          writer (DependencyFileWriter): writer.
          paths (list[str]): paths of the files in the project.

        Returns:
          list[str]: lines of the file that was written.
        """
        with test_lib.TempDirectory() as temp_directory:
            current_working_directory = os.getcwd()
            try:
                os.chdir(temp_directory)
                for path in paths:
                    directory = os.path.dirname(path)
                    if directory:
                        os.makedirs(directory, exist_ok=True)
                    with open(path, "w", encoding="utf-8") as file_object:
                        file_object.write("")

                writer.Write()

                with open(writer.PATH, "r", encoding="utf-8") as file_object:
                    file_content = file_object.read()
            finally:
                os.chdir(current_working_directory)

        self.assertTrue(file_content.endswith("\n"))
        return file_content.splitlines()


class ManifestTestDataWriterTest(ManifestWriterTestCase):
    """Tests the MANIFEST.test_data.in writer."""

    def testInitialize(self):
        """Tests that the writer can be initialized."""
        writer = self._CreateWriter(manifest.ManifestTestDataWriter, "dfvfs")
        self.assertIsNotNone(writer)

    def testWrite(self):
        """Tests the Write function."""
        writer = self._CreateWriter(manifest.ManifestTestDataWriter, "dfvfs")
        lines = self._WriteFile(
            writer, ["MANIFEST.test_data.in", "README.md", "test_data/file.txt"]
        )
        expected_lines = [
            "include README.md",
            "include dependencies.ini run_tests.py",
            "exclude .gitignore",
            "exclude *.pyc",
            "recursive-exclude dfvfs *.pyc",
            "recursive-include test_data *",
        ]
        self.assertEqual(lines, expected_lines + self._TESTS_RULES)


class ManifestWriterTest(ManifestWriterTestCase):
    """Tests the MANIFEST.in writer."""

    def testInitialize(self):
        """Tests that the writer can be initialized."""
        writer = self._CreateWriter(manifest.ManifestWriter, "dfvfs")
        self.assertIsNotNone(writer)

    def testWrite(self):
        """Tests the Write function."""
        # Test with a project that has a MANIFEST.test_data.in file.
        writer = self._CreateWriter(manifest.ManifestWriter, "winreg-kb")
        lines = self._WriteFile(
            writer,
            [
                "ACKNOWLEDGEMENTS",
                "AUTHORS",
                "LICENSE",
                "MANIFEST.test_data.in",
                "README.md",
                "config/dpkg/control",
                "test_data/file.txt",
                "utils/__init__.py",
                "utils/check_dependencies.py",
                "utils/dependencies.py",
                "winregrc/data/file.yaml",
            ],
        )
        expected_lines = [
            "include ACKNOWLEDGEMENTS AUTHORS LICENSE README.md",
            (
                "include dependencies.ini run_tests.py utils/__init__.py "
                "utils/dependencies.py"
            ),
            "include utils/check_dependencies.py",
            "exclude .gitignore",
            "exclude *.pyc",
            "recursive-include config *",
            "recursive-include winregrc *.yaml",
            "recursive-exclude winregrc *.pyc",
            (
                "# Do not include the test data otherwise the sdist will be too large "
                "for PyPI."
            ),
            "recursive-exclude test_data *",
        ]
        self.assertEqual(lines, expected_lines + self._TESTS_RULES)

        # Test with a project that does not have a MANIFEST.test_data.in file.
        writer = self._CreateWriter(manifest.ManifestWriter, "l2tdevtools")
        lines = self._WriteFile(
            writer,
            ["README.md", "data/file.ini", "test_data/file.txt", "tools/build.py"],
        )
        expected_lines = [
            "include README.md",
            "include dependencies.ini run_tests.py",
            "exclude .gitignore",
            "exclude *.pyc",
            "recursive-include data *",
            "recursive-exclude l2tdevtools *.pyc",
            "recursive-include tools *.py",
            "recursive-exclude tools *.pyc",
            "recursive-include test_data *",
        ]
        self.assertEqual(lines, expected_lines + self._TESTS_RULES)


if __name__ == "__main__":
    unittest.main()
