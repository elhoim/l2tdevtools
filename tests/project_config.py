#!/usr/bin/env python3
"""Tests for the helper for project configuration."""

import io
import unittest

from l2tdevtools import project_config

from tests import test_lib


class ProjectDefinitionTest(test_lib.BaseTestCase):
    """Tests for the project definition."""

    def testGetPythonTroveDevelopmentStatus(self):
        """Tests the GetPythonTroveDevelopmentStatus function."""
        project_definition = project_config.ProjectDefinition()

        for status, expected_classifier in (
            ("experimental", "Development Status :: 2 - Pre-Alpha"),
            ("alpha", "Development Status :: 3 - Alpha"),
            ("beta", "Development Status :: 4 - Beta"),
            ("stable", "Development Status :: 5 - Production/Stable"),
            ("bogus", ""),
        ):
            project_definition.status = status
            classifier = project_definition.GetPythonTroveDevelopmentStatus()
            self.assertEqual(classifier, expected_classifier)


class ProjectDefinitionReaderTest(test_lib.BaseTestCase):
    """Tests for the project definition reader."""

    def testRead(self):
        """Tests the Read function."""
        file_object = io.StringIO(
            "[project]\nname: test\nname_description: Test\nstatus: beta\n"
        )
        project_definition_reader = project_config.ProjectDefinitionReader()

        project_definition = project_definition_reader.Read(file_object)

        self.assertEqual(project_definition.name, "test")
        self.assertEqual(project_definition.name_description, "Test")
        self.assertEqual(project_definition.status, "beta")
        self.assertIsNone(project_definition.maintainer)


if __name__ == "__main__":
    unittest.main()
