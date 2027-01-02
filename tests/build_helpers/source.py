#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import logging
import sys
import unittest

from l2tdevtools import projects
from l2tdevtools.build_helpers import source

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


class _SourceBuildTestCase(test_lib.BaseTestCase):
    """Shared functionality of the source build helper tests."""

    def _Build(self, build_helper_class, exit_codes=None, **source_attributes):
        """Runs Build with a stand-in subprocess.

        Args:
          build_helper_class (type): build helper class.
          exit_codes (Optional[dict[str, int]]): exit codes of the commands.
          source_attributes (dict[str, str]): arguments of the source helper.

        Returns:
          tuple[bool, list[str]]: result of Build and the commands that were run.
        """
        build_helper = build_helper_class(projects.ProjectDefinition("test"), "", {})
        source_helper = build_test_lib.TestSourcePackageHelper(**source_attributes)
        test_subprocess = build_test_lib.TestSubprocess(exit_codes=exit_codes)

        with test_lib.ReplaceAttribute(source, "subprocess", test_subprocess):
            result = build_helper.Build(source_helper)

        return result, test_subprocess.commands

    def _TestMissingSource(self, build_helper_class):
        """Tests that Build fails if the source is missing.

        Args:
          build_helper_class (type): build helper class.
        """
        for attribute_name in ("source_package_path", "source_directory_path"):
            result, commands = self._Build(build_helper_class, **{attribute_name: None})
            self.assertFalse(result)
            self.assertEqual(commands, [])


class ConfigureMakeSourceBuildHelperTest(_SourceBuildTestCase):
    """Tests for the helper to build projects using configure and make."""

    def testBuild(self):
        """Tests the Build function."""
        configure_command = "(cd test-1.0 && ./configure > "
        make_command = "(cd test-1.0 && make >> "

        result, commands = self._Build(source.ConfigureMakeSourceBuildHelper)
        self.assertTrue(result)
        self.assertEqual(len(commands), 2)
        self.assertTrue(commands[0].startswith(configure_command))
        self.assertTrue(commands[1].startswith(make_command))

        for failing_command, number_of_commands in (("configure", 1), ("make", 2)):
            with self.assertLogs(level=logging.ERROR):
                result, commands = self._Build(
                    source.ConfigureMakeSourceBuildHelper,
                    exit_codes={failing_command: 1},
                )

            self.assertFalse(result)
            self.assertEqual(len(commands), number_of_commands)

        self._TestMissingSource(source.ConfigureMakeSourceBuildHelper)

    def testClean(self):
        """Tests the Clean function."""
        build_helper = source.ConfigureMakeSourceBuildHelper(
            projects.ProjectDefinition("test"), "", {}
        )
        self.assertIsNone(build_helper.Clean(None))


class SetupPySourceBuildHelperTest(_SourceBuildTestCase):
    """Tests for the helper to build projects using setup.py."""

    def testBuild(self):
        """Tests the Build function."""
        result, commands = self._Build(source.SetupPySourceBuildHelper)
        self.assertTrue(result)
        self.assertEqual(len(commands), 1)
        self.assertTrue(
            commands[0].startswith(
                f"(cd test-1.0 && {sys.executable:s} setup.py build > "
            )
        )

        with self.assertLogs(level=logging.ERROR):
            result, _ = self._Build(
                source.SetupPySourceBuildHelper, exit_codes={"setup.py": 1}
            )

        self.assertFalse(result)

        self._TestMissingSource(source.SetupPySourceBuildHelper)


if __name__ == "__main__":
    unittest.main()
