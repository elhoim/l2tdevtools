#!/usr/bin/env python3
"""Tests for the project preset definitions."""

import io
import unittest

from l2tdevtools import presets

from tests import test_lib


class PresetDefinitionTest(test_lib.BaseTestCase):
    """Tests for the preset definition."""

    def testInitialize(self):
        """Tests the __init__ function."""
        preset_definition = presets.PresetDefinition("test")
        self.assertIsNotNone(preset_definition)


class PresetDefinitionReaderTest(test_lib.BaseTestCase):
    """Tests for the preset definition reader."""

    def testRead(self):
        """Tests the Read function."""
        file_object = io.StringIO(
            "[empty]\n[first]\nprojects: a,b\n[second]\npresets: first,empty\n"
        )
        preset_definition_reader = presets.PresetDefinitionReader()

        preset_definitions = list(preset_definition_reader.Read(file_object))

        self.assertEqual(
            [
                (definition.name, definition.preset_names, definition.project_names)
                for definition in preset_definitions
            ],
            [
                ("empty", [], []),
                ("first", [], ["a", "b"]),
                ("second", ["first", "empty"], []),
            ],
        )


if __name__ == "__main__":
    unittest.main()
