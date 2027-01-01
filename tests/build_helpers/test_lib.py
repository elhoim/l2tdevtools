"""Build helper related functions and classes for testing."""

import glob
import logging
import os
import tarfile

from l2tdevtools import source_helper


class TestSourceHelper(source_helper.SourceHelper):
    """Test helper to manage project source code."""

    def __init__(self, project_name, project_definition, project_version):
        """Initializes a source helper.

        Args:
          project_name (str): name of the project.
          project_definition (ProjectDefinition): project definition.
          project_version (str): version of the project source code.
        """
        super().__init__(project_name, project_definition)
        self._project_version = project_version
        self._source_directory_path = f"{project_name:s}-{project_version!s}"
        self._source_package_filename = f"{project_name:s}-{project_version!s}.tar.gz"

    # pylint: disable=redundant-returns-doc

    def _CreateFromTar(self, source_filename):
        """Creates the source directory from a .tar source package.

        Args:
          source_filename (str): filename of the source package.

        Returns:
          str: name of the source directory or None if no files can be extracted
              from the .tar.gz source package.
        """
        with tarfile.open(source_filename, "r:*", encoding="utf-8") as archive:
            directory_name = ""

            for tar_info in archive.getmembers():
                filename = getattr(tar_info, "name", None)

                if isinstance(filename, bytes):
                    try:
                        filename = filename.decode("utf8")
                    except UnicodeDecodeError:
                        logging.warning(
                            f"Unable to decode filename in tar file: "
                            f"{source_filename:s}"
                        )
                        continue

                if filename is None:
                    logging.warning(
                        f"Missing filename in tar file: {source_filename:s}"
                    )
                    continue

                if not directory_name:
                    # Note that this will set directory name to an empty string
                    # if filename start with a /.
                    directory_name, _, _ = filename.partition("/")
                    if not directory_name or directory_name.startswith(".."):
                        logging.error(
                            f"Unsupported directory name in tar file: "
                            f"{source_filename:s}"
                        )
                        return None

                    if os.path.exists(directory_name):
                        break

                    logging.info(f"Extracting: {source_filename:s}")

                elif not filename.startswith(directory_name):
                    logging.warning(
                        f"Skipping: {filename:s} in tar file: {source_filename:s}"
                    )
                    continue

                archive.extract(tar_info)

        return directory_name

    def Create(self):
        """Creates the source directory.

        Returns:
          str: name of the source directory or None on error.
        """
        # TODO: use shutil.unpack_archive(test_path, temp_directory) when Python 2
        # support has been removed.

        return self._CreateFromTar(self._source_package_filename)

    def GetProjectIdentifier(self):
        """Retrieves the project identifier for a given project name.

        Returns:
          str: project identifier or None on error.
        """
        return f"com.github.log2timeline.{self.project_name:s}"

    def GetProjectVersion(self):
        """Retrieves the version number for a given project name.

        Returns:
          str: version number or None on error.
        """
        return self._project_version

    def GetSourceDirectoryPath(self):
        """Retrieves the path of the source directory.

        Returns:
          str: path of the source directory or None if not available.
        """
        return self._source_directory_path

    def GetSourcePackageFilename(self):
        """Retrieves the filename of the source package.

        This function downloads the source package if not done so previously.

        Returns:
          str: filename of the source package or None if not available.
        """
        return self._source_package_filename

    def GetSourcePackagePath(self):
        """Retrieves the path of the source package.

        This function downloads the source package if not done so previously.

        Returns:
          str: path of the source package or None if not available.
        """
        return self._source_package_filename


class TestSubprocess:
    """Stand-in for the subprocess module that records calls.

    Attributes:
      commands (list[str]): commands that have been called.
    """

    PIPE = -1

    def __init__(self, exit_codes=None, side_effect=None, output=b""):
        """Initializes a subprocess stand-in.

        Args:
          exit_codes (Optional[dict[str, int]]): exit code per command substring,
              where commands that do not match have exit code 0.
          side_effect (Optional[function]): function that is called with the
              command, for example to create the files the command would create.
          output (Optional[bytes]): output of processes created with Popen.
        """
        super().__init__()
        self._exit_codes = exit_codes or {}
        self._output = output
        self._side_effect = side_effect
        self.commands = []

    def _GetExitCode(self, command):
        """Determines the exit code of a command.

        Args:
          command (str): command.

        Returns:
          int: exit code.
        """
        for substring, exit_code in self._exit_codes.items():
            if substring in command:
                return exit_code
        return 0

    # pylint: disable=invalid-name,unused-argument

    def call(self, command, shell=False):
        """Records a call.

        Args:
          command (str): command.
          shell (Optional[bool]): True if the command is run in a shell.

        Returns:
          int: exit code.
        """
        self.commands.append(command)
        if self._side_effect:
            self._side_effect(command)
        return self._GetExitCode(command)

    def Popen(self, arguments, **unused_kwargs):
        """Records the creation of a process.

        Args:
          arguments (list[str]): command line arguments.

        Returns:
          TestProcess: process.
        """
        command = " ".join(arguments)
        self.commands.append(command)
        return TestProcess(self._GetExitCode(command), self._output)


class TestProcess:
    """Stand-in for a subprocess.Popen object.

    Attributes:
      returncode (int): exit code of the process.
    """

    def __init__(self, returncode, output):
        """Initializes a process.

        Args:
          returncode (int): exit code of the process.
          output (bytes): output of the process.
        """
        super().__init__()
        self._output = output
        self.returncode = returncode

    def __enter__(self):
        """Make this work with the 'with' statement.

        Returns:
          object: the object itself.
        """
        return self

    def __exit__(self, unused_type, unused_value, unused_traceback):
        """Make this work with the 'with' statement."""

    def communicate(self):  # pylint: disable=invalid-name
        """Retrieves the output.

        Returns:
          tuple[bytes, bytes]: stdout and stderr output.
        """
        return self._output, b""


class TestPlatform:
    """Stand-in for the platform module."""

    def __init__(self, machine="x86_64", bits="64bit", operating_system="Linux"):
        """Initializes a platform stand-in.

        Args:
          machine (Optional[str]): machine type.
          bits (Optional[str]): architecture of the Python executable.
          operating_system (Optional[str]): name of the operating system.
        """
        super().__init__()
        self._bits = bits
        self._machine = machine
        self._operating_system = operating_system

    # pylint: disable=invalid-name

    def architecture(self):
        """Retrieves the architecture.

        Returns:
          tuple[str, str]: bits and linkage.
        """
        return self._bits, ""

    def machine(self):
        """Retrieves the machine type.

        Returns:
          str: machine type.
        """
        return self._machine

    def system(self):
        """Retrieves the operating system.

        Returns:
          str: name of the operating system.
        """
        return self._operating_system


class _TestOSPath:
    """Stand-in for the os.path module."""

    def __init__(self, existing_paths):
        """Initializes an os.path stand-in.

        Args:
          existing_paths (dict[str, bool]): whether specific paths exist.
        """
        super().__init__()
        self._existing_paths = existing_paths

    def __getattr__(self, name):
        """Retrieves an attribute of os.path.

        Args:
          name (str): name of the attribute.

        Returns:
          object: attribute.
        """
        return getattr(os.path, name)

    def exists(self, path):  # pylint: disable=invalid-name
        """Determines if a path exists.

        Args:
          path (str): path.

        Returns:
          bool: True if the path exists.
        """
        if path in self._existing_paths:
            return self._existing_paths[path]
        return os.path.exists(path)


class TestOS:
    """Stand-in for the os module.

    Attributes:
      path (object): stand-in for the os.path module.
    """

    def __init__(self, existing_paths=None, remove_error=None):
        """Initializes an os stand-in.

        Args:
          existing_paths (Optional[dict[str, bool]]): whether specific paths exist.
          remove_error (Optional[Exception]): error raised by remove.
        """
        super().__init__()
        self._remove_error = remove_error
        self.path = _TestOSPath(existing_paths or {})

    def __getattr__(self, name):
        """Retrieves an attribute of os.

        Args:
          name (str): name of the attribute.

        Returns:
          object: attribute.
        """
        return getattr(os, name)

    def remove(self, path):  # pylint: disable=invalid-name
        """Removes a file.

        Args:
          path (str): path of the file.

        Raises:
          Exception: the error provided on initialization.
        """
        if self._remove_error:
            raise self._remove_error
        os.remove(path)


class TestSourcePackageHelper:
    """Source helper stand-in with configurable properties.

    Attributes:
      project_name (str): name of the project.
    """

    def __init__(
        self,
        project_name="test",
        project_version="1.0",
        source_directory_path="test-1.0",
        source_package_path="test-1.0.tar.gz",
    ):
        """Initializes a source helper.

        Args:
          project_name (Optional[str]): name of the project.
          project_version (Optional[str]): version of the project.
          source_directory_path (Optional[str]): path of the source directory.
          source_package_path (Optional[str]): path of the source package.
        """
        super().__init__()
        self._project_version = project_version
        self._source_directory_path = source_directory_path
        self._source_package_path = source_package_path
        self.project_name = project_name

    def GetProjectVersion(self):
        """Retrieves the project version.

        Returns:
          str: version.
        """
        return self._project_version

    def GetSourceDirectoryPath(self):
        """Retrieves the path of the source directory.

        Returns:
          str: path.
        """
        return self._source_directory_path

    def GetSourcePackageFilename(self):
        """Retrieves the filename of the source package.

        Returns:
          str: filename.
        """
        if not self._source_package_path:
            return None
        return os.path.basename(self._source_package_path)

    def GetSourcePackagePath(self):
        """Retrieves the path of the source package.

        Returns:
          str: path.
        """
        return self._source_package_path


class TestGlob:
    """Stand-in for the glob module that ignores specific patterns."""

    def __init__(self, excluded_pattern):
        """Initializes a glob stand-in.

        Args:
          excluded_pattern (str): glob patterns containing this substring match
              nothing.
        """
        super().__init__()
        self._excluded_pattern = excluded_pattern

    def glob(self, pattern):  # pylint: disable=invalid-name
        """Retrieves the paths that match a pattern.

        Args:
          pattern (str): glob pattern.

        Returns:
          list[str]: paths.
        """
        if self._excluded_pattern in pattern:
            return []
        return glob.glob(pattern)
