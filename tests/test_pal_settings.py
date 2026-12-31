import json
import tempfile
import unittest
from pathlib import Path

from pal_settings import DEFAULT_SETTINGS, load_settings, save_settings


class SettingsTests(unittest.TestCase):
    def test_missing_and_malformed_settings_use_defaults_with_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pal_settings.json"

            settings, warnings = load_settings(path)
            self.assertEqual(settings, DEFAULT_SETTINGS)
            self.assertEqual(warnings, [])

            path.write_text("{invalid", encoding="utf-8")
            settings, warnings = load_settings(path)
            self.assertEqual(settings, DEFAULT_SETTINGS)
            self.assertTrue(any("malformed" in warning for warning in warnings))

    def test_invalid_values_are_ignored_and_valid_values_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pal_settings.json"
            path.write_text(
                json.dumps(
                    {
                        "speech_enabled": False,
                        "theme": "neon",
                        "language_mode": "xh",
                    }
                ),
                encoding="utf-8",
            )

            settings, warnings = load_settings(path)
            self.assertFalse(settings["speech_enabled"])
            self.assertEqual(settings["theme"], DEFAULT_SETTINGS["theme"])
            self.assertEqual(settings["language_mode"], "xh")
            self.assertTrue(warnings)

            save_settings(settings, path)
            saved, warnings = load_settings(path)
            self.assertFalse(warnings)
            self.assertEqual(saved, settings)


if __name__ == "__main__":
    unittest.main()
