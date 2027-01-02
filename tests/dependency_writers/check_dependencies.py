#!/usr/bin/env python3
"""Tests for the check_dependencies script writer."""

import unittest

from l2tdevtools.dependency_writers import check_dependencies

from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class CheckDependenciesWriterTest(test_lib.BaseTestCase):
    """Tests the check dependencies script writer."""

    def testWrite(self):
        """Tests the Write function."""
        for project_name, has_url in (("dfvfs", False), ("plaso", True)):
            file_content = writers_test_lib.WriteFile(
                check_dependencies.CheckDependenciesWriter,
                writers_test_lib.CreateProjectDefinition(project_name),
            )
            self.assertIn("CheckDependencies", file_content)
            self.assertEqual(
                f"https://{project_name:s}.readthedocs.io" in file_content, has_url
            )


if __name__ == "__main__":
    unittest.main()
