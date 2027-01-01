#!/usr/bin/env python3
"""Tests for the project definitions."""

import io
import logging
import os
import unittest

from l2tdevtools import projects

from tests import test_lib


class ProjectDefinitionTest(test_lib.BaseTestCase):
    """Tests for the project definition."""

    def testInitialize(self):
        """Tests the __init__ function."""
        project_definition = projects.ProjectDefinition("name")
        self.assertIsNotNone(project_definition)


class ProjectVersionDefinitionTest(test_lib.BaseTestCase):
    """Tests for the project version definition."""

    def testInitialize(self):
        """Tests the __init__ function."""
        project_version_definition = projects.ProjectVersionDefinition("")
        self.assertIsNotNone(project_version_definition)

        project_version_definition = projects.ProjectVersionDefinition(">1.0")
        self.assertIsNotNone(project_version_definition)

        project_version_definition = projects.ProjectVersionDefinition("<=1.0")
        self.assertIsNotNone(project_version_definition)

        project_version_definition = projects.ProjectVersionDefinition(">=1.0,<2.0")
        self.assertIsNotNone(project_version_definition)

        project_version_definition = projects.ProjectVersionDefinition(">=1.0,==2.0")
        self.assertIsNotNone(project_version_definition)

        project_version_definition = projects.ProjectVersionDefinition(
            ">=1.0,<2.0,>3.0"
        )
        self.assertIsNotNone(project_version_definition)

        project_version_definition = projects.ProjectVersionDefinition("bogus")
        self.assertIsNotNone(project_version_definition)

    def testVersionStringAttribute(self):
        """Tests the version_string attribute."""
        project_version_definition = projects.ProjectVersionDefinition(">1.0")
        self.assertIsNotNone(project_version_definition)

        self.assertEqual(project_version_definition.version_string, ">1.0")

    def testGetEarliestVersion(self):
        """Tests the GetEarliestVersion function."""
        project_version_definition = projects.ProjectVersionDefinition(">1.0")
        self.assertIsNotNone(project_version_definition)

        earliest_version = project_version_definition.GetEarliestVersion()
        self.assertEqual(earliest_version, [">", "1", "0"])

        project_version_definition = projects.ProjectVersionDefinition("")
        self.assertIsNone(project_version_definition.GetEarliestVersion())

    def testGetLatestVersion(self):
        """Tests the GetLatestVersion function."""
        project_version_definition = projects.ProjectVersionDefinition(">=1.0,<2.5")
        latest_version = project_version_definition.GetLatestVersion()
        self.assertEqual(latest_version, ["<", "2", "5"])

        for version_string in ("", ">=1.0"):
            project_version_definition = projects.ProjectVersionDefinition(
                version_string
            )
            self.assertIsNone(project_version_definition.GetLatestVersion())

    def testUnsupportedVersionString(self):
        """Tests __init__ with unsupported version strings."""
        for version_string, expected_earliest_version in (
            (">=1.0,<2.0,<3.0", None),
            (">=1.0,==2.0", [">=", "1", "0"]),
            ("bogus", None),
            ("<1,<a", ["<", "1"]),
        ):
            with self.assertLogs(level=logging.WARNING):
                project_version_definition = projects.ProjectVersionDefinition(
                    version_string
                )

            earliest_version = project_version_definition.GetEarliestVersion()
            self.assertEqual(earliest_version, expected_earliest_version)
            self.assertIsNone(project_version_definition.GetLatestVersion())


class ProjectDefinitionReaderTest(test_lib.BaseTestCase):
    """Tests for the project definition reader."""

    # TODO: test _GetConfigValue function.

    def testRead(self):
        """Tests the Read function."""
        config_file = os.path.join("data", "projects.ini")

        project_definitions = {}
        with io.open(config_file, "r", encoding="utf-8") as file_object:
            project_definition_reader = projects.ProjectDefinitionReader()
            for project_definition in project_definition_reader.Read(file_object):
                project_definitions[project_definition.name] = project_definition

        self.assertGreaterEqual(len(project_definitions), 1)

        project_definition = project_definitions["artifacts"]

        self.assertEqual(project_definition.name, "artifacts")
        self.assertIsNotNone(project_definition.version)

        self.assertEqual(project_definition.version.version_string, ">=20150409")

        expected_download_url = (
            "https://github.com/ForensicArtifacts/artifacts/releases"
        )
        self.assertEqual(project_definition.download_url, expected_download_url)

    def testReadValues(self):
        """Tests the Read function with single and multiple values."""
        list_names = [
            "build_dependencies",
            "configure_options",
            "disabled",
            "dpkg_build_dependencies",
            "dpkg_configure_options",
            "dpkg_dependencies",
            "dpkg_template_additional",
            "dpkg_template_install",
            "dpkg_template_install_python3",
            "pkg_configure_options",
            "rpm_build_dependencies",
            "rpm_dependencies",
        ]
        lines = [
            "[no_download_url]",
            "[empty]",
            "download_url: url",
            "[test]",
            "download_url: url",
            "version: >=1.0",
        ]
        lines.extend([f"{name:s}: a,b" for name in list_names])

        file_object = io.StringIO("\n".join(lines))
        project_definition_reader = projects.ProjectDefinitionReader()
        project_definitions = list(project_definition_reader.Read(file_object))

        self.assertEqual(
            [definition.name for definition in project_definitions], ["empty", "test"]
        )
        for name in list_names:
            self.assertEqual(getattr(project_definitions[0], name), [], name)
            self.assertEqual(getattr(project_definitions[1], name), ["a", "b"], name)

        self.assertIsNone(project_definitions[0].architecture_dependent)
        self.assertEqual(
            project_definitions[1].version.GetEarliestVersion(), [">=", "1", "0"]
        )


if __name__ == "__main__":
    unittest.main()
