#!/usr/bin/env python3
"""Tests for the helper to check for dependencies."""

import configparser
import io
import os
import types
import unittest

from l2tdevtools import dependencies

from tests import test_lib


class DependencyDefinitionTest(test_lib.BaseTestCase):
    """Tests for the dependency definition."""

    def testInitialize(self):
        """Tests the __init__ function."""
        dependency_definition = dependencies.DependencyDefinition("test")
        self.assertIsNotNone(dependency_definition)


class DependencyDefinitionReaderTest(test_lib.BaseTestCase):
    """Tests for the dependency definition reader."""

    # pylint: disable=protected-access

    _TEST_CONFIGURATION_DATA = "\n".join(
        [
            "[dfdatetime]",
            "dpkg_name: python3-dfdatetime",
            "minimum_version: 20160814",
            "rpm_name: python3-dfdatetime",
            "version_property: __version__",
        ]
    )

    def testGetConfigValue(self):
        """Tests the _GetConfigValue function."""
        test_reader = dependencies.DependencyDefinitionReader()

        file_object = io.StringIO(self._TEST_CONFIGURATION_DATA)
        config_parser = configparser.ConfigParser(interpolation=None)
        config_parser.read_file(file_object)

        configuration_value = test_reader._GetConfigValue(
            config_parser, "dfdatetime", "dpkg_name"
        )
        self.assertEqual(configuration_value, "python3-dfdatetime")

        with self.assertRaises(configparser.NoSectionError):
            test_reader._GetConfigValue(config_parser, "bogus", "dpkg_name")

        configuration_value = test_reader._GetConfigValue(
            config_parser, "dfdatetime", "bogus"
        )
        self.assertIsNone(configuration_value)

    def testRead(self):
        """Tests the Read function."""
        test_reader = dependencies.DependencyDefinitionReader()

        file_object = io.StringIO(self._TEST_CONFIGURATION_DATA)
        definitions = list(test_reader.Read(file_object))

        self.assertEqual(len(definitions), 1)


class DependencyHelperTest(test_lib.BaseTestCase):
    """Tests for the dependency helper."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )
        self.assertIsNotNone(dependency_helper)

        dependencies_file = self._GetTestFilePath(["bogus.ini"])
        with self.assertRaises(IOError):
            dependencies.DependencyHelper(dependencies_file=dependencies_file)

    def testCheckPythonModule(self):
        """Tests the _CheckPythonModule function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        dependency = dependencies.DependencyDefinition("os")
        result, _ = dependency_helper._CheckPythonModule(dependency)
        self.assertTrue(result)

        dependency = dependencies.DependencyDefinition("bogus")
        result, _ = dependency_helper._CheckPythonModule(dependency)
        self.assertFalse(result)

    def testCheckPythonModuleVersion(self):
        """Tests the _CheckPythonModuleVersion function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        module_object = dependency_helper._ImportPythonModule("os")

        result, _ = dependency_helper._CheckPythonModuleVersion(
            "os", module_object, "__version__", "1.0", "2.0"
        )
        self.assertFalse(result)

    def testImportPythonModule(self):
        """Tests the _ImportPythonModule function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        module_object = dependency_helper._ImportPythonModule("os")
        self.assertIsNotNone(module_object)

    def testCheckDependencies(self):
        """Tests the CheckDependencies function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        dependency_helper.CheckDependencies(verbose_output=False)

    def testCheckTestDependencies(self):
        """Tests the CheckTestDependencies function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        dependency_helper.CheckTestDependencies(verbose_output=False)

    def testGetDPKGDepends(self):
        """Tests the GetDPKGDepends function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        dpkg_depends = dependency_helper.GetDPKGDepends()
        self.assertEqual(len(dpkg_depends), 1)

    def testGetDPKGRecommends(self):
        """Tests the GetDPKGRecommends function."""
        with test_lib.TempDirectory() as temp_directory:
            dependencies_file = os.path.join(temp_directory, "dependencies.ini")
            with open(dependencies_file, "w", encoding="utf-8") as file_object:
                file_object.write(
                    "[pykeramics]\n"
                    "dpkg_name: python3-keramics\n"
                    "is_optional: true\n"
                    "minimum_version: 0.0.1\n"
                    "pypi_name: pykeramics\n"
                    "\n"
                    "[xattr]\n"
                    "dpkg_name: python3-xattr\n"
                    "is_optional: true\n"
                    "minimum_version: 0.7.2\n"
                    "pypi_name: xattr\n"
                    "\n"
                    "[yaml]\n"
                    "dpkg_name: python3-yaml\n"
                    "minimum_version: 3.10\n"
                    "pypi_name: PyYAML\n"
                )

            dependency_helper = dependencies.DependencyHelper(
                dependencies_file=dependencies_file
            )

        self.assertEqual(
            dependency_helper.GetDPKGDepends(exclude_optional=True),
            ["python3-yaml (>= 3.10)"],
        )
        self.assertEqual(
            dependency_helper.GetDPKGDepends(),
            [
                "python3-keramics (>= 0.0.1)",
                "python3-xattr (>= 0.7.2)",
                "python3-yaml (>= 3.10)",
            ],
        )
        self.assertEqual(
            dependency_helper.GetDPKGRecommends(),
            [
                "python3-keramics (>= 0.0.1)",
                "python3-xattr (>= 0.7.2)",
            ],
        )
        self.assertEqual(
            dependency_helper.GetDPKGRecommends(exclude_version=True),
            ["python3-keramics", "python3-xattr"],
        )

    def testGetL2TBinaries(self):
        """Tests the GetL2TBinaries function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        l2tbinaries = dependency_helper.GetL2TBinaries()
        self.assertEqual(len(l2tbinaries), 1)

    def testGetInstallRequires(self):
        """Tests the GetInstallRequires function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        install_requires = dependency_helper.GetInstallRequires()
        self.assertEqual(len(install_requires), 1)

    def testGetOptionalInstallRequires(self):
        """Tests the GetOptionalInstallRequires function."""
        with test_lib.TempDirectory() as temp_directory:
            dependencies_file = os.path.join(temp_directory, "dependencies.ini")
            with open(dependencies_file, "w", encoding="utf-8") as file_object:
                file_object.write(
                    "[pykeramics]\n"
                    "dpkg_name: python3-keramics\n"
                    "is_optional: true\n"
                    "minimum_version: 0.0.1\n"
                    "pypi_name: pykeramics\n"
                    "\n"
                    "[xattr]\n"
                    "dpkg_name: python3-xattr\n"
                    "is_optional: true\n"
                    "minimum_version: 0.7.2\n"
                    "pypi_name: xattr\n"
                    "\n"
                    "[yaml]\n"
                    "minimum_version: 3.10\n"
                    "pypi_name: PyYAML\n"
                )

            dependency_helper = dependencies.DependencyHelper(
                dependencies_file=dependencies_file
            )

        self.assertEqual(
            dependency_helper.GetInstallRequires(exclude_optional=True),
            ["PyYAML >= 3.10"],
        )
        self.assertEqual(
            dependency_helper.GetOptionalInstallRequires(),
            {
                "keramics": "pykeramics >= 0.0.1",
                "xattr": 'xattr >= 0.7.2 ; platform_system != \\"Windows\\"',
            },
        )

    def testGetPylintRcExtensionPkgs(self):
        """Tests the GetPylintRcExtensionPkgs function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        extension_packages = dependency_helper.GetPylintRcExtensionPkgs()
        self.assertEqual(len(extension_packages), 0)

    def testGetRPMRequires(self):
        """Tests the GetRPMRequires function."""
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        self._SkipIfPathNotExists(dependencies_file)

        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file
        )

        rpm_requires = dependency_helper.GetRPMRequires()
        self.assertEqual(len(rpm_requires), 1)


class _TestDependencyHelper(dependencies.DependencyHelper):
    """Dependency helper with fake Python modules.

    Attributes:
      modules (dict[str, object]): Python module per name.
    """

    modules = {}

    def _ImportPythonModule(self, module_name):
        """Imports a fake Python module.

        Args:
          module_name (str): name of the module.

        Returns:
          object: module or None if not available.
        """
        return self.modules.get(module_name, None)


class DependencyHelperCheckTest(test_lib.BaseTestCase):
    """Tests for checking and formatting of dependencies."""

    # pylint: disable=protected-access

    def _CreateHelper(
        self, data="", test_data=None, helper_class=dependencies.DependencyHelper
    ):
        """Creates a dependency helper from configuration data.

        Args:
          data (Optional[str]): content of dependencies.ini.
          test_data (Optional[str]): content of test_dependencies.ini.
          helper_class (Optional[type]): dependency helper class.

        Returns:
          DependencyHelper: dependency helper.
        """
        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("dependencies.ini", data)
            if test_data is not None:
                test_lib.CreateTestFile("test_dependencies.ini", test_data)

            return helper_class()

    def testCheckPythonModuleWithVersionProperty(self):
        """Tests the _CheckPythonModule function with a version property."""
        dependency_helper = self._CreateHelper(helper_class=_TestDependencyHelper)
        dependency_helper.modules = {"test": types.SimpleNamespace(version="1.2")}

        dependency = dependencies.DependencyDefinition("test")
        dependency.version_property = "version"
        dependency.minimum_version = "1.1"

        result = dependency_helper._CheckPythonModule(dependency)
        self.assertEqual(result, (True, "test version: 1.2"))

    def testCheckPythonModuleVersionValues(self):
        """Tests the _CheckPythonModuleVersion function with version values."""
        dependency_helper = self._CreateHelper()

        for version, minimum_version, maximum_version, expected_result in (
            ("1.10", "1.9", None, (True, "test version: 1.10")),
            ("1.2.0b1", "1.2.0", "1.2.0", (True, "test version: 1.2.0")),
            ("1.2.post1", None, None, (True, "test version: 1.2")),
            ("1-2", None, None, (True, "test version: 1")),
            (
                "1.9",
                "1.10",
                None,
                (False, "test version: 1.9 is too old, 1.10 or later required"),
            ),
            (
                "3.0",
                "1.0",
                "2.0",
                (False, "test version: 3.0 is too recent, 2.0 or earlier required"),
            ),
            ("1..2", None, None, (False, "unable to parse module version: test 1..2")),
            ("1.0", "a", None, (False, "unable to parse minimum version: test a")),
            ("1.0", None, "a", (False, "unable to parse maximum version: test a")),
            (
                None,
                None,
                None,
                (False, "unable to determine version information for: test"),
            ),
        ):
            module_object = types.SimpleNamespace(__version__=version)
            result = dependency_helper._CheckPythonModuleVersion(
                "test",
                module_object,
                "__version__",
                minimum_version,
                maximum_version,
            )
            self.assertEqual(result, expected_result)

    def testCheckPythonModuleVersionFunction(self):
        """Tests the _CheckPythonModuleVersion function with a version function."""
        dependency_helper = self._CreateHelper()
        module_object = types.SimpleNamespace(get_version=lambda: 20270101)

        result = dependency_helper._CheckPythonModuleVersion(
            "test", module_object, "get_version()", None, None
        )
        self.assertEqual(result, (True, "test version: 20270101"))

        result, _ = dependency_helper._CheckPythonModuleVersion(
            "test", module_object, "bogus()", None, None
        )
        self.assertFalse(result)

    def testImportPythonSubmodule(self):
        """Tests the _ImportPythonModule function with a submodule."""
        dependency_helper = self._CreateHelper()

        module_object = dependency_helper._ImportPythonModule("os.path")
        self.assertIs(module_object, os.path)

        module_object = dependency_helper._ImportPythonModule("bogus.path")
        self.assertIsNone(module_object)

    def testPrintCheckDependencyStatus(self):
        """Tests the _PrintCheckDependencyStatus function."""
        dependency_helper = self._CreateHelper()
        dependency = dependencies.DependencyDefinition("test")

        for is_optional, result, verbose_output, expected_output in (
            (False, False, False, "[FAILURE]\tmessage\n"),
            (True, False, False, "[OPTIONAL]\tmessage\n"),
            (True, True, False, "[OPTIONAL]\tmessage\n"),
            (False, True, True, "[OK]\t\tmessage\n"),
            (False, True, False, ""),
        ):
            dependency.is_optional = is_optional
            _, output = test_lib.CaptureOutput(
                dependency_helper._PrintCheckDependencyStatus,
                dependency,
                result,
                "message",
                verbose_output=verbose_output,
            )
            self.assertEqual(output, expected_output)

    def testCheckDependenciesResults(self):
        """Tests the results of CheckDependencies and CheckTestDependencies."""
        data = "[present]\n[skipped]\nskip_check: true\n"
        optional_data = f"{data:s}[optional]\nis_optional: true\n"

        dependency_helper = self._CreateHelper(
            data=optional_data,
            test_data=optional_data.replace("present", "test_present"),
            helper_class=_TestDependencyHelper,
        )
        dependency_helper.modules = {"present": object(), "test_present": object()}

        result, output = test_lib.CaptureOutput(dependency_helper.CheckDependencies)
        lines = output.split("\n")
        self.assertTrue(result)
        self.assertEqual(
            lines[1:3], ["[OPTIONAL]\tmissing: optional", "[OK]\t\tpresent"]
        )

        result, output = test_lib.CaptureOutput(
            dependency_helper.CheckTestDependencies, verbose_output=False
        )
        lines = output.split("\n")
        self.assertTrue(result)
        self.assertEqual(lines.count("[OK]"), 2)
        self.assertNotIn("[FAILURE]\tmissing: skipped", lines)

        # A missing test dependency.
        del dependency_helper.modules["test_present"]
        result, output = test_lib.CaptureOutput(
            dependency_helper.CheckTestDependencies, verbose_output=False
        )
        lines = output.split("\n")
        self.assertFalse(result)
        self.assertIn("[FAILURE]\tmissing: test_present", lines)
        self.assertEqual(lines.count("[OK]"), 1)

        # A missing dependency skips the check of the test dependencies.
        del dependency_helper.modules["present"]
        result, output = test_lib.CaptureOutput(
            dependency_helper.CheckDependencies, verbose_output=False
        )
        self.assertFalse(result)
        self.assertNotIn("[OK]", output)

        result, output = test_lib.CaptureOutput(dependency_helper.CheckTestDependencies)
        lines = output.split("\n")
        self.assertFalse(result)
        self.assertIn("[FAILURE]\tmissing: present", lines)
        self.assertNotIn(
            "Checking availability and versions of test dependencies.", lines
        )

    def testFormatDependencies(self):
        """Tests the DPKG, RPM, PyPI and l2tbinaries formats."""
        dependency_helper = self._CreateHelper(
            data="\n".join(
                [
                    "[a]",
                    "dpkg_name: python2-a",
                    "rpm_name: python-a",
                    "minimum_version: 1.0",
                    "maximum_version: 2.0",
                    "l2tbinaries_name: A",
                    "[b]",
                    "dpkg_name: python-b",
                    "rpm_name: libb-python",
                    "[c]",
                    "rpm_name: libc-python2",
                    "[pysqlite]",
                    "[skipped]",
                    "skip_requires: true",
                    "is_optional: true",
                    "[pyopt]",
                    "is_optional: true",
                ]
            )
        )

        self.assertEqual(
            dependency_helper.GetDPKGDepends(exclude_optional=True),
            ["c", "pysqlite", "python3-a (>= 1.0)", "python3-b"],
        )
        self.assertEqual(
            dependency_helper.GetRPMRequires(),
            [
                "libb-python3",
                "libc-python3",
                "pyopt",
                "pysqlite",
                "python3-a >= 1.0",
                "skipped",
            ],
        )
        self.assertEqual(
            dependency_helper.GetInstallRequires(),
            ["a >= 1.0,< 2.0", "b", "c", "pyopt"],
        )
        self.assertEqual(
            dependency_helper.GetOptionalInstallRequires(), {"opt": "pyopt"}
        )
        self.assertEqual(
            dependency_helper.GetL2TBinaries(),
            ["A", "b", "c", "pyopt", "pysqlite", "skipped"],
        )
        self.assertEqual(dependency_helper.GetL2TBinaries(test_dependencies=True), [])

    def testGetTestDependencies(self):
        """Tests retrieving the test dependencies."""
        dependency_helper = self._CreateHelper(
            data="[a]\n", test_data="[test]\nminimum_version: 1.0\n"
        )

        self.assertEqual(
            dependency_helper.GetDPKGDepends(test_dependencies=True),
            ["test (>= 1.0)"],
        )
        self.assertEqual(
            dependency_helper.GetRPMRequires(test_dependencies=True), ["test >= 1.0"]
        )
        self.assertEqual(
            dependency_helper.GetInstallRequires(test_dependencies=True),
            ["test >= 1.0"],
        )

    def testGetOptionalInstallRequiresExtraNames(self):
        """Tests the extra names of GetOptionalInstallRequires."""
        dependency_helper = self._CreateHelper(
            data="[zstd]\nis_optional: true\n[pysqlite]\nis_optional: true\n"
        )

        self.assertEqual(
            dependency_helper.GetOptionalInstallRequires(), {"zstd": "zstd"}
        )

    def testGetPylintRcExtensionPkgsWithExtensions(self):
        """Tests the GetPylintRcExtensionPkgs function with extensions."""
        dependency_helper = self._CreateHelper(data="[yara]\n[other]\n[pyewf]\n")

        self.assertEqual(
            dependency_helper.GetPylintRcExtensionPkgs(), ["pyewf", "yara"]
        )


if __name__ == "__main__":
    unittest.main()
