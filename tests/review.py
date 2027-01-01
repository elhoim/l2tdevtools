#!/usr/bin/env python3
"""Tests for the script to manage code reviews."""

import contextlib
import io
import os
import unittest

from tools import review

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib


def _CreateReviewHelperClass(failing_method=None):
    """Creates a stand-in for the review helper class.

    Args:
      failing_method (Optional[str]): name of the method that should fail.

    Returns:
      type: review helper class that records its calls.
    """

    class TestReviewHelper:
        """Review helper that records calls."""

        calls = []

        def __init__(self, *args, **kwargs):
            """Initializes a review helper.

            Args:
              args (list[object]): arguments.
              kwargs (dict[str, object]): keyword arguments.
            """
            self.calls.append((args, kwargs))

        def _Call(self, name):
            """Records a method call.

            Args:
              name (str): name of the method.

            Returns:
              bool: False if the method should fail.
            """
            self.calls.append(name)
            return name != failing_method

        # pylint: disable=invalid-name

        def CheckLocalGitState(self):
            """Checks the git state.

            Returns:
              bool: False if the method should fail.
            """
            return self._Call("CheckLocalGitState")

        def Close(self):
            """Closes a review.

            Returns:
              bool: False if the method should fail.
            """
            return self._Call("Close")

        def InitializeHelpers(self):
            """Initializes the helpers.

            Returns:
              bool: False if the method should fail.
            """
            return self._Call("InitializeHelpers")

        def Lint(self):
            """Lints.

            Returns:
              bool: False if the method should fail.
            """
            return self._Call("Lint")

        def Test(self):
            """Tests.

            Returns:
              bool: False if the method should fail.
            """
            return self._Call("Test")

    return TestReviewHelper


class ReviewScriptTest(test_lib.BaseTestCase):
    """Tests for the script to manage code reviews."""

    _METHODS = ["InitializeHelpers", "CheckLocalGitState", "Lint", "Test"]

    def _Run(self, arguments, failing_method=None, has_netrc=True):
        """Runs the script with a stand-in review helper.

        Args:
          arguments (list[str]): command line arguments.
          failing_method (Optional[str]): name of the method that should fail.
          has_netrc (Optional[bool]): True if there is a .netrc file.

        Returns:
          tuple[int, str, list]: exit code, output and calls of the review helper.
        """
        helper_class = _CreateReviewHelperClass(failing_method=failing_method)

        class TestReviewModule:
            """Stand-in for the review module."""

            ReviewHelper = helper_class

        netrc_path = os.path.join(os.path.expanduser("~"), ".netrc")
        test_os = build_test_lib.TestOS(existing_paths={netrc_path: has_netrc})

        with test_lib.ReplaceAttribute(review, "review", TestReviewModule):
            with test_lib.ReplaceAttribute(review, "os", test_os):
                exit_code, output = test_lib.RunMain(review, arguments)

        return exit_code, output, helper_class.calls

    def testMain(self):
        """Tests the Main function."""
        exit_code, _, calls = self._Run(["-p", "path", "--all-files", "lint"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(calls[0], (("lint", "path", None, None), {"all_files": True}))
        self.assertEqual(calls[1:], self._METHODS)

        for command in ("lint-test", "lint_test", "test"):
            exit_code, _, calls = self._Run([command])

            self.assertEqual(exit_code, 0)
            self.assertEqual(calls[0][0][0], command)

        exit_code, _, calls = self._Run(["close", "user:branch"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(calls[0][0][3], "branch")
        self.assertEqual(calls[1:], [*self._METHODS, "Close"])

    def testMainFailures(self):
        """Tests the Main function with failing review steps."""
        methods = [*self._METHODS, "Close"]
        for index, failing_method in enumerate(methods):
            exit_code, _, calls = self._Run(
                ["close", "branch"], failing_method=failing_method
            )

            self.assertEqual(exit_code, 1)
            self.assertEqual(calls[1:], methods[: index + 1])

    def testMainMissingValues(self):
        """Tests the Main function without a branch or .netrc file."""
        exit_code, output, calls = self._Run(["close", ""])

        self.assertEqual(exit_code, 1)
        self.assertIn("Feature branch value is missing.", output)
        self.assertEqual(calls, [])

        exit_code, output, calls = self._Run(["lint-test"], has_netrc=False)

        self.assertEqual(exit_code, 1)
        self.assertIn("Lint-Test aborted - unable to find .netrc", output)
        self.assertEqual(calls, [])

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                self._Run(["bogus"])

    def testRunScript(self):
        """Tests running the script as a program."""
        exit_code, output = test_lib.RunScript("review.py", ["close", ""])

        self.assertEqual(exit_code, 1)
        self.assertIn("Feature branch value is missing.", output)


if __name__ == "__main__":
    unittest.main()
