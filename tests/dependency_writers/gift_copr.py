#!/usr/bin/env python3
"""Tests for the GIFT COPR script writer."""

import unittest

from l2tdevtools import dependencies
from l2tdevtools import projects
from l2tdevtools.dependency_writers import gift_copr

from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class GIFTCOPRInstallTest(test_lib.BaseTestCase):
    """Tests the gift_copr_install.py writer."""

    # pylint: disable=protected-access

    def _CreateTestWriter(self):
        """Creates a dependency file writer for testing.

        Returns:
          GIFTCOPRInstallScriptWriter: dependency file writer for testing.
        """
        project_definition = projects.ProjectDefinition("test")

        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        return gift_copr.GIFTCOPRInstallScriptWriter(
            "/fake/l2tdevtools/", project_definition, dependency_helper
        )

    def testFormatRPMDebugDependencies(self):
        """Tests the _FormatRPMDebugDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_debug_dependencies = ""

        python_dependencies = test_writer._GetRPMPythonDependencies()
        debug_dependencies = test_writer._GetRPMDebugDependencies(python_dependencies)
        formatted_debug_dependencies = test_writer._FormatRPMDebugDependencies(
            debug_dependencies
        )
        self.assertEqual(
            formatted_debug_dependencies, expected_formatted_debug_dependencies
        )

    def testFormatRPMDevelopmentDependencies(self):
        """Tests the _FormatRPMDevelopmentDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_development_dependencies = (
            'DEVELOPMENT_DEPENDENCIES="pylint";'
        )

        development_dependencies = ["pylint"]
        formatted_development_dependencies = (
            test_writer._FormatRPMDevelopmentDependencies(development_dependencies)
        )
        self.assertEqual(
            formatted_development_dependencies,
            expected_formatted_development_dependencies,
        )

    def testFormatRPMPythonDependencies(self):
        """Tests the _FormatRPMPythonDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_python_dependencies = (
            'PYTHON3_DEPENDENCIES="python3-pyyaml";'
        )

        python_dependencies = test_writer._GetRPMPythonDependencies()
        formatted_python_dependencies = test_writer._FormatRPMPythonDependencies(
            python_dependencies
        )
        self.assertEqual(
            formatted_python_dependencies, expected_formatted_python_dependencies
        )

    def testFormatRPMTestDependencies(self):
        """Tests the _FormatRPMTestDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_formatted_test_dependencies = "".join(
            [
                'TEST_DEPENDENCIES="python3-pbr\n',
                '                   python3-setuptools";',
            ]
        )

        python_dependencies = test_writer._GetRPMPythonDependencies()
        test_dependencies = test_writer._GetRPMTestDependencies(python_dependencies)
        formatted_test_dependencies = test_writer._FormatRPMTestDependencies(
            test_dependencies
        )
        self.assertEqual(
            formatted_test_dependencies, expected_formatted_test_dependencies
        )

    def testGetRPMDebugDependencies(self):
        """Tests the _GetRPMDebugDependencies function."""
        test_writer = self._CreateTestWriter()

        expected_debug_dependencies = []

        python_dependencies = test_writer._GetRPMPythonDependencies()
        debug_dependencies = test_writer._GetRPMDebugDependencies(python_dependencies)
        self.assertEqual(debug_dependencies, expected_debug_dependencies)


class GIFTCOPRInstallScriptWriteTest(test_lib.BaseTestCase):
    """Tests the Write function of the GIFT COPR installation script writer."""

    # pylint: disable=protected-access

    def testWrite(self):
        """Tests the Write function."""
        dependencies_data = "[libbde]\nrpm_name: libbde-python3\n[a]\n"

        for project_name, development_dependencies in (
            ("dfvfs", 'DEVELOPMENT_DEPENDENCIES="pylint";'),
            (
                "plaso",
                'DEVELOPMENT_DEPENDENCIES="pylint\n'
                '                          python-sphinx";',
            ),
        ):
            file_content = writers_test_lib.WriteFile(
                gift_copr.GIFTCOPRInstallScriptWriter,
                writers_test_lib.CreateProjectDefinition(project_name),
                dependencies_data=dependencies_data,
            )
            self.assertIn(development_dependencies, file_content)
            self.assertIn(
                'PYTHON3_DEPENDENCIES="a\n                      libbde-python3";',
                file_content,
            )
            self.assertIn(
                'DEBUG_DEPENDENCIES="libbde-debuginfo\n'
                '                    libbde-python3-debuginfo";',
                file_content,
            )
            self.assertIn('TEST_DEPENDENCIES="python3-setuptools";', file_content)

    def testGetRPMDebugDependenciesOtherPackages(self):
        """Tests _GetRPMDebugDependencies with packages without debug packages."""
        writer = gift_copr.GIFTCOPRInstallScriptWriter("", None, None)

        debug_dependencies = writer._GetRPMDebugDependencies(["liba", "b-python3"])
        self.assertEqual(debug_dependencies, [])

    def testFormatEmptyDependencies(self):
        """Tests the format functions without dependencies."""
        writer = gift_copr.GIFTCOPRInstallScriptWriter("", None, None)

        for method in (
            writer._FormatRPMDebugDependencies,
            writer._FormatRPMDevelopmentDependencies,
            writer._FormatRPMPythonDependencies,
            writer._FormatRPMTestDependencies,
        ):
            self.assertEqual(method([]), "")


if __name__ == "__main__":
    unittest.main()
