#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import os
import unittest

from l2tdevtools.build_helpers import interface
from l2tdevtools import projects

from tests import test_lib


class BuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build projects from source."""

    # pylint: disable=protected-access

    def testCheckBuildDependencies(self):
        """Tests the CheckBuildDependencies function."""
        project_definition = projects.ProjectDefinition("test")
        build_helper = interface.BuildHelper(project_definition, "", {})

        build_dependencies = build_helper.CheckBuildDependencies()
        self.assertEqual(build_dependencies, [])

    def testCheckBuildRequired(self):
        """Tests the CheckBuildRequired function."""
        project_definition = projects.ProjectDefinition("test")
        build_helper = interface.BuildHelper(project_definition, "", {})

        result = build_helper.CheckBuildRequired(None)
        self.assertTrue(result)

    def testCheckProjectConfiguration(self):
        """Tests the CheckProjectConfiguration function."""
        project_definition = projects.ProjectDefinition("test")
        build_helper = interface.BuildHelper(project_definition, "", {})

        self.assertTrue(build_helper.CheckProjectConfiguration())

    def testRemoveOlderSourceDirectories(self):
        """Tests the _RemoveOlderSourceDirectories function."""
        project_definition = projects.ProjectDefinition("test")
        build_helper = interface.BuildHelper(project_definition, "", {})

        with test_lib.TempWorkingDirectory():
            os.mkdir("test-1.0")
            os.mkdir("test-2.0")
            test_lib.CreateTestFile("test-0.5")

            build_helper._RemoveOlderSourceDirectories("test", "2.0")

            self.assertEqual(sorted(os.listdir(".")), ["test-0.5", "test-2.0"])

    def testRemoveOlderSourcePackages(self):
        """Tests the _RemoveOlderSourcePackages function."""
        project_definition = projects.ProjectDefinition("test")
        build_helper = interface.BuildHelper(project_definition, "", {})

        with test_lib.TempWorkingDirectory():
            for version in ("1.0", "2.0"):
                for extension in ("tar.gz", "tgz", "zip"):
                    test_lib.CreateTestFile(f"test-{version:s}.{extension:s}")

            build_helper._RemoveOlderSourcePackages("test", "2.0")

            self.assertEqual(
                sorted(os.listdir(".")),
                ["test-2.0.tar.gz", "test-2.0.tgz", "test-2.0.zip"],
            )


if __name__ == "__main__":
    unittest.main()
