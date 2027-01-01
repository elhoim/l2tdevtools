#!/usr/bin/env python3
"""Tests for the GIFT PPA script writer."""

import os
import unittest

from l2tdevtools import dependencies
from l2tdevtools import projects
from l2tdevtools.dependency_writers import linux_scripts

from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class UbuntuInstallationScriptWriterTest(test_lib.BaseTestCase):
    """Tests the hared functionality for GIFT PPA installation script writer."""

    # pylint: disable=protected-access

    def _CreateTestWriter(self):
        """Creates a dependency file writer for testing.

        Returns:
          UbuntuInstallationScriptWriter: dependency file writer for testing.
        """
        project_definition = projects.ProjectDefinition("test")
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        return linux_scripts.UbuntuInstallationScriptWriter(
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


class UbuntuInstallationScriptWriterWriteTest(test_lib.BaseTestCase):
    """Tests the Write function of the installation script writer."""

    # pylint: disable=protected-access

    def testWrite(self):
        """Tests the Write function."""
        dependencies_data = (
            "[libbde]\ndpkg_name: libbde-python3\n[a]\ndpkg_name: python3-a\n"
        )

        for project_name, development_dependencies in (
            ("dfvfs", 'DEVELOPMENT_DEPENDENCIES="pylint";'),
            (
                "plaso",
                'DEVELOPMENT_DEPENDENCIES="pylint\n'
                '                          python-sphinx";',
            ),
        ):
            file_content = writers_test_lib.WriteFile(
                linux_scripts.UbuntuInstallationScriptWriter,
                writers_test_lib.CreateProjectDefinition(project_name),
                dependencies_data=dependencies_data,
                output_path=os.path.join(
                    "config", "linux", f"ubuntu_install_{project_name:s}.sh"
                ),
            )
            self.assertIn(development_dependencies, file_content)
            self.assertIn(
                'PYTHON_DEPENDENCIES="libbde-python3\n'
                '                     python3-a";',
                file_content,
            )
            self.assertIn(
                'DEBUG_DEPENDENCIES="libbde-dbg\n'
                '                    libbde-python3-dbg";',
                file_content,
            )
            self.assertIn('TEST_DEPENDENCIES="python3-setuptools";', file_content)

    def testGetDPKGDebugDependenciesOtherPackages(self):
        """Tests _GetDPKGDebugDependencies with packages without debug packages."""
        writer = linux_scripts.UbuntuInstallationScriptWriter("", None, None)

        debug_dependencies = writer._GetDPKGDebugDependencies(["liba", "b-python3"])
        self.assertEqual(debug_dependencies, [])

    def testFormatEmptyDependencies(self):
        """Tests the format functions without dependencies."""
        writer = linux_scripts.UbuntuInstallationScriptWriter("", None, None)

        for method in (
            writer._FormatDPKGDebugDependencies,
            writer._FormatDPKGDevelopmentDependencies,
            writer._FormatDPKGPythonDependencies,
            writer._FormatDPKGTestDependencies,
        ):
            self.assertEqual(method([]), "")


if __name__ == "__main__":
    unittest.main()
