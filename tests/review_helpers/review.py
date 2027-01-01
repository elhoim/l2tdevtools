#!/usr/bin/env python3
"""Tests for the review helper."""

import os
import sys
import unittest

from l2tdevtools.review_helpers import pylint
from l2tdevtools.review_helpers import review

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


class _TestGitHelper:
    """Git helper for testing.

    Attributes:
      calls (list[tuple]): calls that change the repository or list files.
    """

    def __init__(
        self,
        active_branch="feature",
        has_branch=True,
        has_uncommitted_changes=False,
        has_upstream=True,
        synchronizes=True,
    ):
        """Initializes a git helper.

        Args:
          active_branch (Optional[str]): name of the active branch.
          has_branch (Optional[bool]): True if the feature branch exists.
          has_uncommitted_changes (Optional[bool]): True if there are uncommitted
              changes.
          has_upstream (Optional[bool]): True if there is an upstream remote.
          synchronizes (Optional[bool]): result of SynchronizeWithUpstream.
        """
        super().__init__()
        self._active_branch = active_branch
        self._has_branch = has_branch
        self._has_uncommitted_changes = has_uncommitted_changes
        self._has_upstream = has_upstream
        self._synchronizes = synchronizes
        self.calls = []

    # pylint: disable=invalid-name,unused-argument

    def CheckHasBranch(self, branch):
        """Checks if there is a branch.

        Args:
          branch (str): name of the branch.

        Returns:
          bool: fixed result.
        """
        return self._has_branch

    def CheckHasProjectUpstream(self):
        """Checks if there is an upstream remote.

        Returns:
          bool: fixed result.
        """
        return self._has_upstream

    def CheckHasUncommittedChanges(self):
        """Checks if there are uncommitted changes.

        Returns:
          bool: fixed result.
        """
        return self._has_uncommitted_changes

    def GetActiveBranch(self):
        """Retrieves the active branch.

        Returns:
          str: name of the active branch.
        """
        return self._active_branch

    def GetChangedPythonFiles(self, diffbase=None):
        """Retrieves the changed Python files.

        Args:
          diffbase (Optional[str]): name of the branch to compare with.

        Returns:
          list[str]: fixed paths.
        """
        self.calls.append(("GetChangedPythonFiles", diffbase))
        return ["module.py"]

    def RemoveFeatureBranch(self, branch):
        """Removes a feature branch.

        Args:
          branch (str): name of the branch.
        """
        self.calls.append(("RemoveFeatureBranch", branch))

    def SwitchToMainBranch(self):
        """Switches to the main branch."""
        self.calls.append(("SwitchToMainBranch",))

    def SynchronizeWithUpstream(self):
        """Synchronizes with upstream.

        Returns:
          bool: fixed result.
        """
        self.calls.append(("SynchronizeWithUpstream",))
        return self._synchronizes


class _TestPylintHelper:
    """Stand-in for the pylint helper class."""

    MINIMUM_VERSION = "1.7.0"

    is_up_to_date = True
    passes = True

    # pylint: disable=invalid-name,unused-argument

    def CheckFiles(self, filenames, rcfile):
        """Lints files.

        Args:
          filenames (list[str]): names of the files.
          rcfile (str): path of the configuration file.

        Returns:
          bool: fixed result.
        """
        return self.passes

    def CheckUpToDateVersion(self):
        """Checks the version.

        Returns:
          bool: fixed result.
        """
        return self.is_up_to_date

    def GetRCFile(self, project_path):
        """Retrieves the configuration file.

        Args:
          project_path (str): path of the project.

        Returns:
          str: fixed path.
        """
        return "rcfile"


def _CreateHelper(
    command,
    git_helper=None,
    organization="log2timeline",
    feature_branch="feature",
    **kwargs,
):
    """Creates a review helper for testing.

    Args:
      command (str): user provided command.
      git_helper (Optional[_TestGitHelper]): git helper.
      organization (Optional[str]): GitHub organization.
      feature_branch (Optional[str]): feature branch.
      kwargs (dict[str, object]): keyword arguments of the review helper.

    Returns:
      ReviewHelper: review helper.
    """
    # pylint: disable=protected-access
    helper = review.ReviewHelper(command, ".", None, feature_branch, **kwargs)
    helper._git_helper = git_helper or _TestGitHelper()
    helper._github_organization = organization
    helper._git_repo_url = "url"
    helper._project_name = "test"
    return helper


class ReviewHelperTest(test_lib.BaseTestCase):
    """Tests the review helper."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests that the helper can be initialized."""
        helper = review.ReviewHelper(
            "test",
            ".",
            "https://github.com/log2timeline/l2tdevtools.git",
            "import",
            "upstream/main",
        )
        self.assertIsNotNone(helper)

    def testInitializeWithOrigin(self):
        """Tests the __init__ function with a GitHub origin."""
        helper = review.ReviewHelper("test", ".", "user:branch", "branch")

        self.assertEqual(helper._fork_username, "user")
        self.assertEqual(helper._fork_feature_branch, "branch")

    def testCheckLocalGitState(self):
        """Tests the CheckLocalGitState function."""
        for command, git_helper_arguments, feature_branch, expected_message in (
            ("create-pr", {"has_upstream": False}, "feature", "missing project"),
            ("close", {"has_uncommitted_changes": True}, "feature", "uncommitted"),
            ("create_pr", {"active_branch": "main"}, "feature", "active branch is"),
            ("close", {}, "main", "feature branch cannot be main"),
        ):
            helper = _CreateHelper(
                command,
                git_helper=_TestGitHelper(**git_helper_arguments),
                feature_branch=feature_branch,
            )
            result, output = test_lib.CaptureOutput(helper.CheckLocalGitState)

            self.assertFalse(result)
            self.assertIn(expected_message, output)

        # Commands that allow uncommitted changes.
        for command in ("lint", "test", "update-version"):
            git_helper = _TestGitHelper(has_uncommitted_changes=True)
            helper = _CreateHelper(command, git_helper=git_helper)
            self.assertTrue(helper.CheckLocalGitState())

        helper = _CreateHelper("create-pr")
        self.assertTrue(helper.CheckLocalGitState())
        self.assertEqual(helper._active_branch, "feature")

        # Other organizations do not require an upstream.
        git_helper = _TestGitHelper(has_upstream=False)
        helper = _CreateHelper("create-pr", git_helper=git_helper, organization="other")
        self.assertTrue(helper.CheckLocalGitState())

    def testCheckLocalGitStateSwitchesToMainBranch(self):
        """Tests that CheckLocalGitState switches to main to close."""
        for active_branch, expected_calls in (
            ("feature", [("SwitchToMainBranch",)]),
            ("main", []),
        ):
            git_helper = _TestGitHelper(active_branch=active_branch)
            helper = _CreateHelper("close", git_helper=git_helper)

            self.assertTrue(helper.CheckLocalGitState())
            self.assertEqual(git_helper.calls, expected_calls)
            self.assertEqual(helper._active_branch, "main")

    def testClose(self):
        """Tests the Close function."""
        git_helper = _TestGitHelper()
        helper = _CreateHelper("close", git_helper=git_helper)
        result, output = test_lib.CaptureOutput(helper.Close)

        self.assertTrue(result)
        self.assertEqual(output, "")
        self.assertEqual(
            git_helper.calls,
            [("RemoveFeatureBranch", "feature"), ("SynchronizeWithUpstream",)],
        )

        git_helper = _TestGitHelper(has_branch=False, synchronizes=False)
        helper = _CreateHelper("close", git_helper=git_helper)
        result, output = test_lib.CaptureOutput(helper.Close)

        self.assertTrue(result)
        self.assertIn("No such feature branch: feature", output)
        self.assertIn("unable to synchronize", output)
        self.assertEqual(git_helper.calls, [("SynchronizeWithUpstream",)])

    def testInitializeHelpers(self):
        """Tests the InitializeHelpers function."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            os.mkdir("dfvfs")
            os.chdir("dfvfs")
            test_lib.CreateTestFile(
                "dfvfs.ini",
                "[project]\nhomepage_url: https://github.com/org/dfvfs\n",
            )
            helper = review.ReviewHelper(
                "lint", os.path.join(temp_directory, "dfvfs"), None, "feature"
            )
            with self.assertLogs():
                self.assertTrue(helper.InitializeHelpers())

            self.assertEqual(helper._github_organization, "org")
            self.assertEqual(helper._git_repo_url, "https://github.com/org/dfvfs.git")
            self.assertIsNotNone(helper._git_helper)

            test_lib.CreateTestFile(
                "dfvfs.ini", "[project]\nhomepage_url: https://example.com\n"
            )
            with self.assertLogs():
                result, output = test_lib.CaptureOutput(helper.InitializeHelpers)

        self.assertFalse(result)
        self.assertIn("unable to determine GitHub organization", output)

    def testInitializeHelpersWithoutProjectName(self):
        """Tests InitializeHelpers if the project name cannot be determined."""

        class TestProjectModule:
            """Stand-in for the project module."""

            class ProjectHelper:
                """Project helper without a project name."""

                project_name = None

                def __init__(self, unused_project_path):
                    """Initializes a project helper."""

        helper = review.ReviewHelper("lint", ".", None, "feature")
        with test_lib.ReplaceAttribute(review, "project", TestProjectModule):
            result, output = test_lib.CaptureOutput(helper.InitializeHelpers)

        self.assertFalse(result)
        self.assertIn("unable to determine project name", output)

    def testLint(self):
        """Tests the Lint function."""
        for all_files, is_up_to_date, passes, expected_message in (
            (False, True, True, ""),
            (True, True, True, ""),
            (False, False, True, "pylint version 1.7.0 or later required"),
            (False, True, False, "unable to pass linter"),
        ):

            class TestPylintHelper(_TestPylintHelper):
                """Pylint helper with a fixed result."""

            TestPylintHelper.is_up_to_date = is_up_to_date
            TestPylintHelper.passes = passes

            git_helper = _TestGitHelper()
            helper = _CreateHelper("lint", git_helper=git_helper, all_files=all_files)

            with test_lib.ReplaceAttribute(pylint, "PylintHelper", TestPylintHelper):
                result, output = test_lib.CaptureOutput(helper.Lint)

            self.assertEqual(result, not expected_message)
            self.assertIn(expected_message, output)
            if is_up_to_date:
                diffbase = None if all_files else "main"
                self.assertEqual(
                    git_helper.calls, [("GetChangedPythonFiles", diffbase)]
                )

    def testLintAndTestSkipped(self):
        """Tests that Lint and Test skip commands that do not apply."""
        helper = _CreateHelper("close")
        self.assertTrue(helper.Lint())
        self.assertTrue(helper.Test())

        for command in ("lint", "test"):
            helper = _CreateHelper(command)
            helper._project_name = "l2tdocs"
            self.assertTrue(helper.Lint())
            self.assertTrue(helper.Test())

    def testTest(self):
        """Tests the Test function."""
        for exit_code, expected_message in ((0, ""), (1, "unable to pass review")):
            helper = _CreateHelper("test")
            test_subprocess = build_test_lib.TestSubprocess(
                exit_codes={"run_tests.py": exit_code}
            )
            with test_lib.ReplaceAttribute(review, "subprocess", test_subprocess):
                result, output = test_lib.CaptureOutput(helper.Test)

            self.assertEqual(result, exit_code == 0)
            self.assertIn(expected_message, output)
            self.assertEqual(
                test_subprocess.commands, [f"{sys.executable:s} run_tests.py"]
            )


if __name__ == "__main__":
    unittest.main()
