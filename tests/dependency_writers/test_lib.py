"""Dependency writer related functions and classes for testing."""

import os

from l2tdevtools import dependencies
from l2tdevtools import project_config

from tests import test_lib


def CreateProjectDefinition(name, **attributes):
    """Creates a project definition for testing.

    Args:
      name (str): name of the project.
      attributes (dict[str, object]): attributes of the project definition.

    Returns:
      ProjectDefinition: project definition.
    """
    project_definition = project_config.ProjectDefinition()
    project_definition.description_long = "Long description of the project."
    project_definition.description_short = "Short description."
    project_definition.homepage_url = f"https://github.com/log2timeline/{name:s}"
    project_definition.maintainer = "Test Maintainers <test@example.com>"
    project_definition.name = name
    project_definition.name_description = "Test"
    for attribute_name, value in attributes.items():
        setattr(project_definition, attribute_name, value)

    return project_definition


def WriteFile(
    writer_class,
    project_definition,
    dependencies_data="",
    test_dependencies_data="",
    paths=(),
    files=None,
    output_path=None,
):
    """Runs a dependency file writer in a temporary directory.

    Args:
      writer_class (type): dependency file writer class.
      project_definition (ProjectDefinition): project definition.
      dependencies_data (Optional[str]): content of dependencies.ini.
      test_dependencies_data (Optional[str]): content of test_dependencies.ini.
      paths (Optional[list[str]]): paths to create, where "/" is used as path
          separator and a path that ends with "/" is a directory.
      files (Optional[dict[str, str]]): content of files to create.
      output_path (Optional[str]): path of the output file, where None represents
          the PATH of the writer.

    Returns:
      str: content of the output file.
    """
    output_path = output_path or writer_class.PATH

    with test_lib.TempWorkingDirectory():
        test_lib.CreateTestFile("dependencies.ini", dependencies_data)
        test_lib.CreateTestFile("test_dependencies.ini", test_dependencies_data)

        for path in paths:
            if path.endswith("/"):
                os.makedirs(os.path.join(*path[:-1].split("/")), exist_ok=True)
            else:
                test_lib.CreateTestFiles([path])

        for path, data in (files or {}).items():
            test_lib.CreateTestFile(os.path.join(*path.split("/")), data)

        output_directory = os.path.dirname(output_path)
        if output_directory:
            os.makedirs(output_directory, exist_ok=True)

        dependency_helper = dependencies.DependencyHelper()
        writer = writer_class(
            test_lib.L2TDEVTOOLS_PATH, project_definition, dependency_helper
        )
        writer.Write()

        return test_lib.ReadTestFile(output_path)
