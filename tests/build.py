#!/usr/bin/env python3
"""Tests for the script to automate creating builds of projects."""

import contextlib
import io
import logging
import os
import unittest

from l2tdevtools import projects
from tools import build

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


class _TestBuildHelper:
    """Build helper for testing.

    Attributes:
      calls (list[str]): methods that have been called.
      distribution (str): distribution.
    """

    LOG_FILENAME = "build.log"

    def __init__(
        self,
        build_required=True,
        build_result=True,
        configuration_result=True,
        missing_packages=None,
        writes_log=False,
    ):
        """Initializes a build helper.

        Args:
          build_required (Optional[bool]): True if a build is required.
          build_result (Optional[bool]): result of Build.
          configuration_result (Optional[bool]): result of CheckProjectConfiguration.
          missing_packages (Optional[list[str]]): names of missing build dependencies.
          writes_log (Optional[bool]): True if Build should create a log file.
        """
        super().__init__()
        self._build_required = build_required
        self._build_result = build_result
        self._configuration_result = configuration_result
        self._missing_packages = missing_packages or []
        self._writes_log = writes_log
        self.calls = []
        self.distribution = None

    # pylint: disable=invalid-name,unused-argument

    def Build(self, source_helper_object):
        """Builds.

        Args:
          source_helper_object (SourceHelper): source helper.

        Returns:
          bool: fixed result.
        """
        self.calls.append(f"Build {self.distribution!s}")
        if self._writes_log:
            test_lib.CreateTestFile(self.LOG_FILENAME, "log")
        return self._build_result

    def CheckBuildDependencies(self):
        """Checks the build dependencies.

        Returns:
          list[str]: names of missing packages.
        """
        return self._missing_packages

    def CheckBuildRequired(self, source_helper_object):
        """Checks if a build is required.

        Args:
          source_helper_object (SourceHelper): source helper.

        Returns:
          bool: fixed result.
        """
        return self._build_required

    def CheckProjectConfiguration(self):
        """Checks the project configuration.

        Returns:
          bool: fixed result.
        """
        return self._configuration_result

    def Clean(self, source_helper_object):
        """Cleans.

        Args:
          source_helper_object (SourceHelper): source helper.
        """
        self.calls.append("Clean")


class _TestSourceHelper(build_test_lib.TestSourcePackageHelper):
    """Source helper for testing."""

    creates = True

    def Create(self):  # pylint: disable=invalid-name
        """Creates the source directory.

        Returns:
          bool: fixed result.
        """
        return self.creates


def _CreateProjectDefinition(name="test", build_system=None):
    """Creates a project definition for testing.

    Args:
      name (str): name of the project.
      build_system (Optional[str]): build system.

    Returns:
      ProjectDefinition: project definition.
    """
    project_definition = projects.ProjectDefinition(name)
    project_definition.build_system = build_system
    return project_definition


def _CreateFactoryModule(build_helper_object):
    """Creates a stand-in for the build helper factory module.

    Args:
      build_helper_object (_TestBuildHelper): build helper to return.

    Returns:
      type: factory module stand-in.
    """

    class TestFactoryModule:
        """Stand-in for the factory module."""

        class BuildHelperFactory:
            """Stand-in for the build helper factory."""

            @classmethod
            def NewBuildHelper(cls, *unused_args):
                """Creates a build helper.

                Returns:
                  _TestBuildHelper: build helper.
                """
                return build_helper_object

    return TestFactoryModule


class ProjectBuilderTest(test_lib.BaseTestCase):
    """Tests for the project builder."""

    # pylint: disable=protected-access

    def _CreateBuilder(
        self, build_helper_object=None, source_helper_object=None, build_target="dpkg"
    ):
        """Creates a project builder with helpers for the project "test".

        Args:
          build_helper_object (Optional[_TestBuildHelper]): build helper.
          source_helper_object (Optional[_TestSourceHelper]): source helper.
          build_target (Optional[str]): build target.

        Returns:
          ProjectBuilder: project builder.
        """
        project_builder = build.ProjectBuilder(build_target, "l2tdevtools", ".")
        if build_helper_object:
            project_builder._build_helpers["test"] = build_helper_object
        if source_helper_object:
            project_builder._source_helpers["test"] = source_helper_object

        return project_builder

    def testBuild(self):
        """Tests the Build function."""
        project_definition = _CreateProjectDefinition()

        for build_target, distributions, expected_distribution in (
            ("dpkg", None, "None"),
            ("dpkg-source", None, "resolute"),
            ("dpkg-source", ["noble"], "noble"),
        ):
            build_helper_object = _TestBuildHelper(writes_log=True)
            project_builder = self._CreateBuilder(
                build_helper_object=build_helper_object,
                source_helper_object=_TestSourceHelper(),
                build_target=build_target,
            )
            with test_lib.TempWorkingDirectory():
                result = project_builder.Build(
                    project_definition, distributions=distributions
                )

                self.assertFalse(os.path.exists("build.log"))

            self.assertTrue(result)
            self.assertEqual(
                build_helper_object.calls,
                ["Clean", f"Build {expected_distribution:s}"],
            )

    def testBuildNotRequired(self):
        """Tests the Build function if no build is required."""
        build_helper_object = _TestBuildHelper(build_required=False)
        project_builder = self._CreateBuilder(
            build_helper_object=build_helper_object,
            source_helper_object=_TestSourceHelper(),
        )

        with test_lib.TempWorkingDirectory():
            self.assertTrue(project_builder.Build(_CreateProjectDefinition()))

        self.assertEqual(build_helper_object.calls, ["Clean"])

    def testBuildFailures(self):
        """Tests the Build function with failures."""
        project_definition = _CreateProjectDefinition()

        for project_builder in (
            self._CreateBuilder(),
            self._CreateBuilder(build_helper_object=_TestBuildHelper()),
        ):
            with self.assertLogs(level=logging.WARNING):
                self.assertFalse(project_builder.Build(project_definition))

        for writes_log in (False, True):
            project_builder = self._CreateBuilder(
                build_helper_object=_TestBuildHelper(
                    build_result=False, writes_log=writes_log
                ),
                source_helper_object=_TestSourceHelper(),
            )
            with test_lib.TempWorkingDirectory():
                test_lib.CreateTestFile("test_build.log", "old")
                with self.assertLogs(level=logging.WARNING):
                    self.assertFalse(project_builder.Build(project_definition))

                expected_data = "log" if writes_log else "old"
                self.assertEqual(test_lib.ReadTestFile("test_build.log"), expected_data)
                self.assertFalse(os.path.exists("build.log"))

    def testCheckBuildDependencies(self):
        """Tests the CheckBuildDependencies function."""
        build_helper_object = _TestBuildHelper(missing_packages=["package"])
        factory_module = _CreateFactoryModule(build_helper_object)

        for filename, expected_build_system in (
            ("configure", "configure_make"),
            ("setup.py", "setup_py"),
            ("pyproject.toml", "pyproject"),
        ):
            project_definition = _CreateProjectDefinition()
            project_builder = self._CreateBuilder(
                source_helper_object=_TestSourceHelper(source_directory_path="source")
            )
            with test_lib.TempWorkingDirectory():
                test_lib.CreateTestFile(os.path.join("source", filename))
                with test_lib.ReplaceAttribute(build, "build_helper", factory_module):
                    result = project_builder.CheckBuildDependencies(project_definition)

            self.assertEqual(result, ["package"])
            self.assertEqual(project_definition.build_system, expected_build_system)
            self.assertIs(project_builder._build_helpers["test"], build_helper_object)

    def testCheckBuildDependenciesFailures(self):
        """Tests the CheckBuildDependencies function with failures."""

        class TestSourceHelper(_TestSourceHelper):
            """Source helper that fails to create the source directory."""

            creates = False

        for source_helper_object, build_system, expected_level in (
            (None, None, logging.WARNING),
            (_TestSourceHelper(source_package_path=None), None, logging.INFO),
            (TestSourceHelper(), None, logging.ERROR),
            (_TestSourceHelper(source_directory_path=None), None, logging.INFO),
            (_TestSourceHelper(), None, logging.WARNING),
            (_TestSourceHelper(), "bogus", logging.WARNING),
        ):
            project_builder = self._CreateBuilder(
                source_helper_object=source_helper_object
            )
            with test_lib.TempWorkingDirectory():
                with self.assertLogs(level=expected_level):
                    result = project_builder.CheckBuildDependencies(
                        _CreateProjectDefinition(build_system=build_system)
                    )

            self.assertEqual(result, [])
            self.assertEqual(project_builder._build_helpers, {})

    def testCheckProjectConfiguration(self):
        """Tests the CheckProjectConfiguration function."""
        project_definition = _CreateProjectDefinition()

        project_builder = self._CreateBuilder()
        with self.assertLogs(level=logging.WARNING):
            self.assertFalse(
                project_builder.CheckProjectConfiguration(project_definition)
            )

        for expected_result in (True, False):
            project_builder = self._CreateBuilder(
                build_helper_object=_TestBuildHelper(
                    configuration_result=expected_result
                )
            )
            result = project_builder.CheckProjectConfiguration(project_definition)
            self.assertEqual(result, expected_result)

    def testDownload(self):
        """Tests the Download function."""

        class TestSourcePackageHelper:
            """Source package helper that does not download."""

            def __init__(self, *unused_args):
                """Initializes a source helper."""

            # pylint: disable=invalid-name

            def Clean(self):
                """Cleans."""

            def Download(self):
                """Downloads.

                Returns:
                  str: filename of the source package.
                """
                return "package.tar.gz"

        class TestSourceHelperModule:
            """Stand-in for the source_helper module."""

            SourcePackageHelper = TestSourcePackageHelper

        project_definition = _CreateProjectDefinition()
        project_definition.download_url = "https://pypi.org/project/test"

        for build_target, has_script, exit_code, expected_result in (
            ("download", False, 0, True),
            ("download", True, 0, True),
            ("download", True, 1, False),
            ("dpkg", True, 1, True),
        ):
            project_builder = self._CreateBuilder(build_target=build_target)
            test_subprocess = build_test_lib.TestSubprocess(
                exit_codes={"post-download.sh": exit_code}
            )
            context = contextlib.nullcontext()
            if not expected_result:
                context = self.assertLogs(level=logging.ERROR)

            with test_lib.TempWorkingDirectory():
                if has_script:
                    test_lib.CreateTestFile("post-download.sh")

                with test_lib.ReplaceAttribute(
                    build, "source_helper", TestSourceHelperModule
                ):
                    with test_lib.ReplaceAttribute(
                        build, "subprocess", test_subprocess
                    ):
                        with context:
                            result = project_builder.Download(project_definition)

            self.assertEqual(result, expected_result)
            self.assertEqual("test" in project_builder._source_helpers, expected_result)
            expected_commands = []
            if build_target == "download" and has_script:
                expected_commands = ["sh ./post-download.sh package.tar.gz"]

            self.assertEqual(test_subprocess.commands, expected_commands)

    def testReadProjectsPreset(self):
        """Tests the ReadProjectsPreset function."""
        project_builder = self._CreateBuilder()

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile(
                "presets.ini",
                "[a]\nprojects: one\n[b]\npresets: a,bogus\nprojects: two\n",
            )
            project_names = project_builder.ReadProjectsPreset("presets.ini", "b")
            self.assertEqual(sorted(project_names), ["one", "two"])

            project_names = project_builder.ReadProjectsPreset("presets.ini", "c")
            self.assertEqual(project_names, [])


class BuildScriptTest(test_lib.BaseTestCase):
    """Tests for the Main function."""

    _PRESETS_INI = "[preset]\nprojects: good,off\n"

    _PROJECTS_INI = "\n".join(
        [
            "[good]",
            "build_system: setup_py",
            "download_url: url",
            "[off]",
            "build_system: setup_py",
            "download_url: url",
            "disabled: all",
        ]
    )

    def _Run(
        self,
        arguments,
        build_helper_object=None,
        downloads=True,
        configuration_files=("presets.ini", "projects.ini"),
    ):
        """Runs the script with a temporary configuration and stand-in helpers.

        Args:
          arguments (list[str]): command line arguments.
          build_helper_object (Optional[_TestBuildHelper]): build helper.
          downloads (Optional[bool]): True if downloads succeed.
          configuration_files (Optional[list[str]]): configuration files to
              create.

        Returns:
          tuple[int, str, list[str]]: exit code, output and downloaded projects.
        """
        downloaded = []
        data = {
            "presets.ini": self._PRESETS_INI,
            "projects.ini": self._PROJECTS_INI,
        }

        class TestProjectBuilder(build.ProjectBuilder):
            """Project builder that does not download."""

            def Download(self, project_definition):
                """Records a download.

                Args:
                  project_definition (ProjectDefinition): project definition.

                Returns:
                  bool: True if the download was successful.
                """
                downloaded.append(project_definition.name)
                self._source_helpers[project_definition.name] = _TestSourceHelper(
                    project_name=project_definition.name,
                    source_directory_path="source",
                )
                return downloads

        factory_module = _CreateFactoryModule(build_helper_object or _TestBuildHelper())

        with test_lib.TempWorkingDirectory() as temp_directory:
            for filename in configuration_files:
                test_lib.CreateTestFile(
                    os.path.join("l2tdevtools", "data", filename), data[filename]
                )

            os.mkdir("work")
            os.chdir("work")

            script_path = os.path.join(
                temp_directory, "l2tdevtools", "tools", "build.py"
            )
            with test_lib.ReplaceAttribute(build, "__file__", script_path):
                with test_lib.ReplaceAttribute(
                    build, "ProjectBuilder", TestProjectBuilder
                ):
                    with test_lib.ReplaceAttribute(
                        build, "build_helper", factory_module
                    ):
                        exit_code, output = test_lib.RunMain(build, arguments)

        return exit_code, output, downloaded

    def testMain(self):
        """Tests the Main function."""
        build_helper_object = _TestBuildHelper()
        exit_code, output, downloaded = self._Run(
            ["dpkg", "--projects", "good"],
            build_helper_object=build_helper_object,
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, "")
        self.assertEqual(downloaded, ["good"])
        self.assertEqual(build_helper_object.calls, ["Clean", "Build None"])

        with self.assertLogs(level=logging.INFO):
            exit_code, _, downloaded = self._Run(
                [
                    "download",
                    "--projects",
                    "off",
                    "--downloads-directory",
                    "downloads",
                ]
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(downloaded, ["off"])

    def testMainDisabledProjects(self):
        """Tests the Main function with disabled projects."""
        # Disabled projects of a preset are skipped.
        exit_code, output, downloaded = self._Run(["download", "--preset", "preset"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, "")
        self.assertEqual(downloaded, ["good"])

        # A disabled project that is specified manually is built.
        with self.assertLogs(level=logging.INFO) as logs:
            exit_code, _, downloaded = self._Run(["download", "--projects", "off"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(downloaded, ["off"])
        self.assertIn("Ignoring disabled status for: off", logs.output[0])

    def testMainBuildsDirectory(self):
        """Tests the Main function with a builds directory that does not exist."""

        class TestBuildHelper(_TestBuildHelper):
            """Build helper that records the working directory and distribution."""

            def Build(self, source_helper_object):
                """Builds.

                Args:
                  source_helper_object (SourceHelper): source helper.

                Returns:
                  bool: fixed result.
                """
                self.calls.append(os.path.basename(os.getcwd()))
                return super().Build(source_helper_object)

        build_helper_object = TestBuildHelper()
        exit_code, _, _ = self._Run(
            [
                "dpkg-source",
                "--projects",
                "good",
                "--builds-directory",
                "builds",
                "--downloads-directory",
                "downloads",
                "--distributions",
                "noble",
            ],
            build_helper_object=build_helper_object,
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(build_helper_object.calls, ["Clean", "builds", "Build noble"])

    def testMainFailures(self):
        """Tests the Main function with failing steps."""
        build_helper_object = _TestBuildHelper()
        exit_code, output, _ = self._Run(
            ["dpkg", "--projects", "good,bogus"],
            build_helper_object=build_helper_object,
            downloads=False,
        )
        self.assertEqual(exit_code, 1)
        self.assertEqual(build_helper_object.calls, [])
        self.assertIn("Undefined projects:\n\tbogus\n", output)
        self.assertIn("Failed downloading:\n\tgood\n", output)

        build_helper_object = _TestBuildHelper(
            configuration_result=False, missing_packages=["package"]
        )
        exit_code, output, _ = self._Run(
            ["dpkg", "--projects", "good"], build_helper_object=build_helper_object
        )
        self.assertEqual(exit_code, 1)
        self.assertIn("Unable to build: good missing build dependencies: ", output)
        self.assertIn("Projects with configuration errors:\n\tgood\n", output)
        self.assertIn("Missing build dependencies:\n\tpackage\n", output)
        self.assertEqual(build_helper_object.calls, [])

        with self.assertLogs(level=logging.WARNING):
            exit_code, output, _ = self._Run(
                ["dpkg", "--projects", "good"],
                build_helper_object=_TestBuildHelper(build_result=False),
            )

        self.assertEqual(exit_code, 1)
        self.assertIn("Failed building:\n\tgood\n", output)

    def testMainUnsupportedArguments(self):
        """Tests the Main function with unsupported arguments."""
        for arguments, configuration_files, expected_message in (
            (["dpkg"], [], "Please define a preset or projects to build."),
            (["dpkg", "--preset", "preset"], ["projects.ini"], "presets.ini"),
            (["dpkg", "--projects", "good"], [], "projects.ini"),
            (
                ["dpkg", "--preset", "bogus"],
                ["presets.ini", "projects.ini"],
                "Undefined preset: bogus",
            ),
            (
                [
                    "dpkg",
                    "--projects",
                    "good",
                    "--builds-directory",
                    os.path.join("..", "l2tdevtools", "builds"),
                ],
                ["projects.ini"],
                "Builds directory cannot be within l2tdevtools",
            ),
        ):
            exit_code, output, downloaded = self._Run(
                arguments, configuration_files=configuration_files
            )

            self.assertEqual(exit_code, 1)
            self.assertIn(expected_message, output)
            self.assertEqual(downloaded, [])

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                test_lib.RunMain(build, ["bogus"])

    def testRunScript(self):
        """Tests running the script as a program."""
        exit_code, output = test_lib.RunScript("build.py", ["dpkg"])

        self.assertEqual(exit_code, 1)
        self.assertIn("Please define a preset or projects to build.", output)


if __name__ == "__main__":
    unittest.main()
