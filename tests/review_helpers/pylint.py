#!/usr/bin/env python3
"""Tests for the pylint helper."""

import contextlib
import io
import os
import unittest

from l2tdevtools.review_helpers import pylint

from tests import test_lib
from tests.build_helpers import test_lib as build_test_lib
from tests.review_helpers import test_lib as review_test_lib


class _TestPylintHelper(pylint.PylintHelper):
    """Pylint helper that does not run commands."""

    def __init__(self, command_runner, *args):
        """Initializes a pylint helper.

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


def _CreateHelper(version_output="pylint 4.0.1\n", exit_code=0):
    """Creates a pylint helper with a fixed pylint version.

    Args:
      version_output (Optional[str]): output of pylint --version.
      exit_code (Optional[int]): exit code of pylint --version.

    Returns:
      PylintHelper: pylint helper.
    """
    runner = review_test_lib.TestCommandRunner(
        outputs={"pylint --version": version_output},
        exit_codes={"pylint --version": exit_code},
    )
    return _TestPylintHelper(runner)


class PylintHelperTest(test_lib.BaseTestCase):
    """Tests the pylint helper."""

    # pylint: disable=protected-access

    def testInitialize(self):
        """Tests the __init__ function."""
        helper = pylint.PylintHelper()
        self.assertIsNotNone(helper)

    def testGetVersion(self):
        """Tests the _GetVersion function."""
        helper = pylint.PylintHelper()

        helper._GetVersion()

    def testGetVersionValues(self):
        """Tests the _GetVersion function with pylint output."""
        helper = _CreateHelper("pylint 2.1.1,\nastroid 2.0\n")
        self.assertEqual(helper._GetVersion(), (2, 1, 1))

        helper = _CreateHelper(exit_code=1)
        self.assertEqual(helper._GetVersion(), (0, 0, 0))

    def testCheckFiles(self):
        """Tests the CheckFiles function."""
        disable_option = (
            " --disable=assignment-from-none,chained-comparison,"
            "useless-object-inheritance"
        )
        for version, expected_option in (("4.0.1", disable_option), ("2.0.0", "")):
            helper = _CreateHelper(f"pylint {version:s}\n")
            test_subprocess = build_test_lib.TestSubprocess(exit_codes={"bad.py": 1})
            with test_lib.ReplaceAttribute(pylint, "subprocess", test_subprocess):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertTrue(helper.CheckFiles(["good.py"], "rcfile"))
                    self.assertFalse(helper.CheckFiles(["bad.py", "good.py"], "rcfile"))

            self.assertEqual(
                test_subprocess.commands[0],
                f'pylint --rcfile="rcfile" good.py{expected_option:s}',
            )
            self.assertIn("Files with linter errors:\nbad.py\n", output.getvalue())

    def testCheckUpToDateVersion(self):
        """Tests the CheckUpToDateVersion function."""
        for version, expected_result in (
            ("1.6.9", False),
            ("1.7.0", True),
            ("10.0.0", True),
        ):
            helper = _CreateHelper(f"pylint {version:s}\n")
            self.assertEqual(helper.CheckUpToDateVersion(), expected_result)

    def testGetRCFile(self):
        """Tests the GetRCFile function."""
        helper = pylint.PylintHelper()

        with test_lib.TempWorkingDirectory() as temp_directory:
            rcfile = helper.GetRCFile(temp_directory)
            self.assertEqual(
                rcfile, os.path.join(test_lib.L2TDEVTOOLS_PATH, ".pylintrc")
            )

            test_lib.CreateTestFile(".pylintrc")
            rcfile = helper.GetRCFile(temp_directory)
            self.assertEqual(rcfile, os.path.join(temp_directory, ".pylintrc"))


if __name__ == "__main__":
    unittest.main()
