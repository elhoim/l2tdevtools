#!/usr/bin/env python3
"""Tests for the functions to handle package versions."""

import unittest

from l2tdevtools import versions

from tests import test_lib


class CompareVersionsTest(test_lib.BaseTestCase):
    """Tests for the CompareVersions function."""

    def testCompareVersions(self):
        """Tests the CompareVersions function."""
        for first_version_list, second_version_list, expected_result in (
            (["1", "0"], ["1", "0"], 0),
            (["1", "10"], ["1", "9"], 1),
            (["1", "9"], ["1", "10"], -1),
            (["1", "0"], ["1"], 1),
            (["1"], ["1", "0"], -1),
            (["1", "b"], ["1", "a"], 1),
            (["1", "a"], ["1", "b"], -1),
            ([], [], 0),
        ):
            result = versions.CompareVersions(first_version_list, second_version_list)
            self.assertEqual(
                result,
                expected_result,
                f"{first_version_list!s} {second_version_list!s}",
            )


if __name__ == "__main__":
    unittest.main()
