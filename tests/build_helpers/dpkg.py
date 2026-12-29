#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import os
import unittest

from l2tdevtools import projects
from l2tdevtools.build_helpers import dpkg

from tests import test_lib


class DPKGBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build dpkg packages (.deb)."""

    # pylint: disable=protected-access

    # TODO: add tests for _BuildPrepare
    # TODO: add tests for _BuildFinalize
    # TODO: add tests for _CheckIsInstalled
    # TODO: add tests for _CreateOriginalSourcePackage
    # TODO: add tests for _CreateOriginalSourcePackageFromZip
    # TODO: add tests for _CreatePackagingFiles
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


class PybuildDPKGBuildHelperBaseTest(test_lib.BaseTestCase):
    """Tests for the shared dh-pybuild build system functionality."""

    # pylint: disable=protected-access

    def testCheckArchitectureDependent(self):
        """Tests the _CheckArchitectureDependent function."""
        project_definition = projects.ProjectDefinition("test")
        test_build_helper = dpkg.PybuildDPKGBuildHelperBase(
            project_definition, os.getcwd(), {}
        )

        with test_lib.TempDirectory() as temp_directory:
            module_path = os.path.join(temp_directory, "dist-packages", "test")
            os.makedirs(module_path)

            with open(
                os.path.join(module_path, "__init__.py"), "w", encoding="utf-8"
            ) as file_object:
                file_object.write("")

            with self.assertNoLogs(level="WARNING"):
                result = test_build_helper._CheckArchitectureDependent(temp_directory)
            self.assertTrue(result)

            with open(os.path.join(module_path, "_test.abi3.so"), "wb") as file_object:
                file_object.write(b"")

            with self.assertLogs(level="WARNING") as log_context:
                result = test_build_helper._CheckArchitectureDependent(temp_directory)
            self.assertFalse(result)
            self.assertEqual(len(log_context.output), 1)
            self.assertIn("_test.abi3.so", log_context.output[0])
            self.assertIn("architecture_dependent", log_context.output[0])

            project_definition.architecture_dependent = True
            with self.assertNoLogs(level="WARNING"):
                result = test_build_helper._CheckArchitectureDependent(temp_directory)
            self.assertTrue(result)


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
