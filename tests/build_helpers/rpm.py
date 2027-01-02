#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import logging
import os
import unittest

from l2tdevtools import projects
from l2tdevtools.build_helpers import rpm

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib

_PYPROJECT_TOML = """\
[project]
name = "test"
version = "1.0"
description = "Test project"
license = "Apache-2.0"
maintainers = [{ name = "Test", email = "test@example.com" }]

[project.urls]
Homepage = "https://example.com"
"""


def _CreateBuildHelper(build_helper_class, rpmbuild_path="rpmbuild", **attributes):
    """Creates a build helper that uses a rpmbuild directory for testing.

    Args:
      build_helper_class (type): build helper class.
      rpmbuild_path (Optional[str]): path of the rpmbuild directory, where a
          relative path is resolved against the current working directory.
      attributes (dict[str, object]): attributes of the project definition.

    Returns:
      BaseRPMBuildHelper: build helper.
    """
    # pylint: disable=protected-access
    project_definition = projects.ProjectDefinition("test")
    project_definition.build_dependencies = []
    project_definition.rpm_dependencies = []
    for name, value in attributes.items():
        setattr(project_definition, name, value)

    with test_lib.ReplaceAttribute(rpm, "platform", build_test_lib.TestPlatform()):
        build_helper = build_helper_class(
            project_definition, test_lib.L2TDEVTOOLS_PATH, {}
        )

    rpmbuild_path = os.path.abspath(rpmbuild_path)
    build_helper.rpmbuild_path = rpmbuild_path
    build_helper._rpmbuild_rpms_path = os.path.join(rpmbuild_path, "RPMS")
    build_helper._rpmbuild_sources_path = os.path.join(rpmbuild_path, "SOURCES")
    build_helper._rpmbuild_specs_path = os.path.join(rpmbuild_path, "SPECS")
    build_helper._rpmbuild_srpms_path = os.path.join(rpmbuild_path, "SRPMS")

    return build_helper


class BaseRPMBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the shared functionality of the rpm build helpers."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        project_definition = projects.ProjectDefinition("test")
        test_platform = build_test_lib.TestPlatform(machine="aarch64")
        with test_lib.ReplaceAttribute(rpm, "platform", test_platform):
            build_helper = rpm.BaseRPMBuildHelper(
                project_definition, test_lib.L2TDEVTOOLS_PATH, {}
            )

        self.assertEqual(build_helper.architecture, "aarch64")
        self.assertEqual(os.path.basename(build_helper.rpmbuild_path), "rpmbuild")

    def testBuildFromSpecFile(self):
        """Tests the _BuildFromSpecFile function."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            os.mkdir("rpmbuild")
            build_helper = _CreateBuildHelper(rpm.BaseRPMBuildHelper)
            working_directories = []
            test_subprocess = build_test_lib.TestSubprocess(
                side_effect=lambda _: working_directories.append(os.getcwd())
            )

            with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
                self.assertTrue(build_helper._BuildFromSpecFile("test.spec"))

            spec_path = os.path.join("SPECS", "test.spec")
            self.assertEqual(
                test_subprocess.commands,
                # typos:ignore
                [f"rpmbuild -ba {spec_path:s} > build.log 2>&1"],
            )
            self.assertEqual(working_directories, [build_helper.rpmbuild_path])
            self.assertEqual(os.getcwd(), temp_directory)

            test_subprocess = build_test_lib.TestSubprocess(exit_codes={"rpmbuild": 1})
            with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
                with self.assertLogs(level=logging.ERROR):
                    self.assertFalse(build_helper._BuildFromSpecFile("test.spec"))

            self.assertEqual(os.getcwd(), temp_directory)

    def testBuildFromSourcePackage(self):
        """Tests the _BuildFromSourcePackage function."""
        build_helper = _CreateBuildHelper(rpm.BaseRPMBuildHelper)

        test_subprocess = build_test_lib.TestSubprocess()
        with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
            self.assertTrue(build_helper._BuildFromSourcePackage("test.tar.gz"))

        self.assertEqual(
            test_subprocess.commands, ["rpmbuild -ta test.tar.gz > build.log 2>&1"]
        )

        test_subprocess = build_test_lib.TestSubprocess(exit_codes={"rpmbuild": 1})
        with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
            with self.assertLogs(level=logging.ERROR):
                self.assertFalse(
                    build_helper._BuildFromSourcePackage("test.tar.gz", "-tb")
                )

    def testCheckBuildDependencies(self):
        """Tests the _CheckIsInstalled and CheckBuildDependencies functions."""
        build_helper = _CreateBuildHelper(
            rpm.BaseRPMBuildHelper, build_dependencies=["zlib", "other", "bzip2"]
        )
        test_subprocess = build_test_lib.TestSubprocess(
            exit_codes={" git ": 1, " zlib-ng-devel ": 1, " other ": 1}
        )

        with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
            missing_packages = build_helper.CheckBuildDependencies()

        self.assertEqual(missing_packages, ["git", "zlib-ng-devel", "other"])
        self.assertIn("rpm -qi bzip2-devel >/dev/null 2>&1", test_subprocess.commands)

    def testCopySourcePackageToRPMBuildSources(self):
        """Tests the _CopySourcePackageToRPMBuildSources function."""
        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.BaseRPMBuildHelper)
            copy_path = os.path.join("rpmbuild", "SOURCES", "test.tar.gz")

            test_lib.CreateTestFile("test.tar.gz", "first")
            build_helper._CopySourcePackageToRPMBuildSources("test.tar.gz")
            self.assertEqual(test_lib.ReadTestFile(copy_path), "first")
            self.assertTrue(os.path.isdir(os.path.join("rpmbuild", "SPECS")))

            # An existing copy is not overwritten.
            test_lib.CreateTestFile("test.tar.gz", "second")
            build_helper._CopySourcePackageToRPMBuildSources("test.tar.gz")
            self.assertEqual(test_lib.ReadTestFile(copy_path), "first")

            build_helper._CopySourceFile("test.tar.gz")
            self.assertEqual(test_lib.ReadTestFile(copy_path), "second")

    def testCreateSpecFile(self):
        """Tests the _CreateSpecFile function."""
        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.BaseRPMBuildHelper)
            build_helper._CreateRPMbuildDirectories()
            build_helper._CreateRPMbuildDirectories()
            build_helper._CreateSpecFile("test", "data")

            path = os.path.join("rpmbuild", "SPECS", "test.spec")
            self.assertEqual(test_lib.ReadTestFile(path), "data")

    def testGetFilenameSafeProjectInformation(self):
        """Tests the _GetFilenameSafeProjectInformation function."""
        build_helper = _CreateBuildHelper(rpm.BaseRPMBuildHelper)

        for project_version, expected_version in (
            ("1!2.0", "2.0"),
            ("2.0", "2.0"),
            (None, None),
        ):
            source_helper = build_test_lib.TestSourcePackageHelper(
                project_version=project_version
            )
            result = build_helper._GetFilenameSafeProjectInformation(source_helper)
            self.assertEqual(result, ("test", expected_version))

    def testMoveFilesToCurrentDirectory(self):
        """Tests the _MoveFilesToCurrentDirectory function."""
        build_helper = _CreateBuildHelper(rpm.BaseRPMBuildHelper)

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("test.rpm", "old")
            test_lib.CreateTestFile(os.path.join("source", "test.rpm"), "new")

            build_helper._MoveFilesToCurrentDirectory(os.path.join("source", "*.rpm"))

            self.assertEqual(test_lib.ReadTestFile("test.rpm"), "new")
            self.assertEqual(os.listdir("source"), [])


class RPMBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build RPM packages (.rpm)."""

    # pylint: disable=protected-access

    def testRemoveBuildDirectory(self):
        """Tests the _RemoveBuildDirectory function."""

        class TestShutil:
            """Stand-in for the shutil module that fails to remove."""

            def rmtree(self, path):  # pylint: disable=invalid-name
                """Fails to remove a directory.

                Args:
                  path (str): path.

                Raises:
                  OSError: always.
                """
                raise OSError(path)

        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.RPMBuildHelper)
            directory = os.path.join("rpmbuild", "BUILD", "test-1.0")
            os.makedirs(directory)

            with test_lib.ReplaceAttribute(rpm, "shutil", TestShutil()):
                with self.assertLogs(level=logging.WARNING):
                    build_helper._RemoveBuildDirectory("test", "1.0")

            self.assertTrue(os.path.exists(directory))

            build_helper._RemoveBuildDirectory("test", "1.0")
            self.assertFalse(os.path.exists(directory))

    def testRemoveOlderRPMs(self):
        """Tests the _RemoveOlderRPMs and CheckBuildRequired functions."""
        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.RPMBuildHelper)
            source_helper = build_test_lib.TestSourcePackageHelper(
                project_version="2.0"
            )
            self.assertTrue(build_helper.CheckBuildRequired(source_helper))

            rpms_path = os.path.join("rpmbuild", "RPMS", "x86_64")
            test_lib.CreateTestFiles(
                [
                    "test-1.0-1.x86_64.rpm",
                    "test-2.0-1.x86_64.rpm",
                    "rpmbuild/RPMS/x86_64/test-1.0-1.x86_64.rpm",
                    "rpmbuild/RPMS/x86_64/test-2.0-1.x86_64.rpm",
                ]
            )
            self.assertFalse(build_helper.CheckBuildRequired(source_helper))

            build_helper._RemoveOlderRPMs("test", "2.0")

            self.assertEqual(
                sorted(os.listdir(".")), ["rpmbuild", "test-2.0-1.x86_64.rpm"]
            )
            self.assertEqual(os.listdir(rpms_path), ["test-2.0-1.x86_64.rpm"])


class ConfigureMakeRPMBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the configure and make helper to build RPM packages (.rpm)."""

    def testBuild(self):
        """Tests the Build function."""
        source_helper = build_test_lib.TestSourcePackageHelper(
            source_package_path="test-beta-1.0.tar.gz"
        )

        for exit_code in (0, 1):
            with test_lib.TempWorkingDirectory():
                build_helper = _CreateBuildHelper(
                    rpm.ConfigureMakeRPMBuildHelper, rpm_name="other"
                )
                test_lib.CreateTestFiles(
                    [
                        "test-beta-1.0.tar.gz",
                        "rpmbuild/RPMS/x86_64/other-devel-1.0-1.x86_64.rpm",
                        "rpmbuild/BUILD/test-1.0/file",
                    ]
                )
                test_subprocess = build_test_lib.TestSubprocess(
                    exit_codes={"rpmbuild": exit_code}
                )
                with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
                    result = build_helper.Build(source_helper)

                self.assertEqual(result, exit_code == 0)
                self.assertEqual(
                    test_subprocess.commands,
                    ["rpmbuild -tb test-1.0.tar.gz > build.log 2>&1"],
                )
                self.assertTrue(os.path.exists("test-1.0.tar.gz"))
                self.assertEqual(
                    os.path.exists("other-devel-1.0-1.x86_64.rpm"), exit_code == 0
                )
                self.assertEqual(
                    os.path.exists(os.path.join("rpmbuild", "BUILD", "test-1.0")),
                    exit_code != 0,
                )

        build_helper = _CreateBuildHelper(rpm.ConfigureMakeRPMBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper(source_package_path=None)
        self.assertFalse(build_helper.Build(source_helper))

    def testClean(self):
        """Tests the Clean function."""
        source_helper = build_test_lib.TestSourcePackageHelper(project_version="2.0")

        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(
                rpm.ConfigureMakeRPMBuildHelper, setup_name="setup"
            )
            test_lib.CreateTestFiles(
                [
                    "test-1.0.tar.gz",
                    "test-2.0.tar.gz",
                    "test-1.0-1.x86_64.rpm",
                    "test-1.0/file",
                    "rpmbuild/BUILD/setup-1.0/file",
                    "rpmbuild/BUILD/setup-2.0/file",
                ]
            )
            build_helper.Clean(source_helper)

            self.assertEqual(sorted(os.listdir(".")), ["rpmbuild", "test-2.0.tar.gz"])
            self.assertNotIn("setup-1.0", os.listdir(os.path.join("rpmbuild", "BUILD")))


class PyprojectRPMBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the pyproject helper to build RPM packages (.rpm)."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        build_helper = _CreateBuildHelper(rpm.PyprojectRPMBuildHelper)
        self.assertEqual(build_helper.architecture, "noarch")

        build_helper = _CreateBuildHelper(
            rpm.PyprojectRPMBuildHelper, architecture_dependent=True
        )
        self.assertEqual(build_helper.architecture, "x86_64")

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testGenerateSpecFile(self):
        """Tests the _GenerateSpecFile function."""
        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.PyprojectRPMBuildHelper)
            build_helper._CreateRPMbuildDirectories()
            test_lib.CreateTestFile(
                os.path.join("source", "pyproject.toml"), _PYPROJECT_TOML
            )
            source_helper = build_test_lib.TestSourcePackageHelper(
                source_directory_path="source"
            )
            arguments = ["python-test", "1.0", "test-1.0.tar.gz", source_helper]

            path = build_helper._GenerateSpecFile(*arguments)

            self.assertEqual(
                path, os.path.join(build_helper.rpmbuild_path, "SPECS", "test.spec")
            )
            self.assertTrue(
                test_lib.ReadTestFile(path).startswith("Name: test\nVersion: 1.0\n")
            )

            # A source directory without the required metadata.
            os.remove(os.path.join("source", "pyproject.toml"))
            with self.assertLogs(level=logging.WARNING):
                self.assertIsNone(build_helper._GenerateSpecFile(*arguments))

            arguments[3] = build_test_lib.TestSourcePackageHelper(
                source_directory_path=None
            )
            self.assertIsNone(build_helper._GenerateSpecFile(*arguments))

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testBuild(self):
        """Tests the Build function."""
        source_helper = build_test_lib.TestSourcePackageHelper(
            project_name="python-test", source_directory_path="source"
        )
        rpm_filenames = [
            "python3-test-1.0-1.noarch.rpm",
            "test-data-1.0-1.noarch.rpm",
        ]

        for exit_code in (0, 1):
            with test_lib.TempWorkingDirectory():
                build_helper = _CreateBuildHelper(rpm.PyprojectRPMBuildHelper)
                test_lib.CreateTestFile("test-1.0.tar.gz")
                test_lib.CreateTestFile(
                    os.path.join("source", "pyproject.toml"), _PYPROJECT_TOML
                )
                test_lib.CreateTestFiles(
                    [f"rpmbuild/RPMS/noarch/{filename:s}" for filename in rpm_filenames]
                )
                test_lib.CreateTestFiles(["rpmbuild/BUILD/python-test-1.0/file"])

                test_subprocess = build_test_lib.TestSubprocess(
                    exit_codes={"rpmbuild": exit_code}
                )
                with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
                    result = build_helper.Build(source_helper)

                self.assertEqual(result, exit_code == 0)
                self.assertTrue(test_subprocess.commands[0].startswith("rpmbuild -bb"))
                self.assertEqual(
                    sorted(name for name in os.listdir(".") if name.endswith(".rpm")),
                    rpm_filenames if exit_code == 0 else [],
                )
                self.assertEqual(
                    os.path.exists(
                        os.path.join("rpmbuild", "BUILD", "python-test-1.0")
                    ),
                    exit_code != 0,
                )

        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.PyprojectRPMBuildHelper)
            test_lib.CreateTestFile("test-1.0.tar.gz")
            os.mkdir("source")
            with self.assertLogs(level=logging.ERROR):
                self.assertFalse(build_helper.Build(source_helper))

        source_helper = build_test_lib.TestSourcePackageHelper(source_package_path=None)
        self.assertFalse(build_helper.Build(source_helper))

    def testClean(self):
        """Tests the Clean function."""
        source_helper = build_test_lib.TestSourcePackageHelper(project_version="2.0")

        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.PyprojectRPMBuildHelper)
            test_lib.CreateTestFiles(
                [
                    "build/file",
                    "dist/file",
                    "test-1.0.tar.gz",
                    "test-2.0.tar.gz",
                    "test-1.0-1.noarch.rpm",
                    "test-1.0/file",
                    "rpmbuild/BUILD/test-1.0/file",
                ]
            )
            build_helper.Clean(source_helper)

            self.assertEqual(sorted(os.listdir(".")), ["rpmbuild", "test-2.0.tar.gz"])
            self.assertEqual(os.listdir(os.path.join("rpmbuild", "BUILD")), [])


class SRPMBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build source RPM packages (.src.rpm)."""

    # pylint: disable=protected-access

    def testMoveRPMs(self):
        """Tests the _MoveRPMs function."""
        for srpm_name in (None, "python-test", "python2-test", "python3-test"):
            with test_lib.TempWorkingDirectory():
                build_helper = _CreateBuildHelper(
                    rpm.SRPMBuildHelper, srpm_name=srpm_name
                )
                test_lib.CreateTestFiles(["rpmbuild/SRPMS/test-1.0-1.src.rpm"])

                build_helper._MoveRPMs("test", "1.0")

                self.assertTrue(os.path.exists("test-1.0-1.src.rpm"))

    def testClean(self):
        """Tests the Clean and CheckBuildRequired functions."""
        source_helper = build_test_lib.TestSourcePackageHelper(project_version="2.0")

        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.SRPMBuildHelper)
            self.assertTrue(build_helper.CheckBuildRequired(source_helper))

            test_lib.CreateTestFiles(
                [
                    "test-1.0.tar.gz",
                    "test-1.0/file",
                    "test-1.0-1.src.rpm",
                    "test-2.0-1.src.rpm",
                    "rpmbuild/SRPMS/test-1.0-1.src.rpm",
                    "rpmbuild/SRPMS/test-2.0-1.src.rpm",
                ]
            )
            self.assertFalse(build_helper.CheckBuildRequired(source_helper))

            build_helper.Clean(source_helper)

            self.assertEqual(
                sorted(os.listdir(".")), ["rpmbuild", "test-2.0-1.src.rpm"]
            )
            self.assertNotIn(
                "test-1.0-1.src.rpm", os.listdir(os.path.join("rpmbuild", "SRPMS"))
            )


class ConfigureMakeSRPMBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the configure and make helper to build source RPM packages."""

    def testBuild(self):
        """Tests the Build function."""
        source_helper = build_test_lib.TestSourcePackageHelper(
            source_package_path="test-beta-1.0.tar.gz"
        )

        for exit_code in (0, 1):
            with test_lib.TempWorkingDirectory():
                build_helper = _CreateBuildHelper(rpm.ConfigureMakeSRPMBuildHelper)
                test_lib.CreateTestFiles(
                    ["test-beta-1.0.tar.gz", "rpmbuild/SRPMS/test-1.0-1.src.rpm"]
                )
                test_subprocess = build_test_lib.TestSubprocess(
                    exit_codes={"rpmbuild": exit_code}
                )
                with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
                    result = build_helper.Build(source_helper)

                self.assertEqual(result, exit_code == 0)
                self.assertEqual(
                    test_subprocess.commands,
                    ["rpmbuild -ts test-1.0.tar.gz > build.log 2>&1"],
                )
                self.assertTrue(os.path.exists("test-1.0.tar.gz"))
                self.assertEqual(os.path.exists("test-1.0-1.src.rpm"), exit_code == 0)

        source_helper = build_test_lib.TestSourcePackageHelper(source_package_path=None)
        self.assertFalse(build_helper.Build(source_helper))


class PyprojectSRPMBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the pyproject helper to build source RPM packages."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        build_helper = _CreateBuildHelper(rpm.PyprojectSRPMBuildHelper)
        self.assertEqual(build_helper.architecture, "noarch")

        build_helper = _CreateBuildHelper(
            rpm.PyprojectSRPMBuildHelper, architecture_dependent=True
        )
        self.assertEqual(build_helper.architecture, "x86_64")

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testBuild(self):
        """Tests the Build and _GenerateSpecFile functions."""
        source_helper = build_test_lib.TestSourcePackageHelper(
            project_name="python-test", source_directory_path="source"
        )

        for exit_code in (0, 1):
            with test_lib.TempWorkingDirectory():
                build_helper = _CreateBuildHelper(rpm.PyprojectSRPMBuildHelper)
                test_lib.CreateTestFile("test-1.0.tar.gz")
                test_lib.CreateTestFile(
                    os.path.join("source", "pyproject.toml"), _PYPROJECT_TOML
                )
                test_lib.CreateTestFiles(["rpmbuild/SRPMS/test-1.0-1.src.rpm"])
                build_helper._project_definition.srpm_name = "test"

                test_subprocess = build_test_lib.TestSubprocess(
                    exit_codes={"rpmbuild": exit_code}
                )
                with test_lib.ReplaceAttribute(rpm, "subprocess", test_subprocess):
                    result = build_helper.Build(source_helper)

                self.assertEqual(result, exit_code == 0)
                self.assertTrue(test_subprocess.commands[0].startswith("rpmbuild -bs"))
                self.assertTrue(
                    os.path.exists(os.path.join("rpmbuild", "SPECS", "test.spec"))
                )
                self.assertEqual(os.path.exists("test-1.0-1.src.rpm"), exit_code == 0)

        # A source directory without the required metadata.
        with test_lib.TempWorkingDirectory():
            build_helper = _CreateBuildHelper(rpm.PyprojectSRPMBuildHelper)
            test_lib.CreateTestFile("test-1.0.tar.gz")
            os.mkdir("source")
            with self.assertLogs(level=logging.ERROR):
                self.assertFalse(build_helper.Build(source_helper))

        source_helper_without_directory = build_test_lib.TestSourcePackageHelper(
            source_directory_path=None
        )
        self.assertIsNone(
            build_helper._GenerateSpecFile(
                "test", "1.0", "test-1.0.tar.gz", source_helper_without_directory
            )
        )

        source_helper = build_test_lib.TestSourcePackageHelper(source_package_path=None)
        self.assertFalse(build_helper.Build(source_helper))


if __name__ == "__main__":
    unittest.main()
