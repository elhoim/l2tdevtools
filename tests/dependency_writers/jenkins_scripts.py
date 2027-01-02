#!/usr/bin/env python3
"""Tests for the end-to-end tests script files writer."""

import os
import unittest

from l2tdevtools import dependencies
from l2tdevtools.dependency_writers import jenkins_scripts
from l2tdevtools.helpers import project
from tests import test_lib
from tests.dependency_writers import test_lib as writers_test_lib


class LinuxRunEndToEndTestsScriptWriterTest(test_lib.BaseTestCase):
    """Tests the Linux run end-to-end test script file writer."""

    def testInitialize(self):
        """Tests the __init__ function."""
        l2tdevtools_path = "/fake/l2tdevtools/"
        project_definition = project.ProjectHelper(l2tdevtools_path)
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        writer = jenkins_scripts.LinuxRunEndToEndTestsScriptWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class RunPython3EndToEndTestsScriptWriterTest(test_lib.BaseTestCase):
    """Tests the run end-to-end test script file writer."""

    def testInitialize(self):
        """Tests the __init__ function."""
        l2tdevtools_path = "/fake/l2tdevtools/"
        project_definition = project.ProjectHelper(l2tdevtools_path)
        dependencies_file = self._GetTestFilePath(["dependencies.ini"])
        test_dependencies_file = self._GetTestFilePath(["test_dependencies.ini"])
        dependency_helper = dependencies.DependencyHelper(
            dependencies_file=dependencies_file,
            test_dependencies_file=test_dependencies_file,
        )

        writer = jenkins_scripts.RunPython3EndToEndTestsScriptWriter(
            l2tdevtools_path, project_definition, dependency_helper
        )
        self.assertIsNotNone(writer)


class JenkinsScriptWritersWriteTest(test_lib.BaseTestCase):
    """Tests the Write functions of the Jenkins script writers."""

    def testWriteLinuxRunEndToEndTests(self):
        """Tests the Write function of the run_end_to_end_tests.sh writer."""
        for project_name, module_name in (("plaso", "plaso"), ("test-kb", "testrc")):
            file_content = writers_test_lib.WriteFile(
                jenkins_scripts.LinuxRunEndToEndTestsScriptWriter,
                writers_test_lib.CreateProjectDefinition(project_name),
            )
            scripts_directory = os.path.join(module_name, "scripts")
            self.assertIn(f"--scripts-directory {scripts_directory:s} ", file_content)
            self.assertIn(f'="{project_name:s}-out";', file_content)

    def testWriteRunPython3EndToEndTests(self):
        """Tests the Write function of the run_end_to_end_tests_py3.sh writer."""
        file_content = writers_test_lib.WriteFile(
            jenkins_scripts.RunPython3EndToEndTestsScriptWriter,
            writers_test_lib.CreateProjectDefinition("plaso"),
        )
        self.assertIn(
            "./config/linux/ubuntu_install_plaso.sh include-test", file_content
        )


if __name__ == "__main__":
    unittest.main()
