#!/usr/bin/env python3
"""Tests for the pylint.rc writer."""

import unittest

from l2tdevtools import dependencies
from l2tdevtools.dependency_writers import pylint_rc
from l2tdevtools.helpers import project
from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class PylintRc(test_lib.BaseTestCase):
    """Tests the pylint.rc writer."""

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

        writer = pylint_rc.PylintRcWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class PylintRcWriterWriteTest(test_lib.BaseTestCase):
    """Tests the Write function of the .pylintrc writer."""

    def testWrite(self):
        """Tests the Write function."""
        file_content = writers_test_lib.WriteFile(
            pylint_rc.PylintRcWriter,
            writers_test_lib.CreateProjectDefinition("test"),
            dependencies_data="[yara]\n[other]\n[pyewf]\n",
        )
        self.assertIn("\nextension-pkg-allow-list=pyewf,yara\n", file_content)


if __name__ == "__main__":
    unittest.main()
