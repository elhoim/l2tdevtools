#!/usr/bin/env python3
"""Tests for the download helper object implementations."""

import unittest

from l2tdevtools import download_helper
from l2tdevtools import projects
from l2tdevtools.download_helpers import github
from l2tdevtools.download_helpers import pypi

from tests import test_lib


class DownloadHelperFactoryTest(test_lib.BaseTestCase):
    """Tests for the factory class for download helpers."""

    def testNewDownloadHelper(self):
        """Tests the NewDownloadHelper function."""
        project_definition = projects.ProjectDefinition("test")

        for download_url, expected_class, expected_identifier in (
            (
                "https://pypi.org/project/test/?a=b",
                pypi.PyPIDownloadHelper,
                "org.pypi.test",
            ),
            (
                "http://pypi.org/project/test/",
                pypi.PyPIDownloadHelper,
                "org.pypi.test",
            ),
            (
                "https://github.com/org/repo/releases/",
                github.GitHubReleasesDownloadHelper,
                "com.github.org.repo",
            ),
        ):
            project_definition.download_url = download_url
            helper = download_helper.DownloadHelperFactory.NewDownloadHelper(
                project_definition
            )
            self.assertIs(type(helper), expected_class)
            self.assertEqual(helper.GetProjectIdentifier(), expected_identifier)

        for download_url in (
            "https://github.com/org/repo",
            "https://example.com/releases",
        ):
            project_definition.download_url = download_url
            with self.assertRaises(ValueError):
                download_helper.DownloadHelperFactory.NewDownloadHelper(
                    project_definition
                )


if __name__ == "__main__":
    unittest.main()
