#!/usr/bin/env python3
"""Tests for the setup configuration and script file writers."""

import logging
import os
import tomllib
import unittest

from l2tdevtools import dependencies
from l2tdevtools import project_config
from l2tdevtools.dependency_writers import pyproject
from l2tdevtools.helpers import project
from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class PyprojectTomlWriterTest(test_lib.BaseTestCase):
    """Tests the pyproject.toml configuration file writer."""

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

        writer = pyproject.PyprojectTomlWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)

    def testWriteOptionalDependencies(self):
        """Tests the Write function with optional dependencies."""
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
        project_definition.status = "alpha"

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
            writer = pyproject.PyprojectTomlWriter(
                l2tdevtools_path, project_definition, dependency_helper
            )

            current_working_directory = os.getcwd()
            try:
                os.chdir(temp_directory)
                with open("pyproject.toml", "w", encoding="utf-8") as file_object:
                    file_object.write('[project]\nrequires-python = ">=3.10"\n')

                writer.Write()

                with open("pyproject.toml", "r", encoding="utf-8") as file_object:
                    file_content = file_object.read()
            finally:
                os.chdir(current_working_directory)

        self.assertIn('dependencies = [\n    "PyYAML >= 3.10",\n]\n', file_content)
        self.assertIn(
            "[project.optional-dependencies]\n"
            "all = [\n"
            '    "pykeramics >= 0.0.1",\n'
            '    "xattr >= 0.7.2 ; platform_system != \\"Windows\\"",\n'
            "]\n"
            'keramics = ["pykeramics >= 0.0.1"]\n'
            'xattr = ["xattr >= 0.7.2 ; platform_system != \\"Windows\\""]\n',
            file_content,
        )


class PyprojectTomlWriterContentTest(test_lib.BaseTestCase):
    """Tests the content written by the pyproject.toml writer."""

    def _Write(self, project_name, pyproject_toml="", **kwargs):
        """Runs the writer.

        Args:
          project_name (str): name of the project.
          pyproject_toml (Optional[str]): existing pyproject.toml.
          kwargs (dict[str, object]): keyword arguments of WriteFile.

        Returns:
          dict[str, object]: parsed pyproject.toml.
        """
        project_definition = writers_test_lib.CreateProjectDefinition(
            project_name, status="beta"
        )
        files = {"pyproject.toml": pyproject_toml}
        file_content = writers_test_lib.WriteFile(
            pyproject.PyprojectTomlWriter,
            project_definition,
            files=files,
            **kwargs,
        )
        return tomllib.loads(file_content)

    def testWriteDefaults(self):
        """Tests the Write function with an empty project directory."""
        values = self._Write("dfvfs")

        self.assertIn("build-backend", values["build-system"])
        self.assertEqual(values["project"]["requires-python"], ">=3.10")
        self.assertEqual(values["project"]["readme"], "README")
        self.assertEqual(values["project"]["description"], "Short description")
        self.assertEqual(
            values["project"]["maintainers"],
            [{"name": "Test Maintainers", "email": "test@example.com"}],
        )
        self.assertNotIn("dependencies", values["project"])
        self.assertNotIn("optional-dependencies", values["project"])
        self.assertNotIn("scripts", values["project"])
        homepage_url = "https://github.com/log2timeline/dfvfs"
        self.assertEqual(
            values["project"]["urls"],
            {"Homepage": homepage_url, "Repository": homepage_url},
        )
        self.assertEqual(values["tool"]["l2tdevtools"]["status"], "beta")
        self.assertNotIn("package-data", values["tool"]["setuptools"])
        self.assertEqual(values["tool"]["docformatter"]["non-cap"], [])

    def testWriteProjectContent(self):
        """Tests the Write function with a project directory."""
        pyproject_toml = "\n".join(
            [
                "[project]",
                'requires-python = ">=3.12"',
                "[tool.docformatter]",
                'non-cap = ["dfVFS", "macOS"]',
            ]
        )
        with self.assertLogs(level=logging.WARNING):
            values = self._Write(
                "plaso",
                pyproject_toml=pyproject_toml,
                dependencies_data="[a]\nminimum_version: 1.0\n",
                paths=[
                    "plaso/data/a.yaml",
                    "plaso/data/b.yaml",
                    "plaso/c.yaml",
                    "plaso/scripts/b_tool.py",
                    "plaso/scripts/a_tool.py",
                    "plaso/scripts/__init__.py",
                    "docs/",
                    "tools/tool.py",
                    "README.md",
                ],
            )

        self.assertEqual(values["project"]["requires-python"], ">=3.12")
        self.assertEqual(values["tool"]["black"]["target-version"], ["py312"])
        self.assertEqual(values["tool"]["docformatter"]["non-cap"], ["dfVFS", "macOS"])
        self.assertEqual(values["project"]["readme"], "README.md")
        self.assertEqual(values["project"]["dependencies"], ["a >= 1.0"])
        self.assertEqual(
            values["project"]["scripts"],
            {
                "a_tool": "plaso.scripts.a_tool:Main",
                "b_tool": "plaso.scripts.b_tool:Main",
            },
        )
        self.assertEqual(
            values["project"]["urls"]["Documentation"],
            "https://plaso.readthedocs.io/en/latest",
        )
        self.assertEqual(
            values["tool"]["setuptools"]["package-data"],
            {"plaso": ["*.yaml", "data/*.*"]},
        )

    def testWriteKnowledgeBase(self):
        """Tests the Write function with a knowledge base project."""
        values = self._Write("winreg-kb", paths=["winregrc/data/a.yaml"])

        self.assertEqual(values["project"]["name"], "winregrc")
        self.assertEqual(
            values["tool"]["setuptools"]["package-data"],
            {"winregrc": ["data/*.yaml"]},
        )


if __name__ == "__main__":
    unittest.main()
