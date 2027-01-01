#!/usr/bin/env python3
"""Tests for command line helper."""

import logging
import sys
import unittest

from l2tdevtools.review_helpers import cli

from tests import test_lib


class CLIHelperTest(test_lib.BaseTestCase):
    """Tests the command line helper."""

    def testRunCommand(self):
        """Tests that the helper can be initialized."""
        mock_responses = {"echo hi": [0, "hi\n", ""]}
        test_helper = cli.CLIHelper(mock_responses=mock_responses)
        with self.assertRaises(AttributeError):
            test_helper.RunCommand("echo hello")
        exit_code, stdout, stderr = test_helper.RunCommand("echo hi")
        self.assertEqual(exit_code, 0)
        self.assertEqual(stdout, "hi\n")
        self.assertEqual(stderr, "")

        real_helper = cli.CLIHelper()
        exit_code, stdout, stderr = real_helper.RunCommand("echo hello")
        self.assertEqual(exit_code, 0)
        self.assertEqual(stdout, "hello\n")
        self.assertEqual(stderr, "")

    def testRunCommandFailures(self):
        """Tests the RunCommand function with commands that fail."""
        helper = cli.CLIHelper()

        # Quote the path of the interpreter in POSIX shell syntax.
        python = f"'{sys.executable:s}'"
        with self.assertLogs(level=logging.ERROR):
            exit_code, _, _ = helper.RunCommand(f"{python:s} -c 'raise SystemExit(3)'")

        self.assertEqual(exit_code, 3)

        with self.assertLogs(level=logging.ERROR):
            result = helper.RunCommand("bogus-command-that-does-not-exist")

        self.assertEqual(result, (1, None, None))


if __name__ == "__main__":
    unittest.main()
