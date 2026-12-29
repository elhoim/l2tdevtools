#!/usr/bin/env python3
"""Tests for the git helper."""

import unittest

from l2tdevtools.review_helpers import git

from tests import test_lib


class GitHelperTest(test_lib.BaseTestCase):
    """Tests the git helper."""

    _GIT_REPO_URL = "https://github.com/log2timeline/l2tdevtools.git"

    _MATCHING_URLS = [
        "https://github.com/log2timeline/l2tdevtools",
        "https://github.com/log2timeline/l2tdevtools/",
        "https://github.com/log2timeline/l2tdevtools.git",
        "https://github.com/log2timeline/l2tdevtools.git/",
    ]

    _NON_MATCHING_URLS = [
        "https://github.com/log2timeline/l2tdevtools2",
        "https://github.com/log2timeline/plaso.git",
        "https://github.com/test/l2tdevtools.git",
    ]

    def _CreateHelper(self, name, url):
        """Creates a git helper with a remote.

        Args:
          name (str): name of the remote.
          url (str): URL of the remote.

        Returns:
          GitHelper: git helper.
        """
        helper = git.GitHelper(self._GIT_REPO_URL)
        output = f"{name:s}\t{url:s} (fetch)\n{name:s}\t{url:s} (push)\n"
        helper.mock_responses = {"git remote -v": (0, output, "")}
        return helper

    def testInitialize(self):
        """Tests that the helper can be initialized."""
        helper = git.GitHelper(self._GIT_REPO_URL)
        self.assertIsNotNone(helper)

    def testCheckHasProjectOrigin(self):
        """Tests the CheckHasProjectOrigin function."""
        for url in self._MATCHING_URLS:
            helper = self._CreateHelper("origin", url)
            self.assertTrue(helper.CheckHasProjectOrigin(), msg=url)

        for url in self._NON_MATCHING_URLS:
            helper = self._CreateHelper("origin", url)
            self.assertFalse(helper.CheckHasProjectOrigin(), msg=url)

        helper = self._CreateHelper("upstream", self._GIT_REPO_URL)
        self.assertFalse(helper.CheckHasProjectOrigin())

    def testCheckHasProjectUpstream(self):
        """Tests the CheckHasProjectUpstream function."""
        for url in self._MATCHING_URLS:
            helper = self._CreateHelper("upstream", url)
            self.assertTrue(helper.CheckHasProjectUpstream(), msg=url)

        for url in self._NON_MATCHING_URLS:
            helper = self._CreateHelper("upstream", url)
            self.assertFalse(helper.CheckHasProjectUpstream(), msg=url)

        helper = self._CreateHelper("origin", self._GIT_REPO_URL)
        self.assertFalse(helper.CheckHasProjectUpstream())


if __name__ == "__main__":
    unittest.main()
