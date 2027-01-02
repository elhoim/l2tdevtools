#!/usr/bin/env python3
"""Tests for the zlib download helper."""

import unittest

from l2tdevtools.download_helpers import zlib

from tests import test_lib


class _TestZlibDownloadHelper(zlib.ZlibDownloadHelper):
    """Zlib download helper with fixed page content."""

    page_content = None

    def DownloadPageContent(self, download_url, encoding="utf-8"):
        """Retrieves the fixed page content.

        Args:
          download_url (str): URL to download.
          encoding (Optional[str]): encoding of the page content.

        Returns:
          str: page content or None if not available.
        """
        return self.page_content


class ZlibDownloadHelperTest(test_lib.BaseTestCase):
    """Tests for the zlib download helper."""

    _DOWNLOAD_URL = "http://www.zlib.net"

    def testInitializeUnsupportedURL(self):
        """Tests the __init__ function with an unsupported URL."""
        for download_url in ("zlib", "http://example.com"):
            with self.assertRaises(ValueError):
                zlib.ZlibDownloadHelper(download_url)

    def testGetLatestVersion(self):
        """Tests the GetLatestVersion function."""
        download_helper = _TestZlibDownloadHelper(self._DOWNLOAD_URL)
        download_helper.page_content = (
            '<A HREF="zlib-1.3.1.tar.gz">\n<a href="zlib-1.2.9.tar.gz">\n'
        )
        self.assertEqual(download_helper.GetLatestVersion("zlib", None), "1.3.1")

        for page_content in (None, "no files"):
            download_helper.page_content = page_content
            self.assertIsNone(download_helper.GetLatestVersion("zlib", None))

    def testGetDownloadURL(self):
        """Tests the GetDownloadURL and GetProjectIdentifier functions."""
        download_helper = zlib.ZlibDownloadHelper(self._DOWNLOAD_URL)

        download_url = download_helper.GetDownloadURL("zlib", "1.3.1")
        self.assertEqual(download_url, "http://zlib.net/zlib-1.3.1.tar.gz")

        self.assertEqual(download_helper.GetProjectIdentifier(), "net.zlib.zlib")


if __name__ == "__main__":
    unittest.main()
