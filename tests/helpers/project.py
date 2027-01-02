#!/usr/bin/env python3
"""Tests for the project helper."""

import logging
import os
import unittest

from l2tdevtools.helpers import project

from tests import test_lib


class ProjectHelperTest(test_lib.BaseTestCase):
    """Tests the project helper."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests that the helper can be initialized."""
        helper = project.ProjectHelper("/home/plaso/l2tdevtools/review.py")
        self.assertIsNotNone(helper)

    def testInitializeUnsupportedProject(self):
        """Tests the __init__ function with an unsupported project."""
        with self.assertRaises(ValueError):
            project.ProjectHelper(os.path.join("test", "bogus"))

    def testVersionFilePath(self):
        """Tests the version_file_path property."""
        helper = project.ProjectHelper("dfvfs")

        self.assertEqual(helper.project_name, "dfvfs")
        self.assertEqual(helper.version_file_path, os.path.join("dfvfs", "__init__.py"))

    def testReadFileContents(self):
        """Tests the _ReadFileContents function."""
        helper = project.ProjectHelper("dfvfs")

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("file", b"\xc3\xa9t\xc3\xa9")
            self.assertEqual(helper._ReadFileContents("file"), "\u00e9t\u00e9")

            with self.assertLogs(level=logging.ERROR):
                self.assertIsNone(helper._ReadFileContents("bogus"))

            # Reading a directory fails with an OSError.
            os.mkdir("directory")
            with self.assertLogs(level=logging.ERROR):
                self.assertIsNone(helper._ReadFileContents("directory"))

            test_lib.CreateTestFile("file", b"\xff")
            with self.assertLogs(level=logging.ERROR):
                self.assertIsNone(helper._ReadFileContents("file"))

    def testReadDefinitionFile(self):
        """Tests the ReadDefinitionFile function with pyproject.toml."""
        pyproject_toml = "\n".join(
            [
                "[project]",
                'name = "dfvfs"',
                'description = "Short description"',
                'maintainers = [{ name = "Test", email = "test@example.com" }]',
                "[project.urls]",
                'Homepage = "https://github.com/log2timeline/dfvfs"',
                'Repository = "https://github.com/log2timeline/dfvfs"',
                "[tool.l2tdevtools]",
                'name = "dfVFS"',
                'status = "beta"',
                'description = "Long description\\n"',
            ]
        )
        helper = project.ProjectHelper("dfvfs")

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("pyproject.toml", pyproject_toml)

            project_definition = helper.ReadDefinitionFile()

        self.assertEqual(project_definition.name, "dfvfs")
        self.assertEqual(project_definition.name_description, "dfVFS")
        self.assertEqual(project_definition.status, "beta")
        self.assertEqual(project_definition.description_long, "Long description")
        self.assertEqual(project_definition.description_short, "Short description")
        self.assertEqual(project_definition.maintainer, "Test <test@example.com>")
        self.assertEqual(
            project_definition.git_url,
            "https://github.com/log2timeline/dfvfs.git",
        )

        # The definition is read once.
        self.assertIs(helper.ReadDefinitionFile(), project_definition)

    def testReadDefinitionFileWithoutOptionalValues(self):
        """Tests ReadDefinitionFile without maintainers and URLs."""
        helper = project.ProjectHelper("dfvfs")

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile(
                "pyproject.toml", '[tool.l2tdevtools]\ndescription = "Test"\n'
            )
            project_definition = helper.ReadDefinitionFile()

        self.assertIsNone(project_definition.maintainer)
        self.assertIsNone(project_definition.git_url)

    def testReadDefinitionFileWithIniFile(self):
        """Tests ReadDefinitionFile with a deprecated .ini file."""
        helper = project.ProjectHelper("dfvfs")

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("dfvfs.ini", "[project]\nname: dfvfs\n")
            with self.assertLogs(level=logging.WARNING):
                project_definition = helper.ReadDefinitionFile()

        self.assertEqual(project_definition.name, "dfvfs")


if __name__ == "__main__":
    unittest.main()
