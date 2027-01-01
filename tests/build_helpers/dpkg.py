#!/usr/bin/env python3
"""Tests for the helper for building projects from source."""

import logging
import os
import sys
import tarfile
import unittest
import zipfile

from l2tdevtools import dpkg_files
from l2tdevtools import projects
from l2tdevtools.build_helpers import dpkg
from l2tdevtools.lib import definitions

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


def _CreateProjectDefinition(name="test", **attributes):
    """Creates a project definition for testing.

    Args:
      name (Optional[str]): name of the project.
      attributes (dict[str, object]): attributes of the project definition.

    Returns:
      ProjectDefinition: project definition.
    """
    project_definition = projects.ProjectDefinition(name)
    project_definition.build_dependencies = []
    project_definition.build_system = "setuptools"
    project_definition.dpkg_build_dependencies = []
    project_definition.dpkg_dependencies = []
    project_definition.dpkg_template_additional = []
    for attribute_name, value in attributes.items():
        setattr(project_definition, attribute_name, value)

    return project_definition


def _CreateBuildHelper(build_helper_class, **attributes):
    """Creates a build helper for testing.

    Args:
      build_helper_class (type): build helper class.
      attributes (dict[str, object]): attributes of the project definition.

    Returns:
      DPKGBuildHelper: build helper.
    """
    with test_lib.ReplaceAttribute(dpkg, "platform", build_test_lib.TestPlatform()):
        return build_helper_class(
            _CreateProjectDefinition(**attributes), test_lib.L2TDEVTOOLS_PATH, {}
        )


class DPKGBuildHelperTest(test_lib.BaseTestCase):
    """Tests for the helper to build dpkg packages (.deb)."""

    # pylint: disable=protected-access

    def testBuildPrepareAndFinalize(self):
        """Tests the _BuildPrepare and _BuildFinalize functions."""
        build_helper = _CreateBuildHelper(dpkg.PybuildSourceDPKGBuildHelper)
        arguments = ["source", "test", "1.0", "ppa1", "noble", "source"]

        with test_lib.TempWorkingDirectory():
            for method, script in (
                (build_helper._BuildPrepare, "prep-dpkg-source.sh"),
                (build_helper._BuildFinalize, "post-dpkg-source.sh"),
            ):
                test_subprocess = build_test_lib.TestSubprocess()
                with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
                    self.assertTrue(method(*arguments))

                self.assertEqual(test_subprocess.commands, [])

                test_lib.CreateTestFiles([script])
                expected_command = (
                    f"(cd source && sh ../{script:s} test 1.0 ppa1 noble source)"
                )
                test_subprocess = build_test_lib.TestSubprocess()
                with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
                    self.assertTrue(method(*arguments))

                self.assertEqual(test_subprocess.commands, [expected_command])

                test_subprocess = build_test_lib.TestSubprocess(exit_codes={script: 1})
                with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
                    with self.assertLogs(level=logging.ERROR):
                        self.assertFalse(method(*arguments))

    def testCheckIsInstalled(self):
        """Tests the _CheckIsInstalled function."""
        build_helper = _CreateBuildHelper(dpkg.DPKGBuildHelper)
        test_subprocess = build_test_lib.TestSubprocess(exit_codes={"missing": 1})

        with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
            self.assertTrue(build_helper._CheckIsInstalled("present"))
            self.assertFalse(build_helper._CheckIsInstalled("missing"))

        self.assertEqual(
            test_subprocess.commands[0], "dpkg-query -s present >/dev/null 2>&1"
        )

    def testCreateOriginalSourcePackage(self):
        """Tests the _CreateOriginalSourcePackage function."""
        build_helper = _CreateBuildHelper(dpkg.DPKGBuildHelper)

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("test-1.0.tar.gz", "first")
            build_helper._CreateOriginalSourcePackage("test-1.0.tar.gz", "test", "1.0")
            self.assertEqual(test_lib.ReadTestFile("test_1.0.orig.tar.gz"), "first")

            # An existing original source package is not overwritten.
            test_lib.CreateTestFile("test-1.0.tar.gz", "second")
            build_helper._CreateOriginalSourcePackage("test-1.0.tar.gz", "test", "1.0")
            self.assertEqual(test_lib.ReadTestFile("test_1.0.orig.tar.gz"), "first")

        build_helper = _CreateBuildHelper(
            dpkg.DPKGBuildHelper, dpkg_source_name="other"
        )
        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("test-1.0.tar.gz", "first")
            build_helper._CreateOriginalSourcePackage("test-1.0.tar.gz", "test", "1.0")
            self.assertEqual(
                sorted(os.listdir(".")), ["other_1.0.orig.tar.gz", "test-1.0.tar.gz"]
            )

    @unittest.skipUnless(hasattr(os, "getuid"), "requires os.getuid")
    def testCreateOriginalSourcePackageFromZip(self):
        """Tests the _CreateOriginalSourcePackageFromZip function."""
        build_helper = _CreateBuildHelper(dpkg.DPKGBuildHelper)

        with test_lib.TempWorkingDirectory():
            with zipfile.ZipFile("test-1.0.zip", "w") as zip_file:
                for filename, data in (("test-1.0/", b""), ("test-1.0/a", b"data")):
                    zip_info = zipfile.ZipInfo(filename, (1980, 1, 2, 0, 0, 10))
                    zip_file.writestr(zip_info, data)

            build_helper._CreateOriginalSourcePackage("test-1.0.zip", "test", "1.0")

            with tarfile.open("test_1.0.orig.tar.gz", "r:gz") as tar_file:
                members = tar_file.getmembers()
                self.assertEqual(
                    [member.name.rstrip("/") for member in members],
                    ["test-1.0", "test-1.0/a"],
                )
                self.assertEqual([member.mode for member in members], [0o755, 0o644])
                self.assertEqual(
                    [member.mtime for member in members], [315619210, 315619210]
                )
                self.assertEqual(tar_file.extractfile(members[1]).read(), b"data")

    def testCreatePackagingFiles(self):
        """Tests the _CreatePackagingFiles function."""
        build_helper = _CreateBuildHelper(dpkg.DPKGBuildHelper)

        for dpkg_directory in ("dpkg", os.path.join("config", "dpkg")):
            with test_lib.TempWorkingDirectory():
                test_lib.CreateTestFile(os.path.join("source", "debian", "old"))
                test_lib.CreateTestFile(
                    os.path.join("source", dpkg_directory, "control")
                )

                self.assertTrue(build_helper._CreatePackagingFiles("source", "1.0"))
                self.assertEqual(
                    os.listdir(os.path.join("source", "debian")), ["control"]
                )

        # Without a dpkg directory the files are generated.
        build_helper = _CreateBuildHelper(
            dpkg.DPKGBuildHelper, homepage_url="url", maintainer="maintainer"
        )
        with test_lib.TempWorkingDirectory() as temp_directory:
            os.mkdir("source")
            with self.assertLogs(level=logging.WARNING):
                self.assertTrue(build_helper._CreatePackagingFiles("source", "1.0"))

            self.assertEqual(os.getcwd(), temp_directory)
            control = test_lib.ReadTestFile(os.path.join("source", "debian", "control"))
            self.assertTrue(control.startswith("Source: test\n"))

        # A dpkg path that is a file instead of a directory is an error.
        with test_lib.TempWorkingDirectory():
            os.mkdir("source")
            with test_lib.ReplaceAttribute(
                dpkg_files.DPKGBuildFilesGenerator,
                "GenerateFiles",
                lambda _self, _path: None,
            ):
                with self.assertLogs(level=logging.ERROR):
                    self.assertFalse(
                        build_helper._CreatePackagingFiles("source", "1.0")
                    )

    def testGetBuildHostDistribution(self):
        """Tests the _GetBuildHostDistribution function."""

        class TestBuildHelper(dpkg.DPKGBuildHelper):
            """DPKG build helper with a fixed build host."""

            codename = None
            output = None

            def _ReadLSBReleaseConfigurationFile(self, path):
                """Retrieves fixed values.

                Args:
                  path (str): path of the configuration file.

                Returns:
                  dict[str, str]: fixed values.
                """
                return {"distrib_codename": self.codename}

            def _RunLSBReleaseCommand(self, option="-a"):
                """Retrieves fixed output.

                Args:
                  option (Optional[str]): option of the lsb_release command.

                Returns:
                  str: fixed output.
                """
                return self.output

        build_helper = _CreateBuildHelper(TestBuildHelper)
        for lsb_release_exists, codename, output, expected_result in (
            (True, "noble", "jammy\n", "noble"),
            (True, None, "jammy\n", "jammy"),
            (False, "noble", "jammy\n", "jammy"),
            (False, None, "\n", None),
            (False, None, None, None),
        ):
            build_helper.codename = codename
            build_helper.output = output
            test_os = build_test_lib.TestOS(
                existing_paths={"/etc/lsb-release": lsb_release_exists}
            )
            with test_lib.ReplaceAttribute(dpkg, "os", test_os):
                result = build_helper._GetBuildHostDistribution()

            self.assertEqual(result, expected_result)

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

    def testReadLSBReleaseConfigurationFileWithUnsupportedLines(self):
        """Tests _ReadLSBReleaseConfigurationFile with lines to ignore."""
        build_helper = _CreateBuildHelper(dpkg.DPKGBuildHelper)

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile(
                "lsb-release",
                b"# KEY=comment\n\xff=invalid\nno separator\nA = B=C\nD=\n",
            )
            values = build_helper._ReadLSBReleaseConfigurationFile("lsb-release")

        self.assertEqual(values, {"a": "b=c", "d": None})

    def testRemoveOlderDPKGPackages(self):
        """Tests the _RemoveOlderDPKGPackages function."""
        build_helper = _CreateBuildHelper(
            dpkg.ConfigureMakeDPKGBuildHelper, dpkg_source_name="source"
        )
        kept_files = ["source_2.0-1_amd64.deb", "test_1.0-1_amd64.deb"]
        old_files = ["source-tools_1.0-1_amd64.deb", "source_1.0-1.dsc"]

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles(kept_files + old_files)

            test_os = build_test_lib.TestOS(remove_error=PermissionError("denied"))
            with test_lib.ReplaceAttribute(dpkg, "os", test_os):
                with self.assertLogs(level=logging.INFO) as logs:
                    build_helper._RemoveOlderDPKGPackages("test", "2.0")

            self.assertTrue(any("Unable to remove" in line for line in logs.output))
            self.assertEqual(sorted(os.listdir(".")), sorted(kept_files + old_files))

            build_helper._RemoveOlderDPKGPackages("test", "2.0")
            self.assertEqual(sorted(os.listdir(".")), sorted(kept_files))

    def testRemoveOlderOriginalSourcePackage(self):
        """Tests the _RemoveOlderOriginalSourcePackage function."""
        build_helper = _CreateBuildHelper(
            dpkg.DPKGBuildHelper, dpkg_source_name="source"
        )
        filenames = ["source_1.0.orig.tar.gz", "source_2.0.orig.tar.gz"]

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles(filenames)

            test_os = build_test_lib.TestOS(remove_error=PermissionError("denied"))
            with test_lib.ReplaceAttribute(dpkg, "os", test_os):
                with self.assertLogs(level=logging.INFO) as logs:
                    build_helper._RemoveOlderOriginalSourcePackage(
                        "test", "2.0", version_suffix="ppa1", distribution="noble"
                    )

            self.assertTrue(any("Unable to remove" in line for line in logs.output))
            self.assertEqual(sorted(os.listdir(".")), filenames)

            build_helper._RemoveOlderOriginalSourcePackage("test", "2.0")
            self.assertEqual(os.listdir("."), ["source_2.0.orig.tar.gz"])

            # Packages with a version suffix and distribution.
            test_lib.CreateTestFiles(["source_1.0ppa1~noble.orig.tar.gz"])

            # The first glob also matches these files, hence skip it.
            test_glob = build_test_lib.TestGlob(excluded_pattern="_[0-9]*.orig")
            with test_lib.ReplaceAttribute(dpkg, "glob", test_glob):
                with test_lib.ReplaceAttribute(dpkg, "os", test_os):
                    with self.assertLogs(level=logging.INFO) as logs:
                        build_helper._RemoveOlderOriginalSourcePackage(
                            "test", "2.0", version_suffix="ppa1", distribution="noble"
                        )

                self.assertTrue(any("Unable to remove" in line for line in logs.output))

                build_helper._RemoveOlderOriginalSourcePackage(
                    "test", "2.0", version_suffix="ppa1", distribution="noble"
                )

            self.assertEqual(os.listdir("."), ["source_2.0.orig.tar.gz"])

    def testRemoveOlderSourceDPKGPackages(self):
        """Tests the _RemoveOlderSourceDPKGPackages function."""
        build_helper = _CreateBuildHelper(
            dpkg.PybuildSourceDPKGBuildHelper, dpkg_source_name="source"
        )
        build_helper.distribution = "noble"
        kept_files = ["source_2.0-1ppa1~noble_source.changes"]
        old_files = [
            "source_1.0-1ppa1~noble.dsc",
            "source_1.0-1ppa1~noble_source.changes",
        ]

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles(kept_files + old_files)

            test_os = build_test_lib.TestOS(remove_error=PermissionError("denied"))
            with test_lib.ReplaceAttribute(dpkg, "os", test_os):
                with self.assertLogs(level=logging.INFO) as logs:
                    build_helper._RemoveOlderSourceDPKGPackages("test", "2.0")

            self.assertEqual(
                len([line for line in logs.output if "Unable to remove" in line]), 2
            )

            build_helper._RemoveOlderSourceDPKGPackages("test", "2.0")
            self.assertEqual(os.listdir("."), kept_files)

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

    def testRunLSBReleaseCommandOutput(self):
        """Tests the output handling of the _RunLSBReleaseCommand function."""
        build_helper = _CreateBuildHelper(dpkg.DPKGBuildHelper)
        test_os = build_test_lib.TestOS(existing_paths={"/usr/bin/lsb_release": True})

        for output, exit_code, expected_result in (
            (b"noble\n", 0, "noble\n"),
            (b"noble\n", 1, None),
            (b"\xff", 0, None),
        ):
            test_subprocess = build_test_lib.TestSubprocess(
                exit_codes={"lsb_release": exit_code}, output=output
            )
            with test_lib.ReplaceAttribute(dpkg, "os", test_os):
                with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
                    result = build_helper._RunLSBReleaseCommand(option="-sc")

            self.assertEqual(result, expected_result)
            self.assertEqual(test_subprocess.commands, ["/usr/bin/lsb_release -sc"])

    def testCheckBuildDependencies(self):
        """Tests the CheckBuildDependencies function."""
        build_helper = _CreateBuildHelper(
            dpkg.DPKGBuildHelper,
            build_dependencies=["zlib", "other"],
            dpkg_build_dependencies=["other"],
        )
        test_subprocess = build_test_lib.TestSubprocess(
            exit_codes={" git ": 1, " zlib1g-dev ": 1}
        )

        with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
            missing_packages = build_helper.CheckBuildDependencies()

        self.assertEqual(missing_packages, ["git", "zlib1g-dev"])
        self.assertEqual(
            build_helper._project_definition.dpkg_build_dependencies,
            ["other", "zlib1g-dev"],
        )

    def testCheckProjectConfiguration(self):
        """Tests the CheckProjectConfiguration function."""
        build_helper = _CreateBuildHelper(
            dpkg.DPKGBuildHelper,
            build_dependencies=["zlib"],
            dpkg_build_dependencies=["zlib1g-dev"],
        )
        self.assertTrue(build_helper.CheckProjectConfiguration())

        build_helper = _CreateBuildHelper(
            dpkg.DPKGBuildHelper, build_dependencies=["zlib"]
        )
        with self.assertLogs(level=logging.WARNING) as logs:
            self.assertFalse(build_helper.CheckProjectConfiguration())

        self.assertIn("zlib1g-dev", logs.output[0])


class _DPKGBuildTestCase(test_lib.BaseTestCase):
    """Shared functionality of the dpkg build helper tests."""

    def _Build(self, build_helper, exit_codes=None, **source_attributes):
        """Runs Build in a temporary directory with a stand-in subprocess.

        Args:
          build_helper (DPKGBuildHelper): build helper.
          exit_codes (Optional[dict[str, int]]): exit codes of the commands.
          source_attributes (dict[str, str]): arguments of the source helper.

        Returns:
          tuple[bool, list[str]]: result of Build and the commands that were run.
        """
        source_helper = build_test_lib.TestSourcePackageHelper(**source_attributes)
        test_subprocess = build_test_lib.TestSubprocess(exit_codes=exit_codes)

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles(
                [
                    "test-1.0.tar.gz",
                    "prep-dpkg.sh",
                    "post-dpkg.sh",
                    "prep-dpkg-source.sh",
                    "post-dpkg-source.sh",
                    "test-1.0/dpkg/control",
                    "test-1.0/tmp/file",
                ]
            )
            with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
                result = build_helper.Build(source_helper)

            if result:
                self.assertFalse(os.path.exists(os.path.join("test-1.0", "tmp")))
                self.assertTrue(os.path.exists("test_1.0.orig.tar.gz"))

        return result, test_subprocess.commands

    def _TestBuildFailures(self, build_helper_class, failing_commands):
        """Tests that Build fails on missing input and failing commands.

        Args:
          build_helper_class (type): build helper class.
          failing_commands (list[str]): command substrings that should make the
              build fail.
        """
        build_helper = _CreateBuildHelper(build_helper_class)

        for attribute_name in ("source_package_path", "source_directory_path"):
            result, commands = self._Build(build_helper, **{attribute_name: None})
            self.assertFalse(result)
            self.assertEqual(commands, [])

        for failing_command in failing_commands:
            with self.assertLogs(level=logging.ERROR):
                result, commands = self._Build(
                    build_helper, exit_codes={failing_command: 1}
                )

            self.assertFalse(result)
            self.assertIn(failing_command, commands[-1])

        # Packaging files that cannot be created.
        class TestBuildHelper(build_helper_class):
            """Build helper that fails to create packaging files."""

            def _CreatePackagingFiles(self, *unused_args):
                """Fails to create packaging files.

                Returns:
                  bool: False to indicate the files were not created.
                """
                return False

        result, commands = self._Build(_CreateBuildHelper(TestBuildHelper))
        self.assertFalse(result)
        self.assertEqual(commands, [])


class ConfigureMakeDPKGBuildHelperTest(_DPKGBuildTestCase):
    """Tests for the helper to build dpkg packages (.deb)."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the architecture determined by the __init__ function."""
        for machine, expected_architecture in (
            ("i686", "i386"),
            ("x86_64", "amd64"),
            ("aarch64", "aarch64"),
        ):
            test_platform = build_test_lib.TestPlatform(machine=machine)
            with test_lib.ReplaceAttribute(dpkg, "platform", test_platform):
                build_helper = dpkg.ConfigureMakeDPKGBuildHelper(
                    _CreateProjectDefinition(), test_lib.L2TDEVTOOLS_PATH, {}
                )

            self.assertEqual(build_helper.architecture, expected_architecture)

    def testBuild(self):
        """Tests the Build function."""
        build_helper = _CreateBuildHelper(dpkg.ConfigureMakeDPKGBuildHelper)
        result, commands = self._Build(build_helper)

        self.assertTrue(result)
        self.assertEqual(len(commands), 3)
        self.assertIn("prep-dpkg.sh test 1.0", commands[0])
        self.assertTrue(
            commands[1].startswith("(cd test-1.0 && dpkg-buildpackage -uc -us")
        )
        self.assertIn("post-dpkg.sh test 1.0", commands[2])

        self._TestBuildFailures(
            dpkg.ConfigureMakeDPKGBuildHelper,
            ["prep-dpkg.sh", "dpkg-buildpackage", "post-dpkg.sh"],
        )

    def testCheckBuildRequired(self):
        """Tests the CheckBuildRequired function."""
        build_helper = _CreateBuildHelper(dpkg.ConfigureMakeDPKGBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper()

        with test_lib.TempWorkingDirectory():
            self.assertTrue(build_helper.CheckBuildRequired(source_helper))
            test_lib.CreateTestFiles(["test_1.0-1_amd64.deb"])
            self.assertFalse(build_helper.CheckBuildRequired(source_helper))

    def testClean(self):
        """Tests the Clean function."""
        build_helper = _CreateBuildHelper(dpkg.ConfigureMakeDPKGBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper(project_version="2.0")
        kept_files = [
            "test-2.0.tar.gz",
            "test_2.0-1_amd64.deb",
            "test_2.0.orig.tar.gz",
        ]

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles(kept_files)
            test_lib.CreateTestFiles(
                [
                    "test-1.0.tar.gz",
                    "test_1.0-1_amd64.deb",
                    "test_1.0.orig.tar.gz",
                    "test-1.0/file",
                ]
            )
            build_helper.Clean(source_helper)
            self.assertEqual(sorted(os.listdir(".")), kept_files)


class ConfigureMakeSourceDPKGBuildHelperTest(_DPKGBuildTestCase):
    """Tests for the helper to build source dpkg packages (.deb)."""

    def testBuild(self):
        """Tests the Build function."""
        build_helper = _CreateBuildHelper(dpkg.ConfigureMakeSourceDPKGBuildHelper)
        result, commands = self._Build(build_helper)

        distribution = definitions.DEFAULT_UBUNTU_DISTRIBUTION
        self.assertTrue(result)
        self.assertEqual(len(commands), 3)
        self.assertIn(f"test 1.0 ppa1 {distribution:s} source", commands[0])
        self.assertTrue(commands[1].startswith("(cd test-1.0 && debuild -S -sa"))

        self._TestBuildFailures(
            dpkg.ConfigureMakeSourceDPKGBuildHelper,
            ["prep-dpkg-source.sh", "debuild", "post-dpkg-source.sh"],
        )

    def testCheckBuildRequired(self):
        """Tests the CheckBuildRequired function."""
        build_helper = _CreateBuildHelper(dpkg.ConfigureMakeSourceDPKGBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper()
        distribution = definitions.DEFAULT_UBUNTU_DISTRIBUTION

        with test_lib.TempWorkingDirectory():
            self.assertTrue(build_helper.CheckBuildRequired(source_helper))
            test_lib.CreateTestFiles(
                [f"test_1.0-1ppa1~{distribution:s}_source.changes"]
            )
            self.assertFalse(build_helper.CheckBuildRequired(source_helper))

    def testClean(self):
        """Tests the Clean function."""
        build_helper = _CreateBuildHelper(dpkg.ConfigureMakeSourceDPKGBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper(project_version="2.0")
        distribution = definitions.DEFAULT_UBUNTU_DISTRIBUTION
        kept_files = ["test_2.0.orig.tar.gz"]

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles(kept_files)
            test_lib.CreateTestFiles(
                [
                    "test-1.0.tar.gz",
                    "test_1.0.orig.tar.gz",
                    f"test_1.0-1ppa1~{distribution:s}_source.changes",
                    "test-1.0/file",
                ]
            )
            build_helper.Clean(source_helper)
            self.assertEqual(os.listdir("."), kept_files)


class PybuildDPKGBuildHelperBaseTest(test_lib.BaseTestCase):
    """Tests for the shared functionality of the dh-pybuild build helpers."""

    # pylint: disable=protected-access

    def _DetermineBuildConfiguration(self, paths, configuration_file):
        """Determines a build configuration of a fake installation.

        Args:
          paths (list[str]): paths that the installation creates, where a path that
              ends with "/" is a directory.
          configuration_file (str): name of the project configuration file.

        Returns:
          tuple[DPKGBuildConfiguration, list[str]]: build configuration and the
              commands that were run.
        """
        build_helper = _CreateBuildHelper(dpkg.PybuildDPKGBuildHelper)

        def _Install(unused_command):
            """Creates the paths of the installation."""
            for path in paths:
                full_path = os.path.join("source", "installroot", *path.split("/"))
                if path.endswith("/"):
                    os.makedirs(full_path, exist_ok=True)
                else:
                    test_lib.CreateTestFile(full_path)

        test_subprocess = build_test_lib.TestSubprocess(side_effect=_Install)

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles([f"source/{configuration_file:s}"])
            with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
                build_configuration = build_helper._DetermineBuildConfiguration(
                    "source"
                )

            self.assertFalse(os.path.exists(os.path.join("source", "installroot")))

        return build_configuration, test_subprocess.commands

    def testDetermineBuildConfiguration(self):
        """Tests the _DetermineBuildConfiguration function."""
        dist_packages = "usr/local/lib/python3.12/dist-packages"
        build_configuration, commands = self._DetermineBuildConfiguration(
            [
                "usr/bin/",
                f"{dist_packages:s}/test-1.0.dist-info/",
                f"{dist_packages:s}/test-1.0.egg-info/",
                f"{dist_packages:s}/test/",
                f"{dist_packages:s}/__pycache__/",
                f"{dist_packages:s}/module.py",
                f"{dist_packages:s}/module.so",
                f"{dist_packages:s}/README",
            ],
            "pyproject.toml",
        )
        self.assertIn(f"{sys.executable:s} -m pip install", commands[0])
        self.assertTrue(build_configuration.has_bin_directory)
        self.assertTrue(build_configuration.has_dist_info_directory)
        self.assertTrue(build_configuration.has_egg_info_directory)
        self.assertFalse(build_configuration.has_egg_info_file)
        self.assertTrue(build_configuration.has_module_source_files)
        self.assertTrue(build_configuration.has_module_shared_object)
        self.assertEqual(build_configuration.module_directories, ["test"])

        build_configuration, commands = self._DetermineBuildConfiguration(
            [
                "usr/local/bin/script.py",
                f"{dist_packages:s}/test-1.0.dist-info",
                f"{dist_packages:s}/test-1.0.egg-info",
            ],
            "setup.py",
        )
        self.assertIn("setup.py install --root=installroot", commands[0])
        self.assertTrue(build_configuration.has_bin_directory)
        self.assertTrue(build_configuration.has_dist_info_file)
        self.assertFalse(build_configuration.has_dist_info_directory)
        self.assertTrue(build_configuration.has_egg_info_file)
        self.assertFalse(build_configuration.has_egg_info_directory)
        self.assertFalse(build_configuration.has_module_source_files)
        self.assertFalse(build_configuration.has_module_shared_object)
        self.assertEqual(build_configuration.module_directories, [])

        build_configuration, commands = self._DetermineBuildConfiguration(
            [], "setup.py"
        )
        self.assertFalse(build_configuration.has_bin_directory)

    def testDetermineBuildConfigurationFailures(self):
        """Tests _DetermineBuildConfiguration without a build configuration."""
        build_helper = _CreateBuildHelper(dpkg.PybuildDPKGBuildHelper)
        test_subprocess = build_test_lib.TestSubprocess(exit_codes={"setup.py": 1})

        with test_lib.TempWorkingDirectory():
            os.mkdir("source")
            with test_lib.ReplaceAttribute(dpkg, "subprocess", test_subprocess):
                self.assertIsNone(build_helper._DetermineBuildConfiguration("source"))
                self.assertEqual(test_subprocess.commands, [])

                test_lib.CreateTestFiles(["source/setup.py"])
                with self.assertLogs(level=logging.ERROR):
                    self.assertIsNone(
                        build_helper._DetermineBuildConfiguration("source")
                    )


class PybuildDPKGBuildHelperTest(_DPKGBuildTestCase):
    """Tests for the helper to build dpkg packages (.deb)."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the architecture determined by the __init__ function."""
        for machine, architecture_dependent, expected_architecture in (
            ("x86_64", False, "all"),
            ("i686", True, "i386"),
            ("x86_64", True, "amd64"),
            ("aarch64", True, "aarch64"),
        ):
            project_definition = _CreateProjectDefinition(
                architecture_dependent=architecture_dependent
            )
            test_platform = build_test_lib.TestPlatform(machine=machine)
            with test_lib.ReplaceAttribute(dpkg, "platform", test_platform):
                build_helper = dpkg.PybuildDPKGBuildHelper(
                    project_definition, test_lib.L2TDEVTOOLS_PATH, {}
                )

            self.assertEqual(build_helper.architecture, expected_architecture)

    def testGetFilenameSafeProjectInformation(self):
        """Tests the _GetFilenameSafeProjectInformation function."""
        for dpkg_name, project_name, project_version, expected_result in (
            (None, "test", "1!2.0", ("python3-test", "2.0")),
            (None, "python3-test", "2.0", ("python3-test", "2.0")),
            ("other", "test", None, ("other", None)),
        ):
            build_helper = _CreateBuildHelper(
                dpkg.PybuildDPKGBuildHelper, dpkg_name=dpkg_name
            )
            source_helper = build_test_lib.TestSourcePackageHelper(
                project_name=project_name, project_version=project_version
            )
            result = build_helper._GetFilenameSafeProjectInformation(source_helper)
            self.assertEqual(result, expected_result)

    def testBuild(self):
        """Tests the Build function."""
        build_helper = _CreateBuildHelper(dpkg.PybuildDPKGBuildHelper)
        result, commands = self._Build(build_helper)

        self.assertTrue(result)
        self.assertEqual(len(commands), 3)
        self.assertIn("prep-dpkg.sh python3-test 1.0", commands[0])
        self.assertTrue(
            commands[1].startswith("(cd test-1.0 && dpkg-buildpackage -uc -us")
        )
        self.assertIn("post-dpkg.sh python3-test 1.0", commands[2])

        self._TestBuildFailures(
            dpkg.PybuildDPKGBuildHelper,
            ["prep-dpkg.sh", "dpkg-buildpackage", "post-dpkg.sh"],
        )

    def testCheckBuildRequired(self):
        """Tests the CheckBuildRequired function."""
        build_helper = _CreateBuildHelper(dpkg.PybuildDPKGBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper()

        with test_lib.TempWorkingDirectory():
            self.assertTrue(build_helper.CheckBuildRequired(source_helper))
            test_lib.CreateTestFiles(["python3-test_1.0-1_all.deb"])
            self.assertFalse(build_helper.CheckBuildRequired(source_helper))

    def testClean(self):
        """Tests the Clean function."""
        for dpkg_name, old_packages in (
            (None, ["python3-test_1.0-1_all.deb"]),
            (
                "python-test",
                ["python-test_1.0-1_all.deb", "python3-test_1.0-1_all.deb"],
            ),
            (
                "python2-test",
                ["python2-test_1.0-1_all.deb", "python3-test_1.0-1_all.deb"],
            ),
        ):
            build_helper = _CreateBuildHelper(
                dpkg.PybuildDPKGBuildHelper, dpkg_name=dpkg_name
            )
            source_helper = build_test_lib.TestSourcePackageHelper(
                project_version="2.0"
            )
            kept_files = ["python3-test_2.0-1_all.deb", "test_2.0.orig.tar.gz"]

            with test_lib.TempWorkingDirectory():
                test_lib.CreateTestFiles(kept_files + old_packages)
                test_lib.CreateTestFiles(
                    ["test-1.0.tar.gz", "test_1.0.orig.tar.gz", "test-1.0/file"]
                )
                build_helper.Clean(source_helper)
                self.assertEqual(sorted(os.listdir(".")), kept_files)


class PybuildSourceDPKGBuildHelperTest(_DPKGBuildTestCase):
    """Tests for the helper to build source dpkg packages (.deb)."""

    # pylint: disable=protected-access

    def testGetFilenameSafeProjectInformation(self):
        """Tests the _GetFilenameSafeProjectInformation function."""
        for source_name, project_name, project_version, expected_result in (
            (None, "test", "1!2.0", ("python3-test", "2.0")),
            (None, "python3-test", "2.0", ("python3-test", "2.0")),
            ("other", "test", "2.0", ("other", "2.0")),
        ):
            build_helper = _CreateBuildHelper(
                dpkg.PybuildSourceDPKGBuildHelper, dpkg_source_name=source_name
            )
            source_helper = build_test_lib.TestSourcePackageHelper(
                project_name=project_name, project_version=project_version
            )
            result = build_helper._GetFilenameSafeProjectInformation(source_helper)
            self.assertEqual(result, expected_result)

    def testBuild(self):
        """Tests the Build function."""
        build_helper = _CreateBuildHelper(dpkg.PybuildSourceDPKGBuildHelper)
        result, commands = self._Build(build_helper)

        distribution = definitions.DEFAULT_UBUNTU_DISTRIBUTION
        self.assertTrue(result)
        self.assertEqual(len(commands), 3)
        self.assertIn(f"python3-test 1.0 ppa1 {distribution:s} source", commands[0])
        self.assertTrue(commands[1].startswith("(cd test-1.0 && debuild -S -sa"))

        # See testBuildLogsFailedDebuild for a failing debuild.
        self._TestBuildFailures(
            dpkg.PybuildSourceDPKGBuildHelper,
            ["prep-dpkg-source.sh", "post-dpkg-source.sh"],
        )

    def testCheckBuildRequired(self):
        """Tests the CheckBuildRequired function."""
        build_helper = _CreateBuildHelper(dpkg.PybuildSourceDPKGBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper()
        distribution = definitions.DEFAULT_UBUNTU_DISTRIBUTION

        with test_lib.TempWorkingDirectory():
            self.assertTrue(build_helper.CheckBuildRequired(source_helper))
            test_lib.CreateTestFiles(
                [f"python3-test_1.0-1ppa1~{distribution:s}_source.changes"]
            )
            self.assertFalse(build_helper.CheckBuildRequired(source_helper))

    def testClean(self):
        """Tests the Clean function."""
        build_helper = _CreateBuildHelper(dpkg.PybuildSourceDPKGBuildHelper)
        source_helper = build_test_lib.TestSourcePackageHelper(project_version="2.0")
        distribution = definitions.DEFAULT_UBUNTU_DISTRIBUTION
        kept_files = ["test_2.0.orig.tar.gz"]

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFiles(kept_files)
            test_lib.CreateTestFiles(
                [
                    "test-1.0.tar.gz",
                    "test_1.0.orig.tar.gz",
                    f"test_1.0-1ppa1~{distribution:s}_source.changes",
                    "test-1.0/file",
                ]
            )
            build_helper.Clean(source_helper)
            self.assertEqual(os.listdir("."), kept_files)

    def testBuildLogsFailedDebuild(self):
        """Tests that Build logs a failing debuild."""
        build_helper = _CreateBuildHelper(dpkg.PybuildSourceDPKGBuildHelper)

        # Only the logged error is checked, not the result of Build.
        with self.assertLogs(level=logging.ERROR) as logs:
            self._Build(build_helper, exit_codes={"debuild": 2})

        self.assertIn('Failed to run: "(cd test-1.0 && debuild -S -sa', logs.output[0])
        self.assertIn("with exit code 2", logs.output[0])


if __name__ == "__main__":
    unittest.main()
