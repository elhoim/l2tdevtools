#!/usr/bin/env python3
"""Tests for the build tool."""

import os
import unittest

from l2tdevtools import projects

from tests import test_lib
from tools import build


class TestBuildHelper:
    """Build helper for testing.

    Attributes:
      distribution (str): name of the distribution.
    """

    LOG_FILENAME = "test_build.log"

    def __init__(self, build_required=True, failing_distribution=None):
        """Initializes a build helper for testing.

        Args:
          build_required (Optional[bool]): True if a build is required.
          failing_distribution (Optional[str]): name of the distribution for which
              the build fails.
        """
        super().__init__()
        self._build_required = build_required
        self._failing_distribution = failing_distribution
        self.distribution = "test"

    # pylint: disable=unused-argument

    def Build(self, source_helper_object):
        """Builds a project.

        Args:
          source_helper_object (SourceHelper): source helper.

        Returns:
          bool: True if successful, False otherwise.
        """
        return self.distribution != self._failing_distribution

    def CheckBuildRequired(self, source_helper_object):
        """Checks if a build is required.

        Args:
          source_helper_object (SourceHelper): source helper.

        Returns:
          bool: True if a build is required, False otherwise.
        """
        return self._build_required

    def Clean(self, source_helper_object):
        """Cleans the build.

        Args:
          source_helper_object (SourceHelper): source helper.
        """


class TestSourceHelper:
    """Source helper for testing.

    Attributes:
      project_name (str): name of the project.
    """

    def __init__(self, project_name):
        """Initializes a source helper for testing.

        Args:
          project_name (str): name of the project.
        """
        super().__init__()
        self.project_name = project_name


class ProjectBuilderTest(test_lib.BaseTestCase):
    """Tests for the project builder."""

    # pylint: disable=protected-access

    def _CreateProjectBuilder(self, build_helper):
        """Creates a project builder that uses a build helper for testing.

        Args:
          build_helper (TestBuildHelper): build helper.

        Returns:
          ProjectBuilder: project builder.
        """
        project_builder = build.ProjectBuilder("dpkg", "l2tdevtools", "build")
        project_builder._build_helpers["test"] = build_helper
        project_builder._source_helpers["test"] = TestSourceHelper("test")
        return project_builder

    def testBuild(self):
        """Tests the Build function."""
        project_definition = projects.ProjectDefinition("test")

        project_builder = self._CreateProjectBuilder(TestBuildHelper())
        self.assertTrue(project_builder.Build(project_definition))
        self.assertEqual(project_builder.new_builds, {"test"})

        # A project that is already built is not a new build.
        project_builder = self._CreateProjectBuilder(
            TestBuildHelper(build_required=False)
        )
        self.assertTrue(project_builder.Build(project_definition))
        self.assertEqual(project_builder.new_builds, set())

        # A project that failed to build for one of the distributions is not a
        # new build.
        project_builder = self._CreateProjectBuilder(
            TestBuildHelper(failing_distribution="second")
        )
        result = project_builder.Build(
            project_definition, distributions=["first", "second"]
        )
        self.assertFalse(result)
        self.assertEqual(project_builder.new_builds, set())

    def testGetDefinedProjectNames(self):
        """Tests the GetDefinedProjectNames function."""
        project_builder = build.ProjectBuilder("dpkg", "l2tdevtools", "build")
        project_builder.ReadProjectDefinitions(os.path.join("data", "projects.ini"))

        project_names = project_builder.GetDefinedProjectNames(
            ["pyyaml", "DFVFS", "dfwinreg", "Bogus"]
        )
        self.assertEqual(project_names, ["PyYAML", "dfvfs", "dfwinreg", "Bogus"])


if __name__ == "__main__":
    unittest.main()
