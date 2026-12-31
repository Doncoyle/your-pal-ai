import os
import time
from pathlib import Path

from gtts import gTTS
from gtts.tts import gTTSError


VOICE_PATH = Path(__file__).resolve().with_name("pal_voice.mp3")
LANGUAGE_FALLBACKS = {
    "en-gb": "en",
    "en-au": "en",
    "en-us": "en",
    "zh-cn": "zh-CN",
}


def detect_tts_language(text):
    """Use opening-word cues to choose the closest requested speech language."""
    words = text.lower().split()[:12]
    tokens = [word.strip(".,!?;:\"'()[]{}") for word in words]
    token_set = set(tokens)
    opening = " ".join(tokens)

    if any(0x3400 <= ord(character) <= 0x9FFF for character in text[:100]):
        return "zh-cn"
    if token_set.intersection(
        {
            "asante",
            "habari",
            "hapana",
            "hujambo",
            "jambo",
            "karibu",
            "kwaheri",
            "mambo",
            "ndiyo",
            "pole",
            "shikamoo",
            "sijambo",
            "tafadhali",
        }
    ):
        return "sw"
    if any(
        cue in token_set or f" {cue} " in f" {opening} "
        for cue in (
            "arvo",
            "barbie",
            "brekkie",
            "fair dinkum",
            "g'day",
            "no worries",
            "servo",
            "ute",
        )
    ):
        return "en-au"
    if token_set.intersection(
        {
            "apartment",
            "center",
            "color",
            "cookie",
            "elevator",
            "favorite",
            "fries",
            "organize",
            "sidewalk",
            "soccer",
            "trash",
            "truck",
            "vacation",
        }
    ):
        return "en-us"
    if token_set.intersection(
        {
            "brilliant",
            "cheers",
            "colour",
            "favourite",
            "flat",
            "holiday",
            "lorry",
            "organise",
            "postcode",
            "queue",
            "rubbish",
        }
    ):
        return "en-gb"
    if token_set.intersection(
        {
            "a",
            "and",
            "are",
            "can",
            "could",
            "for",
            "hello",
            "here",
            "how",
            "i",
            "is",
            "it",
            "my",
            "of",
            "please",
            "thank",
            "thanks",
            "that",
            "the",
            "this",
            "to",
            "we",
            "what",
            "with",
            "would",
            "you",
            "certainly",
            "sure",
            "absolutely",
            "yes",
        }
    ):
        return "en-gb"
    return "en-us"


class SpeechService:
    """Replaceable speech adapter backed by online Google Text-to-Speech."""

    def __init__(self, voice_path=VOICE_PATH):
        self.voice_path = Path(voice_path)

    def speak(self, text):
        """Generate an MP3 and ask Windows to play it."""
        language = detect_tts_language(text)
        try:
            try:
                speech = gTTS(text=text, lang=language, slow=False)
            except ValueError:
                fallback_language = LANGUAGE_FALLBACKS.get(language)
                if fallback_language is None:
                    raise
                speech = gTTS(text=text, lang=fallback_language, slow=False)

            speech.save(str(self.voice_path))
            time.sleep(0.5)
            command = f'start "" "{self.voice_path}"'
            if os.system(command) != 0:
                raise OSError("Windows could not open the generated audio file.")
        except (gTTSError, OSError, ValueError) as error:
            raise RuntimeError(f"Speech could not be generated or played: {error}") from error
