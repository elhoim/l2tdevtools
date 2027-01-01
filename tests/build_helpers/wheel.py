#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import logging
import os
import shutil
import sys
import unittest

from l2tdevtools import projects
from l2tdevtools.build_helpers import wheel

from tests import test_lib as shared_test_lib
from tests.build_helpers import test_lib


class WheelBuildHelperTest(shared_test_lib.BaseTestCase):
    """Tests for the helper to build Python wheel packages (.whl)."""

    # pylint: disable=protected-access

    _TEST_PROJECT_NAME = "dfdatetime"
    _TEST_PROJECT_VERSION = "20190517"

    def testInitialize(self):
        """Tests the __init__ function."""
        project_definition = projects.ProjectDefinition("test")

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = wheel.WheelBuildHelper(
            project_definition, l2tdevtools_path, {}
        )
        self.assertIsNotNone(test_build_helper)

    def testGetWheelFilenameProjectInformation(self):
        """Tests the _GetWheelFilenameProjectInformation function."""
        project_definition = projects.ProjectDefinition(self._TEST_PROJECT_NAME)

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = wheel.WheelBuildHelper(
            project_definition, l2tdevtools_path, {}
        )

        source_helper_object = test_lib.TestSourceHelper(
            self._TEST_PROJECT_NAME, project_definition, self._TEST_PROJECT_VERSION
        )

        project_name, project_version = (
            test_build_helper._GetWheelFilenameProjectInformation(source_helper_object)
        )
        self.assertEqual(project_name, self._TEST_PROJECT_NAME)
        self.assertEqual(project_version, self._TEST_PROJECT_VERSION)

    def testInitializeArchitecture(self):
        """Tests the architecture determined by the __init__ function."""
        project_definition = projects.ProjectDefinition("test")

        for bits, expected_architecture in (
            ("32bit", "win32"),
            ("64bit", "win_amd64"),
            ("", None),
        ):
            test_platform = test_lib.TestPlatform(bits=bits)
            with shared_test_lib.ReplaceAttribute(wheel, "platform", test_platform):
                test_build_helper = wheel.WheelBuildHelper(project_definition, "", {})

            self.assertEqual(test_build_helper.architecture, expected_architecture)

    def testGetWheelFilenameProjectInformationWithSetupName(self):
        """Tests _GetWheelFilenameProjectInformation with a setup name."""
        project_definition = projects.ProjectDefinition("test")
        project_definition.setup_name = "setup"
        test_build_helper = wheel.WheelBuildHelper(project_definition, "", {})
        source_helper_object = test_lib.TestSourcePackageHelper()

        result = test_build_helper._GetWheelFilenameProjectInformation(
            source_helper_object
        )
        self.assertEqual(result, ("setup", "1.0"))

        project_definition.wheel_name = "wheel"
        result = test_build_helper._GetWheelFilenameProjectInformation(
            source_helper_object
        )
        self.assertEqual(result, ("wheel", "1.0"))

    def testMoveWheel(self):
        """Tests the _MoveWheel function."""
        test_build_helper = wheel.WheelBuildHelper(
            projects.ProjectDefinition("test"), "", {}
        )
        source_helper_object = test_lib.TestSourcePackageHelper(
            source_directory_path="source"
        )
        filename = "test-1.0-py3-none-any.whl"
        source_path = os.path.join("source", "dist", filename)

        with shared_test_lib.TempWorkingDirectory():
            with self.assertLogs(level=logging.ERROR):
                self.assertFalse(test_build_helper._MoveWheel(source_helper_object))

            shared_test_lib.CreateTestFile(source_path, "new")
            self.assertTrue(test_build_helper._MoveWheel(source_helper_object))
            self.assertEqual(shared_test_lib.ReadTestFile(filename), "new")
            self.assertFalse(os.path.exists(source_path))

            shared_test_lib.CreateTestFile(source_path, "newer")
            with self.assertLogs(level=logging.WARNING):
                self.assertTrue(test_build_helper._MoveWheel(source_helper_object))

            self.assertEqual(shared_test_lib.ReadTestFile(filename), "new")

        source_helper_object = test_lib.TestSourcePackageHelper(
            source_directory_path=None
        )
        self.assertFalse(test_build_helper._MoveWheel(source_helper_object))

    def testCheckBuildDependenciesWithPythonDependencies(self):
        """Tests CheckBuildDependencies with build dependencies."""
        project_definition = projects.ProjectDefinition("test")
        project_definition.build_dependencies = ["fuse", "cython", "zlib"]
        test_build_helper = wheel.WheelBuildHelper(project_definition, "", {})

        self.assertEqual(test_build_helper.CheckBuildDependencies(), ["cython"])

    def testCheckBuildDependencies(self):
        """Tests the CheckBuildDependencies function."""
        project_definition = projects.ProjectDefinition(self._TEST_PROJECT_NAME)
        project_definition.build_dependencies = []

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = wheel.WheelBuildHelper(
            project_definition, l2tdevtools_path, {}
        )

        missing_packages = test_build_helper.CheckBuildDependencies()
        self.assertEqual(missing_packages, [])

    def testCheckBuildRequired(self):
        """Tests the CheckBuildRequired function."""
        project_definition = projects.ProjectDefinition(self._TEST_PROJECT_NAME)
        project_definition.build_dependencies = []

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = wheel.WheelBuildHelper(
            project_definition, l2tdevtools_path, {}
        )

        source_helper_object = test_lib.TestSourceHelper(
            self._TEST_PROJECT_NAME, project_definition, self._TEST_PROJECT_VERSION
        )

        result = test_build_helper.CheckBuildRequired(source_helper_object)
        self.assertTrue(result)

    def testClean(self):
        """Tests the Clean function."""
        project_definition = projects.ProjectDefinition(self._TEST_PROJECT_NAME)
        project_definition.build_dependencies = []

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = wheel.WheelBuildHelper(
            project_definition, l2tdevtools_path, {}
        )

        source_helper_object = test_lib.TestSourceHelper(
            self._TEST_PROJECT_NAME, project_definition, self._TEST_PROJECT_VERSION
        )

        with shared_test_lib.TempDirectory() as temp_directory:
            test_filename = f"{self._TEST_PROJECT_NAME:s}-20180101-py3-none-any.whl"
            test_path = os.path.join(temp_directory, test_filename)

            with open(test_path, "a", encoding="utf-8"):
                pass

            test_wheel_filename = (
                f"{self._TEST_PROJECT_NAME:s}-{self._TEST_PROJECT_VERSION:s}-py3-"
                f"none-any.whl"
            )

            test_path = os.path.join(temp_directory, test_wheel_filename)
            with open(test_path, "a", encoding="utf-8"):
                pass

            directory_entries = os.listdir(temp_directory)
            self.assertEqual(len(directory_entries), 2)

            current_working_directory = os.getcwd()
            os.chdir(temp_directory)

            try:
                test_build_helper.Clean(source_helper_object)
            finally:
                os.chdir(current_working_directory)

            directory_entries = os.listdir(temp_directory)
            self.assertEqual(len(directory_entries), 1)
            self.assertIn(test_wheel_filename, directory_entries)


class ConfigureMakeWheelBuildHelperTest(shared_test_lib.BaseTestCase):
    """Tests for the helper to build Python wheel packages (.whl)."""

    _TEST_PROJECT_NAME = "libsigscan"
    _TEST_PROJECT_VERSION = "20231201"

    def testBuild(self):
        """Tests the Build function."""
        project_definition = projects.ProjectDefinition(self._TEST_PROJECT_NAME)
        project_definition.build_dependencies = []
        project_definition.wheel_name = "libsigscan_python"

        l2tdevtools_path = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        test_build_helper = wheel.ConfigureMakeWheelBuildHelper(
            project_definition, l2tdevtools_path, {}
        )

        source_helper_object = test_lib.TestSourceHelper(
            self._TEST_PROJECT_NAME, project_definition, self._TEST_PROJECT_VERSION
        )

        with shared_test_lib.TempDirectory() as temp_directory:
            test_filename = (
                f"{self._TEST_PROJECT_NAME:s}-{self._TEST_PROJECT_VERSION:s}.tar.gz"
            )
            test_path = os.path.join(l2tdevtools_path, "test_data", test_filename)

            shutil.copy(test_path, temp_directory)

            directory_entries = os.listdir(temp_directory)
            self.assertEqual(len(directory_entries), 1)

            current_working_directory = os.getcwd()
            os.chdir(temp_directory)

            try:
                source_helper_object.Create()
                test_build_helper.Build(source_helper_object)
            finally:
                os.chdir(current_working_directory)

            directory_entries = os.listdir(temp_directory)
            self.assertIn("build.log", directory_entries)

            if len(directory_entries) < 4:
                build_log_path = os.path.join(temp_directory, "build.log")
                with open(build_log_path, "r", encoding="utf-8") as file_object:
                    print("".join(file_object.readlines()))

            self.assertEqual(len(directory_entries), 4)


class BuildWheelBuildHelperTest(shared_test_lib.BaseTestCase):
    """Tests for the helper to build Python wheel packages using build."""

    def _Build(self, build_helper_class, configuration_file, exit_code=0):
        """Runs Build with a stand-in subprocess.

        Args:
          build_helper_class (type): build helper class.
          configuration_file (str): name of the project configuration file.
          exit_code (Optional[int]): exit code of the build command.

        Returns:
          tuple[bool, list[str]]: result of Build and the commands that were run.
        """
        test_build_helper = build_helper_class(
            projects.ProjectDefinition("test"), "", {}
        )
        source_helper_object = test_lib.TestSourcePackageHelper(
            source_directory_path="source"
        )
        test_subprocess = test_lib.TestSubprocess(exit_codes={"build": exit_code})

        with shared_test_lib.TempWorkingDirectory():
            shared_test_lib.CreateTestFile(os.path.join("source", configuration_file))
            shared_test_lib.CreateTestFile(
                os.path.join("source", "dist", "test-1.0-py3-none-any.whl")
            )
            with shared_test_lib.ReplaceAttribute(wheel, "subprocess", test_subprocess):
                result = test_build_helper.Build(source_helper_object)

            self.assertEqual(os.path.exists("test-1.0-py3-none-any.whl"), result)

        return result, test_subprocess.commands

    def testBuild(self):
        """Tests the Build functions."""
        expected_command = f'(cd source && "{sys.executable:s}" -m build --wheel > '

        for build_helper_class, configuration_file in (
            (wheel.BuildWheelBuildHelper, "pyproject.toml"),
            (wheel.ConfigureMakeWheelBuildHelper, "pyproject.toml"),
            (wheel.ConfigureMakeWheelBuildHelper, "setup.py"),
        ):
            result, commands = self._Build(build_helper_class, configuration_file)
            self.assertTrue(result)
            self.assertTrue(commands[0].startswith(expected_command))

            with self.assertLogs(level=logging.ERROR):
                result, _ = self._Build(
                    build_helper_class, configuration_file, exit_code=1
                )

            self.assertFalse(result)

        with self.assertRaises(RuntimeError):
            self._Build(wheel.ConfigureMakeWheelBuildHelper, "Makefile")

    def testBuildWithMissingSource(self):
        """Tests the Build functions with a missing source."""
        for build_helper_class in (
            wheel.BuildWheelBuildHelper,
            wheel.ConfigureMakeWheelBuildHelper,
        ):
            test_build_helper = build_helper_class(
                projects.ProjectDefinition("test"), "", {}
            )
            for attribute_name in ("source_package_path", "source_directory_path"):
                source_helper_object = test_lib.TestSourcePackageHelper(
                    **{attribute_name: None}
                )
                self.assertFalse(test_build_helper.Build(source_helper_object))


if __name__ == "__main__":
    unittest.main()
