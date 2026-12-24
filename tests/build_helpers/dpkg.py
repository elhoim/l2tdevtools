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

    def _CheckChangelog(self, changelog_data, project_version):
        """Runs _CheckChangelogVersion on a dpkg changelog.

        Args:
          changelog_data (str): contents of the changelog or None if the changelog
              should not exist.
          project_version (str): version of the project.

        Returns:
          bool: result of _CheckChangelogVersion.
        """
        project_definition = projects.ProjectDefinition("test")

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = dpkg.DPKGBuildHelper(
            project_definition, l2tdevtools_path, {}
        )

        with test_lib.TempDirectory() as temp_directory:
            debian_directory = os.path.join(temp_directory, "debian")
            os.mkdir(debian_directory)

            if changelog_data is not None:
                changelog_path = os.path.join(debian_directory, "changelog")
                with open(changelog_path, "w", encoding="utf-8") as file_object:
                    file_object.write(changelog_data)

            return test_build_helper._CheckChangelogVersion(
                temp_directory, project_version
            )

    def testCheckChangelogVersion(self):
        """Tests the _CheckChangelogVersion function."""
        for changelog_version, project_version in (
            ("20240101-1", "20240101"),
            ("20240101-1ppa1~resolute", "20240101"),
            ("1:20240101-1", "20240101"),
            ("20240101", "20240101"),
            ("1.0-rc1-1", "1.0-rc1"),
        ):
            changelog_data = (
                f"test ({changelog_version:s}) unstable; urgency=low\n\n"
                f"  * Auto-generated\n"
            )
            result = self._CheckChangelog(changelog_data, project_version)
            self.assertTrue(result, changelog_version)

        for changelog_version, project_version in (
            ("20231231-1", "20240101"),
            ("20231231-1ppa1~resolute", "20240101"),
            ("1:20231231-1", "20240101"),
            ("1.0-1", "1.0.1"),
        ):
            changelog_data = (
                f"test ({changelog_version:s}) unstable; urgency=low\n\n"
                f"  * Auto-generated\n"
            )
            result = self._CheckChangelog(changelog_data, project_version)
            self.assertFalse(result, changelog_version)

        # Test with an unsupported, empty and missing changelog.
        self.assertFalse(self._CheckChangelog("Changes in 20240101\n", "20240101"))
        self.assertFalse(self._CheckChangelog("", "20240101"))
        self.assertFalse(self._CheckChangelog(None, "20240101"))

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
