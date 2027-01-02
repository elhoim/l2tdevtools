#!/usr/bin/env python3
"""Tests for the download helper object implementations."""

import http.client
import logging
import os
import unittest
import urllib.error as urllib_error

from l2tdevtools.download_helpers import interface

from tests import test_lib


class DownloadHelperOfflineTest(test_lib.BaseTestCase):
    """Tests for the download helper that do not use the network."""

    _URL = "https://example.com/test.tar.gz"

    def testDownloadFile(self):
        """Tests the DownloadFile function."""
        download_helper = interface.DownloadHelper(self._URL)
        url_request = test_lib.TestURLRequest()

        with test_lib.TempWorkingDirectory():
            with test_lib.ReplaceAttribute(interface, "urllib_request", url_request):
                filename = download_helper.DownloadFile(self._URL)
                self.assertEqual(filename, "test.tar.gz")

                # An existing file is not downloaded again.
                filename = download_helper.DownloadFile(self._URL)
                self.assertEqual(filename, "test.tar.gz")

            self.assertEqual(test_lib.ReadTestFile(filename), "data")

        self.assertEqual(url_request.requests, [self._URL])

    def testDownloadFileFailures(self):
        """Tests the DownloadFile function with failing requests."""
        download_helper = interface.DownloadHelper(self._URL)

        for url_request in (
            test_lib.TestURLRequest(code=203),
            test_lib.TestURLRequest(error=urllib_error.URLError("failed")),
            test_lib.TestURLRequest(error=http.client.InvalidURL("failed")),
        ):
            with test_lib.TempWorkingDirectory():
                with test_lib.ReplaceAttribute(
                    interface, "urllib_request", url_request
                ):
                    with self.assertLogs(level=logging.WARNING):
                        self.assertIsNone(download_helper.DownloadFile(self._URL))

                self.assertEqual(os.listdir("."), [])

    def testDownloadPageContent(self):
        """Tests the DownloadPageContent function."""
        download_helper = interface.DownloadHelper(self._URL)
        url_request = test_lib.TestURLRequest(data=b"\xc3\xa9t\xc3\xa9")

        with test_lib.ReplaceAttribute(interface, "urllib_request", url_request):
            self.assertIsNone(download_helper.DownloadPageContent(""))

            for _ in range(2):
                page_content = download_helper.DownloadPageContent(self._URL)
                self.assertEqual(page_content, "\u00e9t\u00e9")

            page_content = download_helper.DownloadPageContent("other", encoding=None)
            self.assertEqual(page_content, b"\xc3\xa9t\xc3\xa9")

        self.assertEqual(url_request.requests, [self._URL, "other"])

    def testDownloadPageContentFailures(self):
        """Tests the DownloadPageContent function with failing requests."""
        download_helper = interface.DownloadHelper(self._URL)

        url_request = test_lib.TestURLRequest(code=203)
        with test_lib.ReplaceAttribute(interface, "urllib_request", url_request):
            self.assertIsNone(download_helper.DownloadPageContent(self._URL))

        url_request = test_lib.TestURLRequest(error=urllib_error.URLError("failed"))
        with test_lib.ReplaceAttribute(interface, "urllib_request", url_request):
            with self.assertLogs(level=logging.WARNING):
                self.assertIsNone(download_helper.DownloadPageContent(self._URL))


class DownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the download helper."""

    _FILENAME = "LICENSE"

    def setUp(self):
        """Sets up a test case."""
        self._download_url = (
            f"https://raw.githubusercontent.com/log2timeline/l2tdevtools/main/"
            f"{self._FILENAME:s}"
        )

    def testDownloadPageContent(self):
        """Tests the DownloadPageContent functions."""
        download_helper = interface.DownloadHelper("")

        page_content = download_helper.DownloadPageContent(self._download_url)

        expected_page_content = b""
        with open(self._FILENAME, "rb") as file_object:
            expected_page_content = file_object.read()
            expected_page_content = expected_page_content.decode("utf-8")

        self.assertEqual(page_content, expected_page_content)

    def testDownloadFile(self):
        """Tests the DownloadFile functions."""
        download_helper = interface.DownloadHelper(self._download_url)

        current_working_directory = os.getcwd()

        page_content = b""
        with test_lib.TempDirectory() as temporary_directory:
            os.chdir(temporary_directory)
            filename = download_helper.DownloadFile(self._download_url)

            with open(filename, "rb") as file_object:
                page_content = file_object.read()

        os.chdir(current_working_directory)

        expected_page_content = b""
        with open(self._FILENAME, "rb") as file_object:
            expected_page_content = file_object.read()

        self.assertEqual(page_content, expected_page_content)


if __name__ == "__main__":
    unittest.main()
