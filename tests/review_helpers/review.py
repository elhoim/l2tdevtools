#!/usr/bin/env python3
"""Tests for the review helper."""

import os
import unittest

from l2tdevtools.review_helpers import review

from tests import test_lib


class ReviewHelperTest(test_lib.BaseTestCase):
    """Tests the review helper."""

    _PYPROJECT_TOML = """\
[project]
name = "plaso"

[project.urls]
Homepage = "https://github.com/log2timeline/plaso"

[tool.l2tdevtools]
description = "Test"
"""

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

    def testInitializeHelpers(self):
        """Tests the InitializeHelpers function."""
        current_working_directory = os.getcwd()

        with test_lib.TempDirectory() as temp_directory:
            project_path = os.path.join(temp_directory, "plaso")
            os.mkdir(project_path)

            path = os.path.join(project_path, "pyproject.toml")
            with open(path, "w", encoding="utf-8") as file_object:
                file_object.write(self._PYPROJECT_TOML)

            try:
                # Test with a project path that is not the current working directory.
                os.chdir(temp_directory)

                helper = review.ReviewHelper("test", "plaso", None, None)
                self.assertTrue(helper.InitializeHelpers())
                self.assertTrue(os.path.samefile(os.getcwd(), project_path))

            finally:
                os.chdir(current_working_directory)

    # TODO: test CheckLocalGitState.
    # TODO: test CheckRemoteGitState.
    # TODO: test Close.
    # TODO: test CreatePullRequest.
    # TODO: test Lint.
    # TODO: test Merge.
    # TODO: test PrepareUpdate.
    # TODO: test PullChangesFromFork.
    # TODO: test Test.
    # TODO: test UpdateAuthors.
    # TODO: test UpdateVersion.


if __name__ == "__main__":
    unittest.main()
