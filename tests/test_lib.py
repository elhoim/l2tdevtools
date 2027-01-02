"""Windows Registry related functions and classes for testing."""

import contextlib
import io
import logging
import os
import runpy
import shutil
import sys
import tempfile
import unittest
import urllib.request

L2TDEVTOOLS_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class BaseTestCase(unittest.TestCase):
    """The base test case."""

    _TEST_DATA_PATH = os.path.join(os.getcwd(), "test_data")

    # Show full diff results, part of TestCase so does not follow our naming
    # conventions.
    maxDiff = None

    def _GetTestFilePath(self, path_segments):
        """Retrieves the path of a test file relative to the test data directory.

        Args:
          path_segments (list[str]): path segments inside the test data directory.

        Returns:
          str: a path of the test file.
        """
        # Note that we need to pass the individual path segments to os.path.join
        # and not a list.
        return os.path.join(self._TEST_DATA_PATH, *path_segments)

    def _SkipIfPathNotExists(self, path):
        """Skips the test if the path does not exist.

        Args:
          path (str): path of a test file.

        Raises:
          SkipTest: if the path path does not exist and the test should be skipped.
        """
        if not os.path.exists(path):
            filename = os.path.basename(path)
            raise unittest.SkipTest(f"missing test file: {filename:s}")


class TempDirectory:
    """A self cleaning temporary directory."""

    def __init__(self):
        """Initializes the temporary directory."""
        super().__init__()
        self.name = ""

    def __enter__(self):
        """Make this work with the 'with' statement."""
        self.name = tempfile.mkdtemp()
        return self.name

    def __exit__(self, unused_type, unused_value, unused_traceback):
        """Make this work with the 'with' statement."""
        shutil.rmtree(self.name, True)


class TempWorkingDirectory(TempDirectory):
    """A self cleaning temporary directory that is the working directory."""

    def __init__(self):
        """Initializes the temporary working directory."""
        super().__init__()
        self._previous_working_directory = None

    def __enter__(self):
        """Make this work with the 'with' statement."""
        self._previous_working_directory = os.getcwd()
        super().__enter__()
        # Resolve symbolic links, such as /var on macOS.
        self.name = os.path.realpath(self.name)
        os.chdir(self.name)
        return self.name

    def __exit__(self, unused_type, unused_value, unused_traceback):
        """Make this work with the 'with' statement."""
        os.chdir(self._previous_working_directory)
        super().__exit__(unused_type, unused_value, unused_traceback)


class TestURLResponse:
    """Response of a urllib request for testing.

    Attributes:
      code (int): HTTP status code.
    """

    def __init__(self, code, data):
        """Initializes a response.

        Args:
          code (int): HTTP status code.
          data (bytes): response data.
        """
        super().__init__()
        self._data = data
        self.code = code

    def __enter__(self):
        """Make this work with the 'with' statement."""
        return self

    def __exit__(self, unused_type, unused_value, unused_traceback):
        """Make this work with the 'with' statement."""

    # pylint: disable=invalid-name

    def info(self):
        """Retrieves the response headers.

        Returns:
          dict[str, str]: response headers.
        """
        return {"header": "value"}

    def read(self):
        """Reads the response data.

        Returns:
          bytes: response data.
        """
        return self._data


class TestURLRequest:
    """Stand-in for the urllib.request module that does not use the network.

    Attributes:
      requests (list[str|urllib.request.Request]): URLs or requests that have been
          opened.
    """

    Request = urllib.request.Request

    def __init__(self, code=200, data=b"data", error=None):
        """Initializes a urllib.request stand-in.

        Args:
          code (Optional[int]): HTTP status code of the responses.
          data (Optional[bytes]): data of the responses.
          error (Optional[Exception]): error that should be raised.
        """
        super().__init__()
        self._code = code
        self._data = data
        self._error = error
        self.requests = []

    def urlopen(self, request):  # pylint: disable=invalid-name
        """Opens a URL.

        Args:
          request (str|urllib.request.Request): URL or request.

        Returns:
          TestURLResponse: response.

        Raises:
          Exception: the error provided on initialization.
        """
        self.requests.append(request)
        if self._error:
            raise self._error
        return TestURLResponse(self._code, self._data)


@contextlib.contextmanager
def ReplaceAttribute(target_object, name, value):
    """Temporarily replaces an attribute of an object, such as a module.

    Args:
      target_object (object): object of which to replace the attribute.
      name (str): name of the attribute.
      value (object): replacement value.

    Yields:
      object: replacement value.
    """
    original_value = getattr(target_object, name)
    setattr(target_object, name, value)
    try:
        yield value
    finally:
        setattr(target_object, name, original_value)


def CreateTestFile(path, data=""):
    """Creates a file, including its parent directories.

    Args:
      path (str): path of the file.
      data (Optional[str|bytes]): content of the file.
    """
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    if isinstance(data, str):
        data = data.encode("utf-8")

    with open(path, "wb") as file_object:
        file_object.write(data)


def CreateTestFiles(paths):
    """Creates empty files, including their parent directories.

    Args:
      paths (list[str]): paths of the files, where "/" is used as path separator.
    """
    for path in paths:
        CreateTestFile(os.path.join(*path.split("/")))


def ReadTestFile(path):
    """Reads an UTF-8 encoded text file.

    Args:
      path (str): path of the file.

    Returns:
      str: content of the file with normalized line endings.
    """
    with open(path, "r", encoding="utf-8") as file_object:
        return file_object.read()


def CaptureOutput(function, *args, **kwargs):
    """Calls a function and captures its output.

    Args:
      function (function): function to call.
      args (list[object]): arguments of the function.
      kwargs (dict[str, object]): keyword arguments of the function.

    Returns:
      tuple[object, str]: result of the function and output written to stdout.
    """
    with contextlib.redirect_stdout(io.StringIO()) as output:
        result = function(*args, **kwargs)

    return result, output.getvalue()


def RunMain(module, arguments):
    """Runs the Main function of a script with command line arguments.

    The logging configuration is left unchanged.

    Args:
      module (module): module of the script.
      arguments (list[str]): command line arguments.

    Returns:
      tuple[int, str]: exit code and output written to stdout.
    """
    with ReplaceAttribute(sys, "argv", ["script", *arguments]):
        with ReplaceAttribute(logging, "basicConfig", lambda **_: None):
            return CaptureOutput(module.Main)


def RunScript(filename, arguments):
    """Runs a script of the tools directory as a program.

    The logging configuration is left unchanged.

    Args:
      filename (str): name of the script in the tools directory.
      arguments (list[str]): command line arguments.

    Returns:
      tuple[int, str]: exit code and output written to stdout.

    Raises:
      AssertionError: if the script did not exit.
    """
    path = os.path.join(L2TDEVTOOLS_PATH, "tools", filename)
    with ReplaceAttribute(sys, "argv", [path, *arguments]):
        with ReplaceAttribute(logging, "basicConfig", lambda **_: None):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                try:
                    runpy.run_path(path, run_name="__main__")
                except SystemExit as exception:
                    return exception.code, output.getvalue()

    raise AssertionError(f"Script did not exit: {filename:s}")
