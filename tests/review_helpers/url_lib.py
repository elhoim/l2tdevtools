#!/usr/bin/env python3
"""Tests for the URL library (urllib) helper."""

import unittest
import urllib.error as urllib_error

from l2tdevtools.lib import errors
from l2tdevtools.review_helpers import url_lib

from tests import test_lib


class URLLibHelperTest(test_lib.BaseTestCase):
    """Tests for the URL library (urllib) helper."""

    _URL = "https://example.com/api"

    def _Request(self, url_request, post_data=None):
        """Sends a request with a stand-in urllib.request module.

        Args:
          url_request (TestURLRequest): urllib.request stand-in.
          post_data (Optional[str]): data to send.

        Returns:
          bytes: response data.
        """
        helper = url_lib.URLLibHelper()
        with test_lib.ReplaceAttribute(url_lib, "urllib_request", url_request):
            return helper.Request(self._URL, post_data=post_data)

    def testRequest(self):
        """Tests the Request function."""
        for code in (200, 201):
            url_request = test_lib.TestURLRequest(code=code)
            self.assertEqual(self._Request(url_request), b"data")

            request = url_request.requests[0]
            self.assertEqual(request.full_url, self._URL)
            self.assertEqual(request.get_method(), "GET")

        url_request = test_lib.TestURLRequest()
        self._Request(url_request, post_data="\u00e9t\u00e9")

        request = url_request.requests[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.data, b"\xc3\xa9t\xc3\xa9")

    def testRequestFailures(self):
        """Tests the Request function with failing requests."""
        with self.assertRaisesRegex(errors.ConnectivityError, "status code: 204"):
            self._Request(test_lib.TestURLRequest(code=204))

        error = urllib_error.HTTPError(self._URL, 404, "Not Found", None, None)
        with self.assertRaisesRegex(errors.ConnectivityError, "404"):
            self._Request(test_lib.TestURLRequest(error=error))


if __name__ == "__main__":
    unittest.main()
