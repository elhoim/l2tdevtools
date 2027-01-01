#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import os
import unittest

from l2tdevtools import projects
from l2tdevtools.build_helpers import factory
from l2tdevtools.build_helpers import rpm
from l2tdevtools.build_helpers import source
from l2tdevtools.build_helpers import wheel

from tests import test_lib


class BuildHelperFactoryTest(test_lib.BaseTestCase):
    """Tests the factory class for build helpers."""

    def testNewBuildHelper(self):
        """Tests the NewBuildHelper function."""
        project_definition = projects.ProjectDefinition("test")

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        build_helper = factory.BuildHelperFactory.NewBuildHelper(
            project_definition, "source", l2tdevtools_path, {}
        )
        self.assertIsNone(build_helper)

        project_definition.build_system = "setup_py"
        build_helper = factory.BuildHelperFactory.NewBuildHelper(
            project_definition, "source", l2tdevtools_path, {}
        )
        self.assertIsNotNone(build_helper)

        build_helper = factory.BuildHelperFactory.NewBuildHelper(
            project_definition, "bogus", l2tdevtools_path, {}
        )
        self.assertIsNone(build_helper)

        for build_system, build_target, expected_class in (
            ("configure_make", "source", source.ConfigureMakeSourceBuildHelper),
            ("configure_make", "rpm", rpm.ConfigureMakeRPMBuildHelper),
            ("setup_py", "source", source.SetupPySourceBuildHelper),
            ("flit", "wheel", wheel.BuildWheelBuildHelper),
            ("hatchling", "srpm", rpm.PyprojectSRPMBuildHelper),
            ("poetry", "rpm", rpm.PyprojectRPMBuildHelper),
            ("scikit", "wheel", wheel.BuildWheelBuildHelper),
            ("setuptools", "wheel", wheel.BuildWheelBuildHelper),
        ):
            project_definition.build_system = build_system
            build_helper = factory.BuildHelperFactory.NewBuildHelper(
                project_definition, build_target, l2tdevtools_path, {}
            )
            self.assertIs(type(build_helper), expected_class)


if __name__ == "__main__":
    unittest.main()
