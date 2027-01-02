#!/usr/bin/env python3
"""Tests for the dpkg build files generator."""

import logging
import os
import stat
import unittest

from l2tdevtools import dpkg_files
from l2tdevtools import projects

from tests import test_lib


def _CreateProjectDefinition(name="test", **attributes):
    """Creates a project definition for testing.

    Args:
      name (Optional[str]): name of the project.
      attributes (dict[str, object]): attributes of the project definition.

    Returns:
      ProjectDefinition: project definition.
    """
    project_definition = projects.ProjectDefinition(name)
    project_definition.build_system = "setuptools"
    project_definition.description_long = "First line\nsecond line"
    project_definition.description_short = "Test\nproject"
    project_definition.homepage_url = "https://example.com"
    project_definition.maintainer = "Test <test@example.com>"
    project_definition.dpkg_build_dependencies = []
    project_definition.dpkg_dependencies = []
    project_definition.dpkg_template_additional = []
    for attribute_name, value in attributes.items():
        setattr(project_definition, attribute_name, value)

    return project_definition


class _TestTime:
    """Stand-in for the time module with a fixed time."""

    def __init__(self, timezone=0):
        """Initializes a time stand-in.

        Args:
          timezone (Optional[int]): offset in seconds of the local time zone.
        """
        super().__init__()
        self.timezone = timezone

    def strftime(self, unused_format):  # pylint: disable=invalid-name
        """Formats the time.

        Returns:
          str: a fixed date and time.
        """
        return "Fri, 01 Jan 2027 12:00:00"


class DPKGBuildFilesGeneratorTest(test_lib.BaseTestCase):
    """Tests for the dpkg build files generator."""

    # pylint: disable=protected-access

    def _Generate(
        self, method_name, build_configuration=None, data_files=None, **attributes
    ):
        """Runs a generator method in a temporary directory.

        Args:
          method_name (str): name of the generator method.
          build_configuration (Optional[DPKGBuildConfiguration]): the dpkg build
              configuration.
          data_files (Optional[dict[str, str]]): template files to create.
          attributes (dict[str, object]): attributes of the project definition.

        Returns:
          dict[str, str]: content of the generated files.
        """
        project_definition = _CreateProjectDefinition(**attributes)

        with test_lib.TempWorkingDirectory():
            for filename, data in (data_files or {}).items():
                test_lib.CreateTestFile(
                    os.path.join("data", "dpkg_templates", filename), data
                )

            os.makedirs(os.path.join("dpkg", "source"))
            generator = dpkg_files.DPKGBuildFilesGenerator(
                project_definition,
                "1.0",
                "data",
                {},
                build_configuration=build_configuration,
            )
            getattr(generator, method_name)("dpkg")

            output_files = {}
            for directory, _, filenames in os.walk("dpkg"):
                for filename in filenames:
                    path = os.path.join(directory, filename)
                    name = os.path.relpath(path, "dpkg").replace(os.path.sep, "/")
                    output_files[name] = test_lib.ReadTestFile(path)

        return output_files

    def testGenerateChangelogFile(self):
        """Tests the _GenerateChangelogFile function."""
        with test_lib.ReplaceAttribute(dpkg_files, "time", _TestTime()):
            output_files = self._Generate("_GenerateChangelogFile")

        self.assertEqual(
            output_files["changelog"],
            "test (1.0-1) unstable; urgency=low\n\n  * Auto-generated\n\n"
            " -- log2timeline development team "
            "<log2timeline-dev@googlegroups.com>  "
            "Fri, 01 Jan 2027 12:00:00 +0000\n",
        )

    def testGenerateChangelogFileTimezoneOffset(self):
        """Tests the _GenerateChangelogFile function with a time zone offset."""
        # Only the hours and minutes of the offset are checked, not the sign.
        for timezone, expected_offset in ((5400, "0130"), (-7200, "0200")):
            test_time = _TestTime(timezone=timezone)
            with test_lib.ReplaceAttribute(dpkg_files, "time", test_time):
                output_files = self._Generate(
                    "_GenerateChangelogFile", dpkg_source_name="source"
                )

            self.assertTrue(output_files["changelog"].startswith("source (1.0-1)"))
            self.assertRegex(output_files["changelog"], f" [+-]{expected_offset:s}\n$")

    def testGenerateCleanFile(self):
        """Tests the _GenerateCleanFile function."""
        output_files = self._Generate("_GenerateCleanFile")
        self.assertEqual(output_files, {"clean": "test/*.pyc\n*.pyc\n"})

        output_files = self._Generate("_GenerateCleanFile", setup_name="setup")
        self.assertEqual(output_files, {"clean": "setup/*.pyc\n*.pyc\n"})

        output_files = self._Generate(
            "_GenerateCleanFile", build_system="configure_make"
        )
        self.assertEqual(output_files, {})

    def testGenerateCompatFile(self):
        """Tests the _GenerateCompatFile function."""
        output_files = self._Generate("_GenerateCompatFile")
        self.assertEqual(output_files, {"compat": "10\n"})

    def testGenerateControlFileConfigureMake(self):
        """Tests the _GenerateControlFile function with configure and make."""
        output_files = self._Generate(
            "_GenerateControlFile",
            architecture_dependent=True,
            build_system="configure_make",
            dpkg_build_dependencies=["python3-dev", "zlib1g-dev"],
            dpkg_dependencies=["libfoo"],
            dpkg_name="libtest",
        )
        control = output_files["control"]
        self.assertTrue(control.startswith("Source: test\nSection: libs\n"))
        self.assertIn(
            "Build-Depends: debhelper (>= 9), autotools-dev, python3-dev, "
            "zlib1g-dev\n",
            control,
        )
        self.assertIn(
            "Package: libtest\nArchitecture: any\n"
            "Depends: libfoo, ${shlibs:Depends}, ${misc:Depends}\n"
            "Description: Test project\n First line\n second line\n",
            control,
        )

    def testGenerateControlFilePython(self):
        """Tests the _GenerateControlFile function with a Python project."""
        build_configuration = dpkg_files.DPKGBuildConfiguration()
        build_configuration.has_bin_directory = True

        output_files = self._Generate(
            "_GenerateControlFile",
            build_configuration=build_configuration,
            architecture_dependent=True,
            dpkg_build_dependencies=[
                "python-a",
                "python2-b",
                "python3-c",
                "zlib1g-dev",
            ],
            dpkg_dependencies=["python-a", "python2-b", "python3-c", "libfoo"],
            name="python-test",
        )
        control = output_files["control"]
        self.assertIn(
            "Build-Depends: debhelper (>= 9), dh-python, zlib1g-dev, "
            "python3-all (>= 3.10~), python3-setuptools, python3-all-dev, "
            "python3-a, python3-b, python3-c\n",
            control,
        )
        self.assertIn(
            "Package: python3-test\nArchitecture: any\n"
            "Depends: python3-a, python3-b, python3-c, ${python3:Depends}, "
            "${misc:Depends}\n",
            control,
        )
        self.assertIn(
            "Package: python-test-tools\nArchitecture: all\n"
            "Depends: python3-test (>= ${binary:Version}), ",
            control,
        )

        # The tools of psutil are not packaged.
        output_files = self._Generate(
            "_GenerateControlFile",
            build_configuration=build_configuration,
            name="psutil",
        )
        self.assertNotIn("-tools", output_files["control"])
        self.assertIn("Architecture: all\n", output_files["control"])

    def testGenerateControlFileWithoutDependencies(self):
        """Tests _GenerateControlFile with an unknown build system."""
        output_files = self._Generate(
            "_GenerateControlFile",
            build_system="other",
            data_files={"control": "[{build_depends}][{description_short}]"},
            description_long=None,
            description_short=None,
            dpkg_template_control="control",
        )
        self.assertEqual(output_files, {"control": "[][]"})

    def testGenerateCopyrightFile(self):
        """Tests the _GenerateCopyrightFile function."""
        output_files = self._Generate("_GenerateCopyrightFile", name="dfvfs")
        self.assertIn("Apache License", output_files["copyright"])

        with self.assertLogs(level=logging.WARNING):
            output_files = self._Generate("_GenerateCopyrightFile", name="bogus")

        self.assertEqual(output_files, {"copyright": "\n"})

    def testGenerateInstallFiles(self):
        """Tests the _GenerateInstallFiles function."""
        output_files = self._Generate("_GenerateInstallFiles")
        self.assertEqual(output_files, {})

        output_files = self._Generate(
            "_GenerateInstallFiles",
            data_files={"test.install": "usr/{package_name}\n"},
            dpkg_name="python3-te-st",
            dpkg_template_install=["test.install"],
        )
        self.assertEqual(output_files, {"test.install": "usr/te_st\n"})

        build_configuration = dpkg_files.DPKGBuildConfiguration()
        build_configuration.has_bin_directory = True
        build_configuration.has_module_source_files = True
        build_configuration.has_module_shared_object = True
        build_configuration.module_directories = ["one", "two"]
        build_configuration.has_dist_info_directory = True

        output_files = self._Generate(
            "_GenerateInstallFiles", build_configuration=build_configuration
        )
        prefix = "usr/lib/python3*/dist-packages/"
        self.assertEqual(
            output_files,
            {
                "python3-test.install": "\n".join(
                    [
                        f"{prefix:s}{name:s}"
                        for name in ("*.py", "*.so", "one", "two", "*.dist-info/*")
                    ]
                ),
                "test-tools.install": "usr/bin\n",
            },
        )

    def testGeneratePython3ModuleInstallFile(self):
        """Tests the _GeneratePython3ModuleInstallFile function."""
        prefix = "usr/lib/python3*/dist-packages/"
        for attribute_name, expected_data in (
            ("has_egg_info_directory", f"{prefix:s}*.egg-info/*"),
            ("has_egg_info_file", f"{prefix:s}*.egg-info"),
            ("has_bin_directory", ""),
        ):
            build_configuration = dpkg_files.DPKGBuildConfiguration()
            setattr(build_configuration, attribute_name, True)

            with test_lib.TempWorkingDirectory():
                generator = dpkg_files.DPKGBuildFilesGenerator(
                    _CreateProjectDefinition(),
                    "1.0",
                    "data",
                    {},
                    build_configuration=build_configuration,
                )
                generator._GeneratePython3ModuleInstallFile(".", {})

                data = test_lib.ReadTestFile("python3-test.install")

            self.assertEqual(data, expected_data)

        with test_lib.TempWorkingDirectory():
            generator = dpkg_files.DPKGBuildFilesGenerator(
                _CreateProjectDefinition(), "1.0", "data", {}
            )
            generator._GeneratePython3ModuleInstallFile(".", {"package_name": "test"})

            data = test_lib.ReadTestFile("python3-test.install")

        self.assertEqual(data, f"{prefix:s}test/\n{prefix:s}test*.egg-info/*\n")

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile(
                os.path.join("data", "dpkg_templates", "custom.install"),
                "{package_name}",
            )
            generator = dpkg_files.DPKGBuildFilesGenerator(
                _CreateProjectDefinition(
                    dpkg_template_install_python3=["custom.install"]
                ),
                "1.0",
                "data",
                {},
            )
            generator._GeneratePython3ModuleInstallFile(".", {"package_name": "test"})

            data = test_lib.ReadTestFile("custom.install")

        self.assertEqual(data, "test")

    def testGenerateConfigureMakeRulesFile(self):
        """Tests the _GenerateConfigureMakeRulesFile function."""
        for attributes, expected_options in (
            ({"configure_options": ["--a", "--b"]}, "--a --b"),
            (
                {
                    "configure_options": ["--a"],
                    "dpkg_configure_options": ["--c", "--d"],
                },
                "--c --d",
            ),
            ({}, ""),
        ):
            output_files = self._Generate(
                "_GenerateRulesFile", build_system="configure_make", **attributes
            )
            self.assertIn(
                f'\tdh_auto_configure -- {expected_options:s} CFLAGS="-g"\n',
                output_files["rules"],
            )
            self.assertIn("\tdh  $@ --buildsystem=autoconf\n", output_files["rules"])
            self.assertIn("dh_shlibdeps -Ltest -l${CURDIR}/", output_files["rules"])

    def testGeneratePyProjectRulesFile(self):
        """Tests the _GeneratePyProjectRulesFile function."""
        output_files = self._Generate("_GenerateRulesFile")
        self.assertIn(
            "\tdh $@ --buildsystem=pybuild --with=python3\n", output_files["rules"]
        )

        output_files = self._Generate(
            "_GenerateRulesFile",
            data_files={"rules": "name={setup_name}\n"},
            dpkg_template_rules="rules",
        )
        self.assertEqual(output_files, {"rules": "name=test\n"})

    @unittest.skipIf(os.name == "nt", "requires POSIX file permissions")
    def testGenerateRulesFilePermissions(self):
        """Tests that the rules file is executable."""
        with test_lib.TempWorkingDirectory():
            generator = dpkg_files.DPKGBuildFilesGenerator(
                _CreateProjectDefinition(), "1.0", "data", {}
            )
            generator._GenerateRulesFile(".")

            self.assertTrue(os.stat("rules").st_mode & stat.S_IEXEC)

    def testGenerateFiles(self):
        """Tests the GenerateFiles function."""
        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile(
                os.path.join("data", "dpkg_templates", "overrides"), "a {b}\n"
            )
            test_lib.CreateTestFile(
                os.path.join("data", "dpkg_templates", "extra"), "extra\n"
            )
            test_lib.CreateTestFile(
                os.path.join("data", "dpkg_templates", "test.install"), "usr\n"
            )
            project_definition = _CreateProjectDefinition(
                dpkg_template_additional=["extra"],
                dpkg_template_install=["test.install"],
                dpkg_template_py3dist_overrides="overrides",
            )
            generator = dpkg_files.DPKGBuildFilesGenerator(
                project_definition, "1.0", "data", {}
            )
            with self.assertLogs(level=logging.WARNING):
                generator.GenerateFiles("debian")

            self.assertEqual(
                sorted(os.listdir("debian")),
                [
                    "changelog",
                    "clean",
                    "compat",
                    "control",
                    "copyright",
                    "extra",
                    "py3dist-overrides",
                    "rules",
                    "source",
                    "test.install",
                ],
            )
            self.assertEqual(
                sorted(os.listdir(os.path.join("debian", "source"))),
                ["format", "options"],
            )
            # Overrides are copied without formatting.
            self.assertEqual(
                test_lib.ReadTestFile(os.path.join("debian", "py3dist-overrides")),
                "a {b}\n",
            )
            self.assertEqual(
                test_lib.ReadTestFile(os.path.join("debian", "source", "format")),
                "3.0 (quilt)\n",
            )
            self.assertTrue(
                test_lib.ReadTestFile(
                    os.path.join("debian", "source", "options")
                ).startswith('extend-diff-ignore = "')
            )


if __name__ == "__main__":
    unittest.main()
