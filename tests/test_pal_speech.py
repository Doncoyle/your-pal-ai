import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pal_speech import SpeechService, detect_tts_language


class SpeechServiceTests(unittest.TestCase):
    def test_language_detection_uses_opening_cues(self):
        samples = {
            "G'day, no worries!": "en-au",
            "Cheers, the colour is lovely.": "en-gb",
            "The color is great.": "en-us",
            "Habari, karibu!": "sw",
            "你好，很高兴认识你。": "zh-cn",
        }
        for text, expected in samples.items():
            with self.subTest(text=text):
                self.assertEqual(detect_tts_language(text), expected)

    def test_unsupported_accent_code_falls_back_to_gtts_english(self):
        languages = []

        class FakeSpeech:
            def save(self, path):
                Path(path).touch()

        def fake_gtts(**kwargs):
            languages.append(kwargs["lang"])
            if kwargs["lang"] == "en-au":
                raise ValueError("language not supported")
            return FakeSpeech()

        with tempfile.TemporaryDirectory() as directory:
            voice_path = Path(directory) / "voice.mp3"
            with (
                patch("pal_speech.gTTS", side_effect=fake_gtts),
                patch("pal_speech.os.system", return_value=0) as play,
                patch("pal_speech.time.sleep"),
            ):
                SpeechService(voice_path).speak("G'day, no worries!")

            self.assertEqual(languages, ["en-au", "en"])
            play.assert_called_once()
            self.assertTrue(voice_path.exists())


if __name__ == "__main__":
    unittest.main()
