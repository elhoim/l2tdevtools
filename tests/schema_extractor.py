#!/usr/bin/env python3
"""Tests for the SQLite database schema extractor tool."""

import contextlib
import logging
import os
import sqlite3
import unittest

from tools import schema_extractor

from tests import test_lib


class SQLiteSchemaExtractorTest(test_lib.BaseTestCase):
    """Tests for the SQLite database file schema extractor."""

    _TEST_SCHEMA = {
        "moz_downloads": (
            "CREATE TABLE moz_downloads (id INTEGER PRIMARY KEY, name TEXT, "
            "source TEXT, target TEXT, tempPath TEXT, startTime INTEGER, endTime "
            "INTEGER, state INTEGER, referrer TEXT, entityID TEXT, currBytes "
            "INTEGER NOT NULL DEFAULT 0, maxBytes INTEGER NOT NULL DEFAULT -1, "
            "mimeType TEXT, preferredApplication TEXT, preferredAction INTEGER "
            "NOT NULL DEFAULT 0, autoResume INTEGER NOT NULL DEFAULT 0)"
        )
    }

    _TEST_FORMATTED_SCHEMA = """\
      'moz_downloads': (
          'CREATE TABLE moz_downloads (id INTEGER PRIMARY KEY, name TEXT, '
          'source TEXT, target TEXT, tempPath TEXT, startTime INTEGER, '
          'endTime INTEGER, state INTEGER, referrer TEXT, entityID TEXT, '
          'currBytes INTEGER NOT NULL DEFAULT 0, maxBytes INTEGER NOT NULL '
          'DEFAULT -1, mimeType TEXT, preferredApplication TEXT, '
          'preferredAction INTEGER NOT NULL DEFAULT 0, autoResume INTEGER NOT '
          'NULL DEFAULT 0)')}]"""

    def testFormatSchema(self):
        """Tests the FormatSchema function."""
        test_extractor = schema_extractor.SQLiteSchemaExtractor()
        schema = test_extractor.FormatSchema(self._TEST_SCHEMA)

        self.assertEqual(schema, self._TEST_FORMATTED_SCHEMA)

    def testGetDatabaseSchema(self):
        """Tests the GetDatabaseSchema function."""
        test_path = self._GetTestFilePath(["downloads.sqlite"])
        self._SkipIfPathNotExists(test_path)

        test_extractor = schema_extractor.SQLiteSchemaExtractor()
        schema = test_extractor.GetDatabaseSchema(test_path)

        self.assertEqual(schema, self._TEST_SCHEMA)

    def testFormatSchemaMultipleTables(self):
        """Tests the FormatSchema function with multiple tables and quotes."""
        test_extractor = schema_extractor.SQLiteSchemaExtractor()
        schema = test_extractor.FormatSchema(
            {"b": "CREATE TABLE b (x)", "a": "CREATE TABLE a (x DEFAULT 'y')"}
        )
        self.assertEqual(
            schema,
            "      'a': (\n"
            "          'CREATE TABLE a (x DEFAULT \\'y\\')'),\n"
            "      'b': (\n"
            "          'CREATE TABLE b (x)')}]",
        )

    def testGetDatabaseSchemaUnsupportedFile(self):
        """Tests GetDatabaseSchema with a file that is not a database."""
        test_extractor = schema_extractor.SQLiteSchemaExtractor()

        with test_lib.TempWorkingDirectory():
            test_lib.CreateTestFile("file", "not a database" * 100)
            with self.assertLogs(level=logging.ERROR):
                self.assertIsNone(test_extractor.GetDatabaseSchema("file"))


class SchemaExtractorScriptTest(test_lib.BaseTestCase):
    """Tests for the Main function."""

    def _CreateDatabase(self, path, query=None):
        """Creates a SQLite database file.

        Args:
          path (str): path of the database file.
          query (Optional[str]): query to run.
        """
        with contextlib.closing(sqlite3.connect(path)) as database:
            if query:
                database.execute(query)
            database.commit()

    def testMain(self):
        """Tests the Main function."""
        copied = []

        class TestPyperclip:
            """Stand-in for the pyperclip module."""

            def copy(self, data):  # pylint: disable=invalid-name
                """Records copied data.

                Args:
                  data (str): data to copy.
                """
                copied.append(data)

        expected_schema = "      'a': (\n          'CREATE TABLE a (x)')}]"

        with test_lib.TempWorkingDirectory():
            self._CreateDatabase("database", query="CREATE TABLE a (x)")

            for pyperclip, arguments, expected_output in (
                (None, [], f"{expected_schema:s}\n"),
                (TestPyperclip(), [], f"{expected_schema:s}\n"),
                (TestPyperclip(), ["--to-clipboard"], ""),
            ):
                with test_lib.ReplaceAttribute(
                    schema_extractor, "pyperclip", pyperclip
                ):
                    exit_code, output = test_lib.RunMain(
                        schema_extractor, [*arguments, "database"]
                    )

                self.assertEqual(exit_code, 0)
                self.assertEqual(output, expected_output)

        self.assertEqual(copied, [expected_schema])

    def testMainFailures(self):
        """Tests the Main function with unsupported input."""
        with test_lib.TempWorkingDirectory():
            self._CreateDatabase("empty")

            for path, expected_message in (
                ("bogus", "No such database file: bogus"),
                ("empty", "Unable to determine schema from database file: empty"),
            ):
                exit_code, output = test_lib.RunMain(schema_extractor, [path])

                self.assertEqual(exit_code, 1)
                self.assertIn(expected_message, output)

    def testRunScript(self):
        """Tests running the script as a program."""
        with test_lib.TempWorkingDirectory() as temp_directory:
            path = os.path.join(temp_directory, "bogus")
            exit_code, output = test_lib.RunScript("schema_extractor.py", [path])

        self.assertEqual(exit_code, 1)
        self.assertIn("No such database file: ", output)


if __name__ == "__main__":
    unittest.main()
