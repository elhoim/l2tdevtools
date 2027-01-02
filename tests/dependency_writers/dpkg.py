#!/usr/bin/env python3
"""Tests for the Debian packaging (dpkg) writer."""

import os
import unittest

from l2tdevtools import dependencies
from l2tdevtools import project_config
from l2tdevtools.dependency_writers import dpkg
from l2tdevtools.helpers import project

from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class DPKGCompatWriterTest(test_lib.BaseTestCase):
    """Tests the dpkg compat writer."""

    def testInitialize(self):
        """Tests that the writer can be initialized."""
        l2tdevtools_path = "/fake/l2tdevtools/"
        project_definition = project.ProjectHelper(l2tdevtools_path)
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        writer = dpkg.DPKGCompatWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class DPKGControlWriterTest(test_lib.BaseTestCase):
    """Tests the dpkg control writer."""

    def testInitialize(self):
        """Tests that the writer can be initialized."""
        l2tdevtools_path = "/fake/l2tdevtools/"
        project_definition = project.ProjectHelper(l2tdevtools_path)
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        writer = dpkg.DPKGControlWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)

    def testWrite(self):
        """Tests the Write function with and without optional dependencies."""
        l2tdevtools_path = os.getcwd()
        project_definition = project_config.ProjectDefinition()
        project_definition.description_long = "Test project description."
        project_definition.description_short = "Test project"
        project_definition.homepage_url = "https://github.com/log2timeline/dfvfs"
        project_definition.maintainer = (
            "Log2Timeline maintainers <log2timeline-maintainers@googlegroups.com>"
        )
        project_definition.name = "dfvfs"
        project_definition.name_description = "dfVFS"

        # With optional dependencies: emits Recommends line and excludes them
        # from Depends.
        with test_lib.TempDirectory() as temp_directory:
            dependencies_file = os.path.join(temp_directory, "dependencies.ini")
            with open(dependencies_file, "w", encoding="utf-8") as file_object:
                file_object.write(
                    "[dfdatetime]\n"
                    "dpkg_name: python3-dfdatetime\n"
                    "minimum_version: 20260730\n"
                    "\n"
                    "[pykeramics]\n"
                    "dpkg_name: python3-keramics\n"
                    "is_optional: true\n"
                    "minimum_version: 0.0.1\n"
                    "\n"
                    "[xattr]\n"
                    "dpkg_name: python3-xattr\n"
                    "is_optional: true\n"
                    "minimum_version: 0.7.2\n"
                )

            dependency_helper = dependencies.DependencyHelper(
                dependencies_file=dependencies_file
            )
            writer = dpkg.DPKGControlWriter(
                l2tdevtools_path, project_definition, dependency_helper
            )

            current_working_directory = os.getcwd()
            try:
                os.chdir(temp_directory)
                os.makedirs(os.path.join("config", "dpkg"))
                writer.Write()

                with open(
                    os.path.join("config", "dpkg", "control"), "r", encoding="utf-8"
                ) as file_object:
                    file_content = file_object.read()
            finally:
                os.chdir(current_working_directory)

        self.assertIn(
            "Depends: python3-dfdatetime (>= 20260730), ${misc:Depends}\n"
            "Recommends: python3-keramics (>= 0.0.1), python3-xattr (>= 0.7.2)\n"
            "Description: Python 3 module of dfVFS\n",
            file_content,
        )

        # Without optional dependencies: omits Recommends line.
        with test_lib.TempDirectory() as temp_directory:
            dependencies_file = os.path.join(temp_directory, "dependencies.ini")
            with open(dependencies_file, "w", encoding="utf-8") as file_object:
                file_object.write(
                    "[dfdatetime]\n"
                    "dpkg_name: python3-dfdatetime\n"
                    "minimum_version: 20260730\n"
                )

            dependency_helper = dependencies.DependencyHelper(
                dependencies_file=dependencies_file
            )
            writer = dpkg.DPKGControlWriter(
                l2tdevtools_path, project_definition, dependency_helper
            )

            current_working_directory = os.getcwd()
            try:
                os.chdir(temp_directory)
                os.makedirs(os.path.join("config", "dpkg"))
                writer.Write()

                with open(
                    os.path.join("config", "dpkg", "control"), "r", encoding="utf-8"
                ) as file_object:
                    file_content = file_object.read()
            finally:
                os.chdir(current_working_directory)

        self.assertIn(
            "Depends: python3-dfdatetime (>= 20260730), ${misc:Depends}\n"
            "Description: Python 3 module of dfVFS\n",
            file_content,
        )
        self.assertNotIn("Recommends:", file_content)


class DPKGWritersWriteTest(test_lib.BaseTestCase):
    """Tests the Write functions of the dpkg writers."""

    def testWriteCompat(self):
        """Tests the Write function of the compat writer."""
        file_content = writers_test_lib.WriteFile(
            dpkg.DPKGCompatWriter, writers_test_lib.CreateProjectDefinition("test")
        )
        self.assertEqual(file_content, "9\n")

    def testWriteControlKnowledgeBase(self):
        """Tests the Write function of the control writer of a knowledge base."""
        project_definition = writers_test_lib.CreateProjectDefinition(
            "winreg-kb",
            name_description="Windows Registry knowledge base (winreg-kb)",
        )
        file_content = writers_test_lib.WriteFile(
            dpkg.DPKGControlWriter, project_definition, paths=["scripts/"]
        )
        self.assertIn(
            "Package: python3-winregrc\nArchitecture: all\n"
            "Depends: ${misc:Depends}\n"
            "Description: Python 3 module of Windows Registry resources "
            "(winregrc)\n",
            file_content,
        )
        self.assertIn(
            "Package: winreg-kb-tools\n",
            file_content,
        )
        self.assertIn(
            "Description: Tools for Windows Registry knowledge base (winreg-kb)\n"
            " Winreg-kb is a project to build a Windows Registry knowledge base.",
            file_content,
        )

    def testWriteControlWithDataPackage(self):
        """Tests the Write function of the control writer with a data package."""
        project_definition = writers_test_lib.CreateProjectDefinition("plaso")
        file_content = writers_test_lib.WriteFile(
            dpkg.DPKGControlWriter, project_definition
        )
        self.assertTrue(file_content.startswith("Source: plaso\n"))
        self.assertIn("Package: plaso-data\n", file_content)
        self.assertIn(
            "Depends: plaso-data (>= ${binary:Version}), ${misc:Depends}\n",
            file_content,
        )
        self.assertNotIn("Package: plaso-tools", file_content)

    def testWriteRules(self):
        """Tests the Write function of the rules writer."""
        for project_name, has_data in (("dfvfs", False), ("artifacts", True)):
            file_content = writers_test_lib.WriteFile(
                dpkg.DPKGRulesWriter,
                writers_test_lib.CreateProjectDefinition(project_name),
            )
            self.assertTrue(file_content.startswith("#!/usr/bin/make -f\n"))
            self.assertEqual(
                "mkdir -p debian/tmp/usr/share/artifacts\n" in file_content, has_data
            )
            self.assertEqual("-exec mv {} {}.py" in file_content, has_data)


if __name__ == "__main__":
    unittest.main()
