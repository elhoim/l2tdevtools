#!/usr/bin/env python3
"""Tests for the git helper."""

import os
import unittest

from l2tdevtools.review_helpers import git

from tests import test_lib
from tests.review_helpers import test_lib as review_test_lib

_REPO_URL = "https://github.com/log2timeline/test.git"


class _TestGitHelper(git.GitHelper):
    """Git helper that does not run commands."""

    def __init__(self, command_runner, *args):
        """Initializes a git helper.

        Args:
          command_runner (TestCommandRunner): command runner.
          args (list[object]): arguments of the base class.
        """
        super().__init__(*args)
        self._command_runner = command_runner

    def RunCommand(self, command):
        """Records a command.

        Args:
          command (str): command to run.

        Returns:
          tuple[int, str, str]: exit code, output that was written to stdout
              and stderr.
        """
        return self._command_runner.RunCommand(command)


def _CreateHelper(outputs=None, exit_codes=None):
    """Creates a git helper that does not run commands.

    Args:
      outputs (Optional[dict[str, str]]): output per command.
      exit_codes (Optional[dict[str, int]]): exit code per command.

    Returns:
      tuple[GitHelper, TestCommandRunner]: git helper and command runner.
    """
    runner = review_test_lib.TestCommandRunner(outputs=outputs, exit_codes=exit_codes)
    return _TestGitHelper(runner, _REPO_URL), runner


class GitHelperTest(test_lib.BaseTestCase):
    """Tests the git helper."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests that the helper can be initialized."""
        helper = git.GitHelper("https://github.com/log2timeline/l2tdevtools.git")
        self.assertIsNotNone(helper)

    def testAddPath(self):
        """Tests the AddPath function."""
        helper, runner = _CreateHelper()
        self.assertTrue(helper.AddPath("path"))
        self.assertEqual(runner.commands, ["git add -A path"])

        helper, _ = _CreateHelper(exit_codes={"git add -A path": 1})
        self.assertFalse(helper.AddPath("path"))

    def testBranches(self):
        """Tests the CheckHasBranch and GetActiveBranch functions."""
        helper, _ = _CreateHelper(outputs={"git branch": "  main\n* feature\n"})
        self.assertTrue(helper.CheckHasBranch("main"))
        self.assertTrue(helper.CheckHasBranch("feature"))
        self.assertFalse(helper.CheckHasBranch("bogus"))
        self.assertEqual(helper.GetActiveBranch(), "feature")

        helper, _ = _CreateHelper(outputs={"git branch": "  main\n"})
        self.assertIsNone(helper.GetActiveBranch())

        helper, _ = _CreateHelper(exit_codes={"git branch": 1})
        self.assertFalse(helper.CheckHasBranch("main"))
        self.assertFalse(helper.GetActiveBranch())

    def testRemotes(self):
        """Tests the functions that use the git remotes."""
        output = f"origin\t{_REPO_URL:s} (fetch)\nupstream\t{_REPO_URL:s} (fetch)\n"
        helper, runner = _CreateHelper(outputs={"git remote -v": output})
        self.assertEqual(helper.GetRemoteOrigin(), _REPO_URL)
        self.assertTrue(helper.CheckHasProjectOrigin())
        self.assertTrue(helper.CheckHasProjectUpstream())

        # The remotes are retrieved once.
        self.assertEqual(runner.commands, ["git remote -v"])

        output = f"origin\t{_REPO_URL[:-4]:s} (fetch)\n"
        helper, _ = _CreateHelper(outputs={"git remote -v": output})
        self.assertTrue(helper.CheckHasProjectOrigin())
        self.assertFalse(helper.CheckHasProjectUpstream())

        for output in ("origin\tother (fetch)\n", "origin\tother\n", ""):
            helper, _ = _CreateHelper(outputs={"git remote -v": output})
            self.assertFalse(helper.CheckHasProjectOrigin())

        helper, _ = _CreateHelper(exit_codes={"git remote -v": 1})
        self.assertIsNone(helper.GetRemoteOrigin())

    def testCheckHasUncommittedChanges(self):
        """Tests the CheckHasUncommittedChanges function."""
        helper, _ = _CreateHelper(outputs={"git status -s": " M file\n"})
        self.assertTrue(helper.CheckHasUncommittedChanges())

        helper, _ = _CreateHelper()
        self.assertFalse(helper.CheckHasUncommittedChanges())

        helper, _ = _CreateHelper(exit_codes={"git status -s": 1})
        self.assertFalse(helper.CheckHasUncommittedChanges())

    def testCheckSynchronizedWithUpstream(self):
        """Tests the CheckSynchronizedWithUpstream function."""
        log_command = "git log HEAD..upstream/main --oneline"

        for outputs, exit_codes, expected_result in (
            ({}, {}, True),
            ({log_command: "abc Change\n"}, {}, False),
            ({}, {log_command: 1}, False),
            ({}, {"git fetch upstream": 1}, False),
        ):
            helper, _ = _CreateHelper(outputs=outputs, exit_codes=exit_codes)
            self.assertEqual(helper.CheckSynchronizedWithUpstream(), expected_result)

    def testDropUncommittedChanges(self):
        """Tests the DropUncommittedChanges function."""
        helper, runner = _CreateHelper()
        helper.DropUncommittedChanges()
        self.assertEqual(runner.commands, ["git stash", "git stash drop"])

    def testGetChangedFiles(self):
        """Tests the GetChangedFiles and GetChangedPythonFiles functions."""
        changed_files = [
            "module.py",
            "README",
            "module_pb2.py",
            "deleted.py",
            "data/file.py",
            "docs/file.py",
            "test_data/file.py",
            os.path.join("l2tdevtools", "lib", "upload.py"),
        ]
        helper, runner = _CreateHelper(
            outputs={"git ls-files": "\n".join(changed_files)}
        )
        self.assertEqual(helper.GetChangedFiles(), changed_files)

        with test_lib.TempWorkingDirectory():
            for path in changed_files:
                if path != "deleted.py":
                    test_lib.CreateTestFile(path)

            self.assertEqual(helper.GetChangedPythonFiles(), ["module.py"])

        helper.GetChangedFiles(diffbase="main")
        self.assertEqual(runner.commands[-1], "git diff --name-only main")

        helper, _ = _CreateHelper(exit_codes={"git ls-files": 1})
        self.assertEqual(helper.GetChangedFiles(), [])

    def testGetLastCommitMessage(self):
        """Tests the GetLastCommitMessage function."""
        output = "commit a\nAuthor: b\nDate: c\n\n    Message\n"
        helper, _ = _CreateHelper(outputs={"git log -1": output})
        self.assertEqual(helper.GetLastCommitMessage(), "Message")

        helper, _ = _CreateHelper(outputs={"git log -1": "commit a\n"})
        self.assertIsNone(helper.GetLastCommitMessage())

        helper, _ = _CreateHelper(exit_codes={"git log -1": 1})
        self.assertIsNone(helper.GetLastCommitMessage())

    def testPullAndPush(self):
        """Tests the PullFromFork, PushToOrigin and SwitchToMainBranch functions."""
        for method_name, arguments, command in (
            ("PullFromFork", ["url", "branch"], "git pull --squash url branch"),
            ("PushToOrigin", ["branch"], "git push --set-upstream origin branch"),
            (
                "PushToOrigin",
                ["branch", True],
                "git push -f --set-upstream origin branch",
            ),
            ("SwitchToMainBranch", [], "git checkout main"),
        ):
            for exit_code in (0, 1):
                helper, runner = _CreateHelper(exit_codes={command: exit_code})
                result = getattr(helper, method_name)(*arguments)

                self.assertEqual(result, exit_code == 0)
                self.assertEqual(runner.commands, [command])

    def testRemoveFeatureBranch(self):
        """Tests the RemoveFeatureBranch function."""
        helper, runner = _CreateHelper()
        helper.RemoveFeatureBranch("main")
        self.assertEqual(runner.commands, [])

        helper.RemoveFeatureBranch("feature")
        self.assertEqual(
            runner.commands,
            ["git push origin --delete feature", "git branch -D feature"],
        )

    def testSynchronize(self):
        """Tests the SynchronizeWithOrigin and Upstream functions."""
        for method_name, commands in (
            (
                "SynchronizeWithOrigin",
                ["git fetch origin", "git pull --no-edit origin main"],
            ),
            (
                "SynchronizeWithUpstream",
                [
                    "git fetch upstream",
                    "git pull --no-edit --rebase upstream main",
                    "git push",
                ],
            ),
        ):
            helper, runner = _CreateHelper()
            self.assertTrue(getattr(helper, method_name)())
            self.assertEqual(runner.commands, commands)

            for index, command in enumerate(commands):
                helper, runner = _CreateHelper(exit_codes={command: 1})
                self.assertFalse(getattr(helper, method_name)())
                self.assertEqual(runner.commands, commands[: index + 1])


if __name__ == "__main__":
    unittest.main()
