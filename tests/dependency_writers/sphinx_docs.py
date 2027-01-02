#!/usr/bin/env python3
"""Tests for the Sphinx build configuration and documentation file writer."""

import unittest

from l2tdevtools import dependencies
from l2tdevtools.dependency_writers import sphinx_docs
from l2tdevtools.helpers import project

from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class ReadthedocsConfigurationWriterTest(test_lib.BaseTestCase):
    """Tests the Readthedocs configuration file writer."""

    def testInitialize(self):
        """Tests that the writer can be initialized."""
        l2tdevtools_path = "/fake/l2tdevtools/"
        project_definition = project.ProjectHelper(l2tdevtools_path)
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        writer = sphinx_docs.ReadthedocsConfigurationWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class SphinxBuildConfigurationWriterTest(test_lib.BaseTestCase):
    """Tests the Sphinx build configuration file writer."""

    def testInitialize(self):
        """Tests that the writer can be initialized."""
        l2tdevtools_path = "/fake/l2tdevtools/"
        project_definition = project.ProjectHelper(l2tdevtools_path)
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        writer = sphinx_docs.SphinxBuildConfigurationWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class SphinxBuildRequirementsWriterTest(test_lib.BaseTestCase):
    """Tests the Sphinx build requirements file writer."""

    def testInitialize(self):
        """Tests that the writer can be initialized."""
        l2tdevtools_path = "/fake/l2tdevtools/"
        project_definition = project.ProjectHelper(l2tdevtools_path)
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        writer = sphinx_docs.SphinxBuildRequirementsWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class SphinxDocsWritersWriteTest(test_lib.BaseTestCase):
    """Tests the Write functions of the Sphinx documentation writers."""

    def testWriteConfiguration(self):
        """Tests the Write function of the docs/conf.py writer."""
        for project_name, module_name, basename in (
            ("dfvfs-snippets", "dfvfs-snippets", "dfvfssnippets"),
            ("winreg-kb", "winregrc", "winregkb"),
        ):
            file_content = writers_test_lib.WriteFile(
                sphinx_docs.SphinxBuildConfigurationWriter,
                writers_test_lib.CreateProjectDefinition(project_name),
            )
            self.assertIn(f"\nimport {module_name:s}  #", file_content)
            self.assertIn(f'htmlhelp_basename = "{basename:s}doc"\n', file_content)
            self.assertIn('\nproject = "Test"\n', file_content)

    def testWriteStaticFiles(self):
        """Tests the Write function of writers of files without variables."""
        for writer_class, expected_text in (
            (sphinx_docs.ReadthedocsConfigurationWriter, "# Read the Docs"),
            (sphinx_docs.SphinxBuildRequirementsWriter, "certifi >= "),
        ):
            file_content = writers_test_lib.WriteFile(
                writer_class, writers_test_lib.CreateProjectDefinition("test")
            )
            self.assertTrue(file_content.startswith(expected_text))


if __name__ == "__main__":
    unittest.main()
