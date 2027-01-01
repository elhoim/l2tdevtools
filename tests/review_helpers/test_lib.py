"""Helper related functions and classes for testing."""


class TestURLLibHelper:
    """URL library (urllib) helper for testing.

    Attributes:
      requests (list[tuple[str, str]]): URL and data of the requests.
    """

    def __init__(self, result=b"", error=None):
        """Initializes an URL library (urllib) helper.

        Args:
          result (Optional[bytes]): result that should be returned.
          error (Optional[Exception]): error that should be raised.
        """
        super().__init__()
        self._error = error
        self._result = result
        self.requests = []

    def Request(self, url, post_data=None):
        """Sends a request to an URL.

        Args:
          url (str): URL to send the request.
          post_data (Optional[str]): data to send.

        Returns:
          bytes: response data.

        Raises:
          ConnectivityError: if the request failed.
        """
        self.requests.append((url, post_data))
        if self._error:
            raise self._error
        return self._result


class TestCommandRunner:
    """Stand-in for the CLIHelper.RunCommand function that records commands.

    Attributes:
      commands (list[str]): commands that have been run.
    """

    def __init__(self, outputs=None, exit_codes=None):
        """Initializes a command runner.

        Args:
          outputs (Optional[dict[str, str]]): output per command, where commands
              that are not defined have no output.
          exit_codes (Optional[dict[str, int]]): exit code per command, where
              commands that are not defined have exit code 0.
        """
        super().__init__()
        self._exit_codes = exit_codes or {}
        self._outputs = outputs or {}
        self.commands = []

    # pylint: disable=invalid-name

    def RunCommand(self, command):
        """Runs a command.

        Args:
          command (str): command to run.

        Returns:
          tuple[int, str, str]: exit code, output that was written to stdout
              and stderr.
        """
        self.commands.append(command)
        return (
            self._exit_codes.get(command, 0),
            self._outputs.get(command, ""),
            "",
        )
