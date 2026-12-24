#!/usr/bin/env python3
"""Tests for the RPM spec file generator."""

import os
import unittest

from l2tdevtools import projects
from l2tdevtools import spec_file

from tests import test_lib


class RPMSpecFileGeneratorTest(test_lib.BaseTestCase):
    """Tests for the RPM spec file generator."""

    # pylint: disable=protected-access

    def _CreateSourceDirectory(self, path, files):
        """Creates a source directory.

        Args:
          path (str): path of the source directory.
          files (dict[str, str]): contents per path relative to the source directory.
        """
        for relative_path, contents in files.items():
            file_path = os.path.join(path, *relative_path.split("/"))
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as file_object:
                file_object.write(contents)

    def _GenerateSpecFile(self, project_definition, files):
        """Generates a RPM spec file.

        Args:
          project_definition (ProjectDefinition): project definition.
          files (dict[str, str]): contents per path relative to the source directory.

        Returns:
          list[str]: lines of the RPM spec file.
        """
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        with test_lib.TempDirectory() as temp_directory:
            source_directory = os.path.join(temp_directory, "source")
            self._CreateSourceDirectory(source_directory, files)

            output_file = os.path.join(temp_directory, "test.spec")
            result = spec_file_generator.Generate(
                project_definition,
                source_directory,
                "test-2026.2.25.tar.gz",
                "test",
                "2026.2.25",
                output_file,
            )
            self.assertTrue(result)

            with open(output_file, "r", encoding="utf-8") as file_object:
                return file_object.read().split("\n")

    def _GetProjectDefinition(self):
        """Retrieves a project definition.

        Returns:
          ProjectDefinition: project definition.
        """
        project_definition = projects.ProjectDefinition("test")
        project_definition.description_long = "Test project"
        project_definition.description_short = "Test"
        project_definition.homepage_url = "https://example.com"
        project_definition.license = "Apache-2.0"
        project_definition.maintainer = "Test <test@example.com>"
        project_definition.rpm_dependencies = []
        return project_definition

    def testGetBuildDefinition(self):
        """Tests the _GetBuildDefinition function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        _ = spec_file_generator
        # TODO: implement tests.

    # TODO: test _GetDocumentationFilesDefinition function.
    # TODO: test _GetInstallDefinition function.
    # TODO: test _GetLicenseFileDefinition function.
    # TODO: test _WriteChangeLog function.
    # TODO: test _WritePython2PackageDefinition function.
    # TODO: test _WritePython2PackageFiles function.
    # TODO: test _WritePython3PackageDefinition function.
    # TODO: test _WritePython3PackageFiles function.
    # TODO: test GenerateWithSetupPy function.
    # TODO: test _RewriteSetupPyGeneratedFile function.

    def testSplitRequires(self):
        """Tests the _SplitRequires function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        requires_list = spec_file_generator._SplitRequires(
            "Requires: libbde, liblnk >= 20190520"
        )

        self.assertEqual(requires_list, ["libbde", "liblnk >= 20190520"])

        requires_list = spec_file_generator._SplitRequires(
            "Requires: libbde liblnk >= 20190520"
        )

        self.assertEqual(requires_list, ["libbde", "liblnk >= 20190520"])

        requires_list = spec_file_generator._SplitRequires(
            "Requires: liblnk >= 20190520 libbde"
        )

        self.assertEqual(requires_list, ["libbde", "liblnk >= 20190520"])

        requires_list = spec_file_generator._SplitRequires(None)
        self.assertEqual(requires_list, [])

        with self.assertRaises(ValueError):
            spec_file_generator._SplitRequires("Bogus")

    def testGenerateTools(self):
        """Tests the tools package written by the Generate function."""
        project_definition = self._GetProjectDefinition()

        files = {"PKG-INFO": "Name: test\nVersion: 2026.2.25\n"}
        lines = self._GenerateSpecFile(project_definition, files)
        self.assertNotIn("%package -n %{name}-tools", lines)
        self.assertNotIn("%{_bindir}/*", lines)
        self.assertNotIn("%exclude %{_bindir}/*", lines)

        # Test with entry points that do not define console scripts.
        files["test.egg-info/entry_points.txt"] = "[test.plugins]\ntest = test:Test\n"
        lines = self._GenerateSpecFile(project_definition, files)
        self.assertNotIn("%package -n %{name}-tools", lines)

        # Test with entry points that define console scripts.
        files["test.egg-info/entry_points.txt"] = (
            "[console_scripts]\ntest = test:Main\n"
        )
        lines = self._GenerateSpecFile(project_definition, files)
        self.assertIn("%package -n %{name}-tools", lines)
        self.assertIn("%{_bindir}/*", lines)
        self.assertNotIn("%exclude %{_bindir}/*", lines)

        # Test with console scripts and the option to skip packaging tools.
        project_definition.rpm_skip_tools = True
        lines = self._GenerateSpecFile(project_definition, files)
        self.assertNotIn("%package -n %{name}-tools", lines)
        self.assertNotIn("%{_bindir}/*", lines)
        self.assertIn("%exclude %{_bindir}/*", lines)

    def testHasConsoleScripts(self):
        """Tests the _HasConsoleScripts function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        for relative_path in (
            "test.egg-info/entry_points.txt",
            "src/test.egg-info/entry_points.txt",
        ):
            with test_lib.TempDirectory() as temp_directory:
                self.assertFalse(spec_file_generator._HasConsoleScripts(temp_directory))

                files = {relative_path: "[console_scripts]\ntest = test:Main\n"}
                self._CreateSourceDirectory(temp_directory, files)
                self.assertTrue(spec_file_generator._HasConsoleScripts(temp_directory))

    # TODO: test RewriteSetupPyGeneratedFile function.


if __name__ == "__main__":
    unittest.main()
