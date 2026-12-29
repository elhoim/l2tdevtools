#!/usr/bin/env python3
"""Tests for the build tool."""

import os
import unittest

from tools import build

from tests import test_lib


class ProjectBuilderTest(test_lib.BaseTestCase):
    """Tests for the project builder class."""

    _PRESETS = """\
[preset1]
projects: project1,project2

[preset2]
projects: project2,project3

[preset3]
presets: preset1
projects: project4
"""

    def testReadProjectsPresets(self):
        """Tests the ReadProjectsPresets function."""
        project_builder = build.ProjectBuilder("wheel", "l2tdevtools", "build")

        with test_lib.TempDirectory() as temp_directory:
            path = os.path.join(temp_directory, "presets.ini")
            with open(path, "w", encoding="utf-8") as file_object:
                file_object.write(self._PRESETS)

            project_names = project_builder.ReadProjectsPresets(path, ["preset1"])
            self.assertEqual(sorted(project_names), ["project1", "project2"])

            project_names = project_builder.ReadProjectsPresets(
                path, ["preset2", "preset3"]
            )
            self.assertEqual(
                sorted(project_names), ["project1", "project2", "project3", "project4"]
            )

            with self.assertRaises(ValueError):
                project_builder.ReadProjectsPresets(path, ["preset1", "bogus"])


if __name__ == "__main__":
    unittest.main()
