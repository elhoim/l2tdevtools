#!/usr/bin/env python3
"""Tests for the script to update dependencies in configuration files."""

import importlib
import logging
import os
import unittest

from tests import test_lib

update_dependencies = importlib.import_module("tools.update-dependencies")


class UpdateDependenciesTest(test_lib.BaseTestCase):
    """Tests for the script to update dependencies."""

    _PYPROJECT_TOML = "\n".join(
        [
            "[project]",
            'name = "dfvfs"',
            'description = "Test project"',
            'maintainers = [{ name = "Test", email = "test@example.com" }]',
            "[project.urls]",
            'Homepage = "https://github.com/log2timeline/dfvfs"',
            "[tool.l2tdevtools]",
            'name = "dfVFS"',
            'status = "beta"',
            'description = "Long description"',
        ]
    )

    def testMain(self):
        """Tests the Main function."""
        removed_files = [
            ".travis.yml",
            os.path.join("config", "linux", "gift_ppa_install.sh"),
        ]

        with test_lib.TempWorkingDirectory():
            os.mkdir("dfvfs")
            os.chdir("dfvfs")
            test_lib.CreateTestFile("pyproject.toml", self._PYPROJECT_TOML)
            test_lib.CreateTestFile("dependencies.ini", "[xattr]\n")
            for path in [
                "tox.ini",
                os.path.join("utils", "dependencies.py"),
                *removed_files,
            ]:
                test_lib.CreateTestFile(path, "old")

            with self.assertNoLogs(level=logging.ERROR):
                exit_code, _ = test_lib.RunMain(update_dependencies, [])

            self.assertEqual(exit_code, 0)

            # These files are always written.
            self.assertIn("/dfvfs.egg-info\n", test_lib.ReadTestFile(".gitignore"))
            self.assertIn(
                "extension-pkg-allow-list=xattr\n",
                test_lib.ReadTestFile(".pylintrc"),
            )
            self.assertIn('"xattr', test_lib.ReadTestFile("pyproject.toml"))

            # Other files are only written if they exist.
            self.assertIn("[testenv", test_lib.ReadTestFile("tox.ini"))
            self.assertFalse(os.path.exists(".readthedocs.yaml"))

            utils_data = test_lib.ReadTestFile(os.path.join("utils", "dependencies.py"))
            source_data = test_lib.ReadTestFile(
                os.path.join(
                    test_lib.L2TDEVTOOLS_PATH, "l2tdevtools", "dependencies.py"
                )
            )
            self.assertTrue(source_data.startswith(utils_data))
            self.assertIn("def CheckTestDependencies", utils_data)
            self.assertNotIn("def _FormatDPKGDepends", utils_data)

            for path in removed_files:
                self.assertFalse(os.path.exists(path))

    def testRunScript(self):
        """Tests running the script as a program."""
        with test_lib.TempWorkingDirectory():
            os.mkdir("dfvfs")
            os.chdir("dfvfs")
            test_lib.CreateTestFile("pyproject.toml", self._PYPROJECT_TOML)
            test_lib.CreateTestFile("dependencies.ini", "[xattr]\n")

            exit_code, _ = test_lib.RunScript("update-dependencies.py", [])

            self.assertTrue(os.path.isfile(".gitignore"))

        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
