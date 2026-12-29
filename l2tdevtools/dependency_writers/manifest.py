"""Writers for MANIFEST.in and MANIFEST.test_data.in files."""

import glob
import os

from l2tdevtools.dependency_writers import interface


class ManifestTestDataWriter(interface.DependencyFileWriter):
    """MANIFEST.test_data.in file writer."""

    PATH = "MANIFEST.test_data.in"

    _PROJECT_FILES = ("ACKNOWLEDGEMENTS", "AUTHORS", "LICENSE", "README", "README.md")

    _TESTS_RULES = (
        "# The test scripts are not required in a binary distribution package they",
        "# are considered source distribution files and excluded by find_package().",
        "recursive-include tests *.py",
    )

    _UTILS_FILES = (
        ("utils/__init__.py", "utils/dependencies.py"),
        ("utils/check_dependencies.py", "utils/export_date_time_values.py"),
    )

    def _GetTestDataRules(self):
        """Retrieves the rules for the test data.

        Returns:
          list[str]: lines containing the rules for the test data.
        """
        return ["recursive-include test_data *"]

    def Write(self):
        """Writes a MANIFEST.in or MANIFEST.test_data.in file."""
        python_module_name = self._project_definition.name

        if self._project_definition.name.endswith("-kb"):
            python_module_name = "".join([python_module_name[:-3], "rc"])

        project_files = [path for path in self._PROJECT_FILES if os.path.isfile(path)]
        dependencies_files, utils_files = [
            [path for path in paths if os.path.isfile(path)]
            for paths in self._UTILS_FILES
        ]
        dependencies_files = ["dependencies.ini", "run_tests.py"] + dependencies_files

        file_content = [
            f"include {' '.join(project_files):s}",
            f"include {' '.join(dependencies_files):s}",
        ]
        if utils_files:
            file_content.append(f"include {' '.join(utils_files):s}")

        file_content.extend(["exclude .gitignore", "exclude *.pyc"])

        for path in ("config", "data"):
            if os.path.isdir(path):
                file_content.append(f"recursive-include {path:s} *")

        yaml_glob = os.path.join(python_module_name, "**", "*.yaml")
        if glob.glob(yaml_glob, recursive=True):
            file_content.append(f"recursive-include {python_module_name:s} *.yaml")

        file_content.append(f"recursive-exclude {python_module_name:s} *.pyc")

        for path in ("scripts", "tools"):
            if os.path.isdir(path):
                file_content.extend(
                    [
                        f"recursive-include {path:s} *.py",
                        f"recursive-exclude {path:s} *.pyc",
                    ]
                )

        if os.path.isdir("test_data"):
            file_content.extend(self._GetTestDataRules())

        file_content.extend(self._TESTS_RULES)
        file_content.append("")

        with open(self.PATH, "w", encoding="utf-8") as file_object:
            file_object.write("\n".join(file_content))


class ManifestWriter(ManifestTestDataWriter):
    """MANIFEST.in file writer."""

    PATH = "MANIFEST.in"

    def _GetTestDataRules(self):
        """Retrieves the rules for the test data.

        The test data is only excluded if the project has a separate
        MANIFEST.test_data.in file.

        Returns:
          list[str]: lines containing the rules for the test data.
        """
        if not os.path.isfile(ManifestTestDataWriter.PATH):
            return super()._GetTestDataRules()

        return [
            (
                "# Do not include the test data otherwise the sdist will be too large "
                "for PyPI."
            ),
            "recursive-exclude test_data *",
        ]
