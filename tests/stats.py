#!/usr/bin/env python3
"""Tests for the script to retrieve GitHub project statistics."""

import io
import json
import logging
import os
import unittest
import urllib.error as urllib_error

from tools import stats

from tests import test_lib

# 2024-01-07 12:00:00 UTC.
_TIMESTAMP = 1704628800

_CONTRIBUTORS = [
    {"weeks": [{"c": 1}]},
    {"author": {"login": "nobody"}},
    {"author": {"id": 1}, "weeks": [{"c": 1}]},
    {
        "author": {"login": "User"},
        "weeks": [
            {"w": _TIMESTAMP, "a": 0, "c": 0, "d": 0},
            {"c": 1},
            {"w": _TIMESTAMP, "a": 10, "c": 2, "d": 5},
        ],
    },
]

_STATS_INI = "\n".join(
    [
        "[organizations]",
        "org: first,second",
        "[user_mappings]",
        "User: Mapped",
        "[usernames]",
        "name: name@example.com",
    ]
)


class StatsDefinitionReaderTest(test_lib.BaseTestCase):
    """Tests for the stats definition reader."""

    # pylint: disable=protected-access

    def testRead(self):
        """Tests the Read functions."""
        reader = stats.StatsDefinitionReader()

        result = reader.ReadProjectsPerOrganization(io.StringIO(_STATS_INI))
        self.assertEqual(result, {"org": ["first", "second"]})

        result = reader.ReadUserMappings(io.StringIO(_STATS_INI))
        self.assertEqual(result, {"user": "mapped"})

        result = reader.ReadUsernames(io.StringIO(_STATS_INI))
        self.assertEqual(result, {"name": "name@example.com"})

    def testGetConfigValue(self):
        """Tests the _GetConfigValue function."""
        reader = stats.StatsDefinitionReader()
        config_parser = stats.configparser.ConfigParser()
        config_parser.read_string("[section]\n")

        value = reader._GetConfigValue(config_parser, "section", "bogus")
        self.assertIsNone(value)

    def testReadProjectsPerOrganizationWithoutValue(self):
        """Tests ReadProjectsPerOrganization with a missing value."""

        class TestReader(stats.StatsDefinitionReader):
            """Reader for which the values are missing."""

            def _GetConfigValue(self, config_parser, section_name, value_name):
                """Retrieves a missing value.

                Args:
                  config_parser (ConfigParser): configuration parser.
                  section_name (str): name of the section.
                  value_name (str): name of the value.

                Returns:
                  object: None to indicate the value is missing.
                """
                return None

        reader = TestReader()
        result = reader.ReadProjectsPerOrganization(io.StringIO(_STATS_INI))

        self.assertEqual(result, {"org": []})


class DownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the download helper."""

    # pylint: disable=protected-access

    def testDownloadPageContent(self):
        """Tests the _DownloadPageContent function."""
        download_helper = stats.DownloadHelper()
        self.assertEqual(download_helper._DownloadPageContent(""), (None, None))

        for code, expected_result in (
            (200, (b"data", {"header": "value"})),
            (203, (None, None)),
        ):
            url_request = test_lib.TestURLRequest(code=code)
            with test_lib.ReplaceAttribute(stats, "urlopen", url_request.urlopen):
                result = download_helper._DownloadPageContent("url")

            self.assertEqual(result, expected_result)

        url_request = test_lib.TestURLRequest(error=urllib_error.URLError("failed"))
        with test_lib.ReplaceAttribute(stats, "urlopen", url_request.urlopen):
            with self.assertLogs(level=logging.WARNING):
                result = download_helper._DownloadPageContent("url")

        self.assertEqual(result, (None, None))


class GithubContributionsHelperTest(test_lib.BaseTestCase):
    """Tests for the GitHub contributions helper."""

    def _CreateHelper(self, data):
        """Creates a contributions helper with fixed page content.

        Args:
          data (str): page content or None if not available.

        Returns:
          tuple[GithubContributionsHelper, list[str]]: helper and requested URLs.
        """
        urls = []

        class TestHelper(stats.GithubContributionsHelper):
            """Helper with fixed page content."""

            def _DownloadPageContent(self, download_url):
                """Retrieves the fixed page content.

                Args:
                  download_url (str): URL to download.

                Returns:
                  tuple[str, None]: page content and no response headers.
                """
                urls.append(download_url)
                return data, None

        return TestHelper(), urls

    def testListContributions(self):
        """Tests the ListContributions function."""
        helper, urls = self._CreateHelper(json.dumps(_CONTRIBUTORS))
        output_writer = stats.StdoutWriter({})

        with self.assertLogs(level=logging.ERROR) as logs:
            _, output = test_lib.CaptureOutput(
                helper.ListContributions, {"org": ["project"]}, output_writer
            )

        self.assertEqual(len(logs.output), 4)
        self.assertEqual(
            output.split("\n")[1:], ["2024\t01\tUser\tproject\t2\t10\t5", ""]
        )
        self.assertEqual(
            urls, ["https://api.github.com/repos/org/project/stats/contributors"]
        )

    def testListPullRequests(self):
        """Tests the ListPullRequests function."""
        for data in (json.dumps([]), None):
            helper, urls = self._CreateHelper(data)
            _, output = test_lib.CaptureOutput(
                helper.ListPullRequests,
                {"org": ["project"]},
                stats.StdoutWriter({}),
            )

            self.assertEqual(output, "")
            self.assertEqual(
                urls, ["https://api.github.com/repos/org/project/pulls?state=all"]
            )

        helper, _ = self._CreateHelper(None)
        _, output = test_lib.CaptureOutput(
            helper.ListContributions, {"org": ["project"]}, stats.StdoutWriter({})
        )
        self.assertEqual(output, "")


class StdoutWriterTest(test_lib.BaseTestCase):
    """Tests for the stdout output writer."""

    def testWriteContribution(self):
        """Tests the WriteContribution function."""
        output_writer = stats.StdoutWriter({"user": "mapped"})
        self.assertTrue(output_writer.Open())

        arguments = ["2024", "01", "User", "project", 1, 2, 3]
        _, output = test_lib.CaptureOutput(output_writer.WriteContribution, *arguments)
        self.assertEqual(
            output,
            "year\tweek number\tlogin name\tproject\tnumber of contributions\t"
            "number lines added\tnumber lines deleted\n"
            "2024\t01\tmapped\tproject\t1\t2\t3\n",
        )

        # The header is written once.
        _, output = test_lib.CaptureOutput(output_writer.WriteContribution, *arguments)
        self.assertEqual(output, "2024\t01\tmapped\tproject\t1\t2\t3\n")

        arguments[2] = "unknown"
        _, output = test_lib.CaptureOutput(output_writer.WriteContribution, *arguments)
        self.assertEqual(output, "")

        output_writer.Close()

    def testWriteContributionTilde(self):
        """Tests the WriteContribution function with the tilde format."""
        output_writer = stats.StdoutWriter({}, output_format="tilde")

        _, output = test_lib.CaptureOutput(
            output_writer.WriteContribution, "2024", "01", "user", "project", 1, 2, 3
        )
        self.assertEqual(
            output,
            "2024-01-07T00:00:00 [github] ~ author:user ~ project:project ~ "
            "number_of_cls:1 ~ delta_added:2 ~ delta_deleted:3 ~ py:2 ~ "
            "file_type:py ~ op_type:ADD ~\n",
        )

    def testWriteReview(self):
        """Tests the WriteReview function."""
        output_writer = stats.StdoutWriter({})
        arguments = ["time", "user", 1, "description", "reviewer", "open"]
        line = "time\tuser\t1\tdescription\treviewer\topen\n"

        _, output = test_lib.CaptureOutput(output_writer.WriteReview, *arguments)
        self.assertEqual(
            output,
            "creation time\tcreated by\tissue number\tdescription\treviewers\t"
            f"status\n{line:s}",
        )
        _, output = test_lib.CaptureOutput(output_writer.WriteReview, *arguments)
        self.assertEqual(output, line)

        output_writer = stats.StdoutWriter({}, output_format="tilde")
        _, output = test_lib.CaptureOutput(output_writer.WriteReview, *arguments)
        self.assertEqual(output, "")


class StatsScriptTest(test_lib.BaseTestCase):
    """Tests for the Main function."""

    def testMain(self):
        """Tests the Main function."""
        data = json.dumps(_CONTRIBUTORS[-1:]).encode("utf-8")
        url_request = test_lib.TestURLRequest(data=data)

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("stats.ini", _STATS_INI)
            with test_lib.ReplaceAttribute(stats, "urlopen", url_request.urlopen):
                with self.assertLogs(level=logging.ERROR):
                    exit_code, output = test_lib.RunMain(
                        stats, ["-c", ".", "contributions"]
                    )

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(url_request.requests), 2)
        self.assertIn("2024\t01\tmapped\tsecond\t2\t10\t5\n", output)

    def testMainConfiguration(self):
        """Tests the Main function with missing and default configuration."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            exit_code, output = test_lib.RunMain(
                stats, ["-c", temp_directory, "contributions"]
            )

        self.assertEqual(exit_code, 1)
        stats_file = os.path.join(temp_directory, "stats.ini")
        self.assertIn(f"No such config file: {stats_file:s}", output)

        url_request = test_lib.TestURLRequest(error=urllib_error.URLError("failed"))
        with test_lib.ReplaceAttribute(stats, "urlopen", url_request.urlopen):
            with self.assertLogs(level=logging.WARNING):
                exit_code, output = test_lib.RunMain(stats, ["contributions"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, "")

    def testRunScript(self):
        """Tests running the script as a program."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            exit_code, output = test_lib.RunScript(
                "stats.py", ["-c", temp_directory, "contributions"]
            )

        self.assertEqual(exit_code, 1)
        self.assertIn("No such config file: ", output)

    def testMainUnableToOpenOutputWriter(self):
        """Tests the Main function if the output writer cannot be opened."""

        class TestStdoutWriter(stats.StdoutWriter):
            """Output writer that cannot be opened."""

            def Open(self):
                """Fails to open the output writer.

                Returns:
                  bool: False to indicate the writer could not be opened.
                """
                return False

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("stats.ini", _STATS_INI)
            with test_lib.ReplaceAttribute(stats, "StdoutWriter", TestStdoutWriter):
                exit_code, output = test_lib.RunMain(
                    stats, ["-c", ".", "contributions"]
                )

        self.assertEqual(exit_code, 1)
        self.assertIn("Unable to open output writer.", output)


if __name__ == "__main__":
    unittest.main()
