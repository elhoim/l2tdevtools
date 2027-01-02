#!/usr/bin/env python3
"""Tests for the GIFT PPA script writer."""

import unittest

from l2tdevtools import dependencies
from l2tdevtools import projects
from l2tdevtools.dependency_writers import gift_ppa

from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class GIFTPPAInstallScriptWriterTest(test_lib.BaseTestCase):
    """Tests the hared functionality for GIFT PPA installation script writer."""

    # pylint: disable=protected-access

    def _CreateTestWriter(self):
        """Creates a dependency file writer for testing.

        Returns:
          GIFTPPAInstallScriptWriter: dependency file writer for testing.
        """
        project_definition = projects.ProjectDefinition("test")
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        return gift_ppa.GIFTPPAInstallScriptWriter(
            "/fake/l2tdevtools/", project_definition, dependency_helper
        )

    def testFormatDPKGDebugDependencies(self):
        """Tests the _FormatDPKGDebugDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_debug_dependencies = ""

        python_dependencies = test_writer._GetDPKGPythonDependencies()
        debug_dependencies = test_writer._GetDPKGDebugDependencies(python_dependencies)
        formatted_debug_dependencies = test_writer._FormatDPKGDebugDependencies(
            debug_dependencies
        )
        self.assertEqual(
            formatted_debug_dependencies, expected_formatted_debug_dependencies
        )

    def testFormatDPKGDevelopmentDependencies(self):
        """Tests the _FormatDPKGDevelopmentDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_development_dependencies = (
            'DEVELOPMENT_DEPENDENCIES="pylint";'
        )

        development_dependencies = ["pylint"]
        formatted_development_dependencies = (
            test_writer._FormatDPKGDevelopmentDependencies(development_dependencies)
        )
        self.assertEqual(
            formatted_development_dependencies,
            expected_formatted_development_dependencies,
        )

    def testFormatDPKGPythonDependencies(self):
        """Tests the _FormatDPKGPythonDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_python_dependencies = 'PYTHON_DEPENDENCIES="python3-yaml";'

        python_dependencies = test_writer._GetDPKGPythonDependencies()
        formatted_python_dependencies = test_writer._FormatDPKGPythonDependencies(
            python_dependencies
        )
        self.assertEqual(
            formatted_python_dependencies, expected_formatted_python_dependencies
        )

    def testFormatDPKGTestDependencies(self):
        """Tests the _FormatDPKGTestDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_test_dependencies = "".join(
            [
                'TEST_DEPENDENCIES="python3-pbr\n',
                '                   python3-setuptools";',
            ]
        )

        python_dependencies = test_writer._GetDPKGPythonDependencies()
        test_dependencies = test_writer._GetDPKGTestDependencies(python_dependencies)
        test_dependencies.extend(["python3-setuptools"])

        formatted_test_dependencies = test_writer._FormatDPKGTestDependencies(
            test_dependencies
        )
        self.assertEqual(
            formatted_test_dependencies, expected_formatted_test_dependencies
        )

    def testGetDPKGDebugDependencies(self):
        """Tests the _GetDPKGDebugDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_debug_dependencies = []

        python_dependencies = test_writer._GetDPKGPythonDependencies()
        debug_dependencies = test_writer._GetDPKGDebugDependencies(python_dependencies)
        self.assertEqual(debug_dependencies, expected_debug_dependencies)


class GIFTPPAInstallScriptWriterWriteTest(test_lib.BaseTestCase):
    """Tests the Write function of the installation script writer."""

    # pylint: disable=protected-access

    def testWrite(self):
        """Tests the Write function."""
        file_content = writers_test_lib.WriteFile(
            gift_ppa.GIFTPPAInstallScriptWriter,
            writers_test_lib.CreateProjectDefinition("plaso"),
            dependencies_data="[libbde]\ndpkg_name: libbde-python3\n",
        )
        self.assertTrue(
            file_content.endswith("./config/linux/ubuntu_install_plaso.sh $1\n")
        )

    def testFormatDependencies(self):
        """Tests the format functions with multiple dependencies."""
        writer = gift_ppa.GIFTPPAInstallScriptWriter("", None, None)

        debug_dependencies = writer._GetDPKGDebugDependencies(
            ["liba", "b-python3", "libbde-python3", "python3-a"]
        )
        self.assertEqual(debug_dependencies, ["libbde-dbg", "libbde-python3-dbg"])

        for method, variable_name, indentation in (
            (writer._FormatDPKGDebugDependencies, "DEBUG_DEPENDENCIES", 20),
            (writer._FormatDPKGDevelopmentDependencies, "DEVELOPMENT_DEPENDENCIES", 26),
            (writer._FormatDPKGPythonDependencies, "PYTHON_DEPENDENCIES", 21),
            (writer._FormatDPKGTestDependencies, "TEST_DEPENDENCIES", 19),
        ):
            padding = " " * indentation
            self.assertEqual(
                method(["b", "c", "a"]),
                f'{variable_name:s}="a\n{padding:s}b\n{padding:s}c";',
            )

    def testFormatEmptyDependencies(self):
        """Tests the format functions without dependencies."""
        writer = gift_ppa.GIFTPPAInstallScriptWriter("", None, None)

        for method in (
            writer._FormatDPKGDebugDependencies,
            writer._FormatDPKGDevelopmentDependencies,
            writer._FormatDPKGPythonDependencies,
            writer._FormatDPKGTestDependencies,
        ):
            self.assertEqual(method([]), "")


if __name__ == "__main__":
    unittest.main()
