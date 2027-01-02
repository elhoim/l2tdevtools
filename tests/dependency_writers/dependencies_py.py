#!/usr/bin/env python3
"""Tests for the dependencies.py writer."""

import unittest

from l2tdevtools import dependencies
from l2tdevtools.dependency_writers import dependencies_py
from l2tdevtools.helpers import project
from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class DependenciesPyWriterTest(test_lib.BaseTestCase):
    """Tests the dependencies.py writer."""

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

        writer = dependencies_py.DependenciesPyWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class DependenciesPyWriterWriteTest(test_lib.BaseTestCase):
    """Tests the Write function of the dependencies.py writer."""

    def testWrite(self):
        """Tests the Write function."""
        dependencies_data = "\n".join(
            [
                "[B]",
                "minimum_version: 1.0",
                "maximum_version: 2.0",
                "version_property: __version__",
                "[a]",
                "is_optional: true",
                "[skipped]",
                "skip_check: true",
            ]
        )
        file_content = writers_test_lib.WriteFile(
            dependencies_py.DependenciesPyWriter,
            writers_test_lib.CreateProjectDefinition("plaso"),
            dependencies_data=dependencies_data,
        )
        self.assertIn(
            '    "a": ("", "", None, False),\n'
            '    "B": ("__version__", "1.0", \'2.0\', True),\n',
            file_content,
        )
        self.assertNotIn("skipped", file_content)

        file_content = writers_test_lib.WriteFile(
            dependencies_py.DependenciesPyWriter,
            writers_test_lib.CreateProjectDefinition("plaso"),
        )
        self.assertNotIn('", None, ', file_content)
        self.assertNotIn("\n,\n", file_content)


if __name__ == "__main__":
    unittest.main()
