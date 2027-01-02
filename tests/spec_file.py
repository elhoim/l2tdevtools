#!/usr/bin/env python3
"""Tests for the RPM spec file generator."""

import io
import os
import re
import unittest

from l2tdevtools import projects
from l2tdevtools import spec_file

from tests import test_lib

_DATA_PATH = os.path.join(test_lib.L2TDEVTOOLS_PATH, "data")

_CONFIGURATION = {
    "description": "Long description",
    "license": "Apache-2.0",
    "name": "test",
    "summary": "Test project",
    "url": "https://example.com",
    "vendor": "Test <test@example.com>",
    "version": "1.0",
}


def _CreateProjectDefinition(**attributes):
    """Creates a project definition for testing.

    Args:
      attributes (dict[str, object]): attributes of the project definition.

    Returns:
      ProjectDefinition: project definition.
    """
    project_definition = projects.ProjectDefinition("test")
    project_definition.rpm_dependencies = []
    for name, value in attributes.items():
        setattr(project_definition, name, value)

    return project_definition


class RPMSpecFileGeneratorTest(test_lib.BaseTestCase):
    """Tests for the RPM spec file generator."""

    # pylint: disable=protected-access

    def testGetBuildDefinition(self):
        """Tests the _GetBuildDefinition function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        _ = spec_file_generator
        # TODO: implement tests.

    def _Generate(
        self,
        source_files,
        project_name="test",
        source_package_filename="test-1.0.tar.gz",
        **attributes,
    ):
        """Generates a spec file for a source directory.

        Args:
          source_files (dict[str, str]): content of the files in the source
              directory, where "/" is used as path separator.
          project_name (Optional[str]): name of the project.
          source_package_filename (Optional[str]): name of the source package.
          attributes (dict[str, object]): attributes of the project definition.

        Returns:
          str: content of the spec file.
        """
        spec_file_generator = spec_file.RPMSpecFileGenerator(_DATA_PATH)
        project_definition = _CreateProjectDefinition(**attributes)

        with test_lib.TempWorkingDirectory():
            os.mkdir("source")
            for path, data in source_files.items():
                test_lib.CreateTestFile(os.path.join("source", *path.split("/")), data)

            result = spec_file_generator.Generate(
                project_definition,
                "source",
                source_package_filename,
                project_name,
                "1.0",
                "test.spec",
            )
            self.assertTrue(result)

            return test_lib.ReadTestFile("test.spec")

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testGenerateFromProjectDefinition(self):
        """Tests Generate with the values of the project definition."""
        spec_data = self._Generate(
            {
                "LICENSE": "",
                "LICENSE.txt": "",
                "README": "",
                "CHANGES": "",
                "__init__.py": "",
                "test/__init__.py": "__version__ = '2.0'\n",
                "dependencies.ini": "[dfvfs]\nrpm_name: python3-dfvfs\n",
                "scripts/tool.py": "",
            },
            architecture_dependent=True,
            description_long="Long description",
            description_short="Short\ndescription",
            homepage_url="https://example.com",
            license="Apache-2.0",
            maintainer="Test <test@example.com>",
            rpm_build_dependencies=["zlib-devel"],
            setup_name="test-setup",
        )
        expected_header = "\n".join(
            [
                "Name: test",
                "Version: 2.0",
                "Release: 1",
                "Group: Development/Libraries",
                "License: Apache-2.0",
                "Summary: Short description",
                "Url: https://example.com",
                "Vendor: Test <test@example.com>",
                "Source0: test-setup-%{version}.tar.gz",
                "BuildRequires: python3-devel, pyproject-rpm-macros, python3-pip, "
                "python3-setuptools, python3-wheel, gcc, zlib-devel",
                "",
            ]
        )
        self.assertTrue(spec_data.startswith(expected_header))
        self.assertIn("%description\nLong description\n\n", spec_data)
        self.assertIn(
            "%package -n python3-%{name}\nRequires: python3-dfvfs\n"
            "Summary: Python 3 module of Short description\n",
            spec_data,
        )
        self.assertIn(
            "%package -n %{name}-tools\nRequires: python3-test >= %{version}\n",
            spec_data,
        )
        self.assertIn("%autosetup -p1 -n test-setup-%{version}\n", spec_data)
        self.assertIn(
            "%files -n python3-%{name}\n%license LICENSE\n%doc CHANGES README\n"
            "%{_libdir}/python3*/site-packages/test_setup\n",
            spec_data,
        )
        self.assertIn("%files -n %{name}-tools\n%{_bindir}/*\n", spec_data)
        self.assertNotIn("%exclude", spec_data)
        self.assertNotIn("BuildArch", spec_data)

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testGenerateFromPyprojectToml(self):
        """Tests Generate with the values of pyproject.toml."""
        pyproject_toml = "\n".join(
            [
                "[project]",
                'version = "3.0"',
                'description = "From pyproject"',
                'license = { text = "MIT" }',
                'maintainers = [{ name = "Test", email = "test@example.com" }]',
                "[project.urls]",
                'Homepage = "https://example.com/pyproject"',
                "[project.scripts]",
                'tool = "test.tool:Main"',
            ]
        )
        spec_data = self._Generate(
            {"pyproject.toml": pyproject_toml},
            project_name="pbr",
            source_package_filename="pbr-3.0.zip",
        )
        for line in (
            "Name: pbr",
            "Version: 3.0",
            "License: MIT",
            "Summary: From pyproject",
            "Url: https://example.com/pyproject",
            "Vendor: Test <test@example.com>",
            "Source0: %{name}-%{version}.zip",
            "BuildArch: noarch",
            "%files -n %{name}-tools",
            "%exclude %{_bindir}/*",
            "%{python3_sitelib}/pbr",
        ):
            self.assertIn(f"{line:s}\n", spec_data)

        self.assertNotIn("Requires: python3-dfvfs", spec_data)
        self.assertNotIn("%license", spec_data)
        self.assertNotIn("%doc", spec_data)

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testGenerateFromSetupCfg(self):
        """Tests Generate with the values of setup.cfg and package names."""
        setup_cfg = "\n".join(
            [
                "[metadata]",
                "version = 4.0",
                "license = BSD",
                "long_description = From setup.cfg",
                "description = Summary from setup.cfg",
                "url = https://example.com/setup",
                "maintainer = Maintainer",
            ]
        )
        for attributes in (
            {"srpm_name": "python-other", "rpm_name": "ignored"},
            {"rpm_name": "other"},
        ):
            spec_data = self._Generate(
                {"setup.cfg": setup_cfg, "tools/tool.py": ""}, **attributes
            )
            for line in (
                "Version: 4.0",
                "License: BSD",
                "Summary: Summary from setup.cfg",
                "Url: https://example.com/setup",
                "Vendor: Maintainer",
                "%package -n python3-other",
                "%files -n python3-other",
            ):
                self.assertIn(f"{line:s}\n", spec_data)

            self.assertIn("%description\nFrom setup.cfg\n", spec_data)
            self.assertIn("%files -n %{name}-tools\n", spec_data)

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testGenerateVersionFromInitPy(self):
        """Tests Generate with the version of __init__.py."""
        attributes = {
            "description_long": "Long",
            "description_short": "Short",
            "homepage_url": "url",
            "license": "license",
            "maintainer": "maintainer",
        }
        spec_data = self._Generate(
            {"test/__init__.py": 'NAME = "test"\n__version__ = "5.0"\n'}, **attributes
        )
        self.assertIn("Version: 5.0\n", spec_data)
        self.assertNotIn("-tools", spec_data)

        with self.assertRaisesRegex(ValueError, "version"):
            self._Generate(
                {"test/__init__.py": "__version__ = VERSION\n"}, **attributes
            )

    def testGenerateMissingConfiguration(self):
        """Tests Generate with missing configuration values."""
        with self.assertRaisesRegex(ValueError, "Missing configuration value"):
            self._Generate({})

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testGenerateFromTemplate(self):
        """Tests Generate with a spec file template."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("data")
        project_definition = _CreateProjectDefinition(rpm_template_spec="test.spec")

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile(
                os.path.join("data", "rpm_templates", "test.spec"),
                "{version}|{rpm_requires}|{date_time}",
            )
            for source_files, expected_requires in (
                ({}, ""),
                (
                    {"dependencies.ini": "[b]\n[a]\nrpm_name: python3-a\n"},
                    "python3-a, b",
                ),
            ):
                os.makedirs("source", exist_ok=True)
                for path, data in source_files.items():
                    test_lib.CreateTestFile(os.path.join("source", path), data)

                result = spec_file_generator.Generate(
                    project_definition, "source", "test.tar.gz", "test", "1.0", "out"
                )
                self.assertTrue(result)

                version, requires, date_time = test_lib.ReadTestFile("out").split("|")
                self.assertEqual(version, "1.0")
                self.assertEqual(
                    sorted(requires.split(", ")), sorted(expected_requires.split(", "))
                )
                self.assertRegex(date_time, r"^\w+ \w+ [ \d]\d \d{4}$")

    def testGetDocumentationFilesDefinition(self):
        """Tests the _GetDocumentationFilesDefinition function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        with test_lib.TempWorkingDirectory() as temp_directory:
            definition = spec_file_generator._GetDocumentationFilesDefinition(
                temp_directory
            )
            self.assertEqual(definition, "")

            test_lib.CreateTestFile("README.md")
            # Use names of which no case variant is supported, since the file system
            # can be case-insensitive.
            test_lib.CreateTestFile("CHANGES")
            definition = spec_file_generator._GetDocumentationFilesDefinition(
                temp_directory
            )
            self.assertEqual(definition, "%doc CHANGES README.md\n")

    def testGetInstallDefinition(self):
        """Tests the _GetInstallDefinition function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        definition = spec_file_generator._GetInstallDefinition("test")
        lines = definition.split("\n")
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[0], "%py3_install")

        for project_name, expected_line in (
            ("astroid", "rm -rf %{buildroot}%{python3_sitelib}/astroid/tests"),
            ("pylint", "rm -rf %{buildroot}%{python3_sitelib}/pylint/test"),
        ):
            definition = spec_file_generator._GetInstallDefinition(project_name)
            self.assertEqual(definition.split("\n")[3], expected_line)

    def testGetLicenseFileDefinition(self):
        """Tests the _GetLicenseFileDefinition function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        with test_lib.TempWorkingDirectory() as temp_directory:
            definition = spec_file_generator._GetLicenseFileDefinition(temp_directory)
            self.assertEqual(definition, "")

            test_lib.CreateTestFile("LICENSE.txt")
            definition = spec_file_generator._GetLicenseFileDefinition(temp_directory)
            self.assertEqual(definition, "%license LICENSE.txt\n")

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testWriteChangeLog(self):
        """Tests the _WriteChangeLog function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")
        output_file_object = io.StringIO()

        spec_file_generator._WriteChangeLog(output_file_object, "1.0")

        output = re.sub(
            r"\* .+ log2timeline",
            "* DATE log2timeline",
            output_file_object.getvalue(),
        )
        self.assertEqual(
            output,
            "%changelog\n* DATE log2timeline development team "
            "<log2timeline-dev@googlegroups.com> 1.0-1\n- Auto-generated\n",
        )

    def testWriteDataPackage(self):
        """Tests the _WriteDataPackageDefinition and Files functions."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")
        output_file_object = io.StringIO()

        spec_file_generator._WriteDataPackageDefinition(
            output_file_object, _CONFIGURATION
        )
        self.assertEqual(
            output_file_object.getvalue(),
            "%package -n %{name}-data\nSummary: Data files for Test project\n\n"
            "%description -n %{name}-data\nLong description\n",
        )

        output_file_object = io.StringIO()
        spec_file_generator._WriteDataPackageFiles(output_file_object)
        self.assertTrue(
            output_file_object.getvalue().startswith("%files -n %{name}-data\n")
        )
        self.assertTrue(
            output_file_object.getvalue().endswith("%{_datadir}/%{name}/*\n")
        )

    def testSplitRequires(self):
        """Tests the _SplitRequires function."""
        spec_file_generator = spec_file.RPMSpecFileGenerator("")

        requires_list = spec_file_generator._SplitRequires(
            "Requires: libbde, liblnk >= 20190520"
        )

        self.assertEqual(requires_list, ["libbde", "liblnk >= 20190520"])

        requires_list = spec_file_generator._SplitRequires(
            "Requires: libbde liblnk >= 20190520"
        )

        self.assertEqual(requires_list, ["libbde", "liblnk >= 20190520"])

        requires_list = spec_file_generator._SplitRequires(
            "Requires: liblnk >= 20190520 libbde"
        )

        self.assertEqual(requires_list, ["libbde", "liblnk >= 20190520"])

        requires_list = spec_file_generator._SplitRequires(None)
        self.assertEqual(requires_list, [])

        with self.assertRaises(ValueError):
            spec_file_generator._SplitRequires("Bogus")

    @unittest.skipIf(os.name == "nt", "the change log date format requires POSIX")
    def testGenerateVersionFromPKGInfo(self):
        """Tests Generate with the version of PKG-INFO."""
        spec_data = self._Generate(
            {"PKG-INFO": "Name: test\nVersion: 6.0\nSummary: Test\n"},
            description_long="Long",
            description_short="Short",
            homepage_url="url",
            license="license",
            maintainer="maintainer",
        )
        self.assertIn("\nVersion: 6.0\n", spec_data)
        self.assertIn(" 6.0-1\n- Auto-generated\n", spec_data)


if __name__ == "__main__":
    unittest.main()
