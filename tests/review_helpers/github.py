#!/usr/bin/env python3
"""Tests for the GitHub helper."""

import json
import logging
import unittest

from l2tdevtools.lib import errors
from l2tdevtools.review_helpers import github

from tests import test_lib as shared_test_lib
from tests.review_helpers import test_lib


class GitHubHelperTest(shared_test_lib.BaseTestCase):
    """Tests the command line helper."""

    # pylint: disable=protected-access

    def testAssignPullRequest(self):
        """Tests the AssignPullReview function."""
        helper = github.GitHubHelper(organization="test", project="test_project")
        helper._url_lib_helper = test_lib.TestURLLibHelper()

        result = helper.AssignPullRequest(4, "TOKEN", ["Onager"])

        self.assertTrue(result)

    def testCreatePullRequest(self):
        """Tests the CreatePullRequest function."""
        create_result = json.dumps({"number": 1})

        helper = github.GitHubHelper(organization="test", project="test_project")
        helper._url_lib_helper = test_lib.TestURLLibHelper(result=create_result)

        result = helper.CreatePullRequest("TOKEN", "origin", "title", "body")
        self.assertEqual(result, 1)

    def testCreatePullRequestReview(self):
        """Tests the CreatePullRequestReview function."""
        helper = github.GitHubHelper(organization="test", project="test_project")
        helper._url_lib_helper = test_lib.TestURLLibHelper()

        result = helper.CreatePullRequestReview(4, "TOKEN", ["Onager"])

        self.assertTrue(result)

    def testGetForkGitRepoUrl(self):
        """Tests the GetForkGitRepoUrl function."""
        helper = github.GitHubHelper(organization="test", project="test_project")
        helper._url_lib_helper = test_lib.TestURLLibHelper()

        expected_url = "https://github.com/test_user/test_project.git"
        url = helper.GetForkGitRepoUrl("test_user")
        self.assertEqual(url, expected_url)

    def testQueryUser(self):
        """Tests the QueryUser function."""
        helper = github.GitHubHelper(organization="test", project="test_project")
        helper._url_lib_helper = test_lib.TestURLLibHelper()

        result = helper.QueryUser("test_user")
        self.assertIsNone(result)

    def _CreateHelper(self, **kwargs):
        """Creates a GitHub helper with a stand-in URL library helper.

        Args:
          kwargs (dict[str, object]): keyword arguments of the URL library helper.

        Returns:
          GitHubHelper: GitHub helper.
        """
        helper = github.GitHubHelper(organization="org", project="project")
        helper._url_lib_helper = test_lib.TestURLLibHelper(**kwargs)
        return helper

    def testConnectivityErrors(self):
        """Tests the functions if GitHub cannot be reached."""
        helper = self._CreateHelper(error=errors.ConnectivityError("failed"))

        self.assertFalse(helper.AssignPullRequest(4, "TOKEN", ["user"]))
        self.assertFalse(helper.CreatePullRequestReview(4, "TOKEN", ["user"]))
        self.assertIsNone(helper.GetUsername("TOKEN"))

        with self.assertLogs(level=logging.WARNING):
            self.assertIsNone(helper.QueryUser("user"))

        with self.assertRaises(errors.ConnectivityError):
            helper.CreatePullRequest("TOKEN", "origin", "title", "body")

    def testCreatePullRequestData(self):
        """Tests the data sent by the CreatePullRequest function."""
        for no_edit, expected_value in ((False, True), (True, False)):
            helper = self._CreateHelper(result=b'{"number": 2}')

            result = helper.CreatePullRequest(
                "TOKEN", "user:branch", "title", "body", no_edit=no_edit
            )

            self.assertEqual(result, 2)
            url, post_data = helper._url_lib_helper.requests[0]
            self.assertEqual(
                url,
                "https://api.github.com/repos/org/project/pulls?access_token=TOKEN",
            )
            self.assertEqual(
                json.loads(post_data),
                {
                    "base": "main",
                    "body": "body",
                    "head": "user:branch",
                    "maintainer_can_modify": expected_value,
                    "title": "title",
                },
            )

    def testGetUsername(self):
        """Tests the GetUsername function."""
        for response_data, expected_result in (
            (b'{"login": "user"}', "user"),
            ('{"login": "user"}', "user"),
            (b"{}", None),
            (b"", None),
        ):
            helper = self._CreateHelper(result=response_data)
            self.assertEqual(helper.GetUsername("TOKEN"), expected_result)

    def testQueryUserResponse(self):
        """Tests the QueryUser function with a response."""
        helper = self._CreateHelper(result=b'{"login": "user"}')

        self.assertEqual(helper.QueryUser("user"), {"login": "user"})
        self.assertEqual(
            helper._url_lib_helper.requests,
            [("https://api.github.com/users/user", None)],
        )


if __name__ == "__main__":
    unittest.main()
