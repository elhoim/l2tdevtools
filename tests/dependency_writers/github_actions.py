#!/usr/bin/env python3
"""Tests for the GitHub actions workflow file writers."""

import os
import unittest

from l2tdevtools.dependency_writers import github_actions

from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib

_DEPENDENCIES = """\
[snappy]
dpkg_name: python3-snappy
l2tbinaries_name: python-snappy
[xattr]
dpkg_name: python3-xattr
rpm_name: pyxattr
[yara]
dpkg_name: python3-yara
"""

_TEST_DEPENDENCIES = """\
[pbr]
dpkg_name: python3-pbr
rpm_name: python3-pbr
"""


def _ReadTemplate(filename):
    """Reads a GitHub actions template file.

    Args:
      filename (str): name of the template file.

    Returns:
      str: content of the template file.
    """
    path = os.path.join(
        test_lib.L2TDEVTOOLS_PATH,
        "data",
        "templates",
        "github_actions",
        filename,
    )
    return test_lib.ReadTestFile(path)


class GitHubActionsWritersTest(test_lib.BaseTestCase):
    """Tests the GitHub actions workflow file writers."""

    def _Write(self, writer_class, project_name="test", **kwargs):
        """Runs a writer.

        Args:
          writer_class (type): writer class.
          project_name (Optional[str]): name of the project.
          kwargs (dict[str, object]): keyword arguments of WriteFile.

        Returns:
          str: content of the output file.
        """
        kwargs.setdefault("dependencies_data", _DEPENDENCIES)
        kwargs.setdefault("test_dependencies_data", _TEST_DEPENDENCIES)
        return writers_test_lib.WriteFile(
            writer_class,
            writers_test_lib.CreateProjectDefinition(project_name),
            **kwargs,
        )

    def testWriteStaticFiles(self):
        """Tests the Write function of writers of files without variables."""
        for writer_class, template_filename in (
            (github_actions.GitHubActionsBuildWheelYmlWriter, "build_wheel.yml"),
            (github_actions.GitHubActionsTestMacOSYmlWriter, "test_macos.yml"),
        ):
            file_content = self._Write(writer_class)
            expected_content = _ReadTemplate(template_filename).replace("$$", "$")
            self.assertEqual(file_content, expected_content)

    def testWriteUbuntuFiles(self):
        """Tests the Write function of the Ubuntu test workflows."""
        for writer_class in (
            github_actions.GitHubActionsTestDocsYmlWriter,
            github_actions.GitHubActionsTestToxYmlWriter,
        ):
            file_content = self._Write(writer_class)

            self.assertIn(
                "python3-pbr python3-pip python3-setuptools python3-snappy "
                "python3-xattr python3-yara tox",
                file_content,
            )
            self.assertIn(
                "libffi-dev libsnappy-dev libssl-dev pkg-config", file_content
            )

    def testWriteTestDockerYml(self):
        """Tests the Write function of the test_docker.yml writer."""
        file_content = self._Write(github_actions.GitHubActionsTestDockerYmlWriter)

        self.assertIn(
            "build-essential python3 python3-build python3-dev python3-pbr "
            "python3-pip python3-setuptools python3-snappy python3-venv "
            "python3-wheel python3-xattr python3-yara",
            file_content,
        )
        self.assertIn(
            "@development-tools python3 python3-build python3-devel python3-pbr "
            "python3-setuptools python3-wheel pyxattr snappy yara",
            file_content,
        )

    def testWriteLintYml(self):
        """Tests the Write function of the lint.yml writer."""
        for project_name, paths, has_yamllint in (
            ("test", (), False),
            ("test", ("data/", "test/module.py"), False),
            ("test", ("data/a.yaml",), True),
            ("winreg-kb", ("winregrc/data/a.yaml",), True),
            ("l2tdevtools", ("data/a.yaml",), False),
        ):
            file_content = self._Write(
                github_actions.GitHubActionsLintYmlWriter,
                project_name=project_name,
                paths=paths,
            )
            self.assertIn("libsnappy-dev", file_content)
            self.assertIn("python3-pip python3-setuptools", file_content)
            self.assertEqual("yamllint" in file_content, has_yamllint, paths)

    def testWriteTestWindowsYml(self):
        """Tests the Write function of the test_windows.yml writer."""
        template_filenames = []

        class TestWriter(github_actions.GitHubActionsTestWindowsYmlWriter):
            """Writer that records the template file that is read."""

            def _ReadTemplateFile(self, filename):
                """Reads a template file and records its name.

                Args:
                  filename (str): path of the template file.

                Returns:
                  string.Template: template.
                """
                template_filenames.append(os.path.basename(filename))
                return super()._ReadTemplateFile(filename)

        for kwargs, expected_filename in (
            ({}, "test_windows-with_dependencies.yml"),
            (
                {"dependencies_data": "", "test_dependencies_data": ""},
                "test_windows.yml",
            ),
        ):
            file_content = self._Write(TestWriter, **kwargs)

            self.assertEqual(template_filenames.pop(), expected_filename)
            self.assertEqual(
                file_content, _ReadTemplate(expected_filename).replace("$$", "$")
            )


if __name__ == "__main__":
    unittest.main()
