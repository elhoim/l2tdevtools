#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import os
import unittest

from l2tdevtools import projects
from l2tdevtools.build_helpers import dpkg

from tests import test_lib
from tests.build_helpers import test_lib as build_helpers_test_lib


class DPKGBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build dpkg packages (.deb)."""

    # pylint: disable=protected-access

    # TODO: add tests for _BuildPrepare
    # TODO: add tests for _BuildFinalize
    # TODO: add tests for _CheckIsInstalled
    # TODO: add tests for _CreateOriginalSourcePackage
    # TODO: add tests for _CreateOriginalSourcePackageFromZip

    def testCreatePackagingFilesWithoutMaintainer(self):
        """Tests the _CreatePackagingFiles function without a maintainer."""
        project_definition = projects.ProjectDefinition("test")
        project_definition.build_system = "configure_make"
        project_definition.dpkg_build_dependencies = []
        project_definition.dpkg_dependencies = []
        project_definition.dpkg_template_additional = []
        project_definition.homepage_url = "https://example.com"

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = dpkg.DPKGBuildHelper(
            project_definition, l2tdevtools_path, {}
        )

        current_working_directory = os.getcwd()

        with test_lib.TempDirectory() as temp_directory:
            os.chdir(temp_directory)

            try:
                os.mkdir("test-1.0")

                result = test_build_helper._CreatePackagingFiles("test-1.0", "1.0")
                self.assertFalse(result)

                project_definition.maintainer = "Test <test@example.com>"

                result = test_build_helper._CreatePackagingFiles("test-1.0", "1.0")
                self.assertTrue(result)

            finally:
                os.chdir(current_working_directory)

    # TODO: add tests for _GetBuildHostDistribution

    def testReadLSBReleaseConfigurationFile(self):
        """Tests the _ReadLSBReleaseConfigurationFile function."""
        test_path = self._GetTestFilePath(["lsb-release"])
        self._SkipIfPathNotExists(test_path)

        project_definition = projects.ProjectDefinition("test")

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = dpkg.DPKGBuildHelper(
            project_definition, l2tdevtools_path, {}
        )
        lsb_release_values = test_build_helper._ReadLSBReleaseConfigurationFile(
            test_path
        )

        self.assertEqual(len(lsb_release_values), 4)

        expected_keys = [
            "distrib_codename",
            "distrib_description",
            "distrib_id",
            "distrib_release",
        ]

        self.assertEqual(sorted(lsb_release_values.keys()), expected_keys)

    # TODO: add tests for _RemoveOlderDPKGPackages
    # TODO: add tests for _RemoveOlderOriginalSourcePackage
    # TODO: add tests for _RemoveOlderSourceDPKGPackages

    def testRunLSBReleaseCommand(self):
        """Tests the _RunLSBReleaseCommand function."""
        project_definition = projects.ProjectDefinition("test")

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = dpkg.DPKGBuildHelper(
            project_definition, l2tdevtools_path, {}
        )
        output = test_build_helper._RunLSBReleaseCommand()

        if os.path.exists("/usr/bin/lsb_release"):
            self.assertIsNotNone(output)
        else:
            self.assertIsNone(output)

    # TODO: add tests for CheckBuildDependencies

    def testCheckProjectConfiguration(self):
        """Tests the CheckProjectConfiguration function."""
        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        current_working_directory = os.getcwd()

        for dpkg_path, maintainer, dpkg_template_control, expected_result in (
            (None, None, None, False),
            (None, "Test <test@example.com>", None, True),
            (None, None, "test-control", True),
            ("dpkg", None, None, True),
            (os.path.join("config", "dpkg"), None, None, True),
        ):
            project_definition = projects.ProjectDefinition("test")
            project_definition.build_dependencies = []
            project_definition.dpkg_template_control = dpkg_template_control
            project_definition.maintainer = maintainer

            test_build_helper = dpkg.DPKGBuildHelper(
                project_definition, l2tdevtools_path, {}
            )

            source_helper_object = build_helpers_test_lib.TestSourceHelper(
                "test", project_definition, "1.0"
            )

            with test_lib.TempDirectory() as temp_directory:
                os.chdir(temp_directory)

                try:
                    os.makedirs(os.path.join("test-1.0", dpkg_path or ""))

                    result = test_build_helper.CheckProjectConfiguration(
                        source_helper_object
                    )
                    self.assertEqual(result, expected_result)

                finally:
                    os.chdir(current_working_directory)


class ConfigureMakeDPKGBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build dpkg packages (.deb)."""

    # TODO: add tests for Build
    # TODO: add tests for CheckBuildRequired
    # TODO: add tests for Clean


class ConfigureMakeSourceDPKGBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build source dpkg packages (.deb)."""

    # TODO: add tests for Build
    # TODO: add tests for CheckBuildRequired
    # TODO: add tests for Clean


class PybuildDPKGBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build dpkg packages (.deb)."""

    # TODO: add tests for _GetFilenameSafeProjectInformation
    # TODO: add tests for Build
    # TODO: add tests for CheckBuildRequired
    # TODO: add tests for Clean


class PybuildSourceDPKGBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build source dpkg packages (.deb)."""

    # TODO: add tests for _GetFilenameSafeProjectInformation
    # TODO: add tests for Build
    # TODO: add tests for CheckBuildRequired
    # TODO: add tests for Clean


if __name__ == "__main__":
    unittest.main()
