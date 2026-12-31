import copy
import json
from pathlib import Path


SETTINGS_PATH = Path(__file__).resolve().with_name("pal_settings.json")
SCHEMA_VERSION = 1
PERSONALITIES = (
    "Friendly Companion",
    "Professional Assistant",
    "Playful and Witty",
    "Calm and Supportive",
    "Study Partner",
    "Coding Assistant",
    "Creative Companion",
    "Minimal and Direct",
    "Philosophical Thinker",
)
ANSWER_STYLES = ("brief", "balanced", "detailed", "deep")

DEFAULT_SETTINGS = {
    "schema_version": SCHEMA_VERSION,
    "speech_enabled": True,
    "language_mode": "auto",
    "personality": "Friendly Companion",
    "custom_personality": "",
    "answer_style": "balanced",
    "theme": "dark",
    "ollama_url": "http://localhost:11434",
    "model": "qwen2.5",
    "ollama_connect_timeout": 3,
    "ollama_read_timeout": 120,
    "logo_path": "assets/branding/pal_wordmark_64.png",
}


def load_settings(path=SETTINGS_PATH):
    """Load known settings and return them with any recovery warnings."""
    settings = copy.deepcopy(DEFAULT_SETTINGS)
    warnings = []

    try:
        raw_settings = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return settings, warnings
    except (OSError, UnicodeError) as error:
        warnings.append(f"Could not read settings; defaults are in use: {error}")
        return settings, warnings

    try:
        saved = json.loads(raw_settings)
    except json.JSONDecodeError as error:
        warnings.append(f"Settings JSON is malformed; defaults are in use: {error}")
        return settings, warnings

    if not isinstance(saved, dict):
        warnings.append("Settings must contain a JSON object; defaults are in use.")
        return settings, warnings

    if saved.get("schema_version", SCHEMA_VERSION) != SCHEMA_VERSION:
        warnings.append("Settings version differs; recognized values were loaded.")

    for key, value in saved.items():
        if key == "schema_version":
            continue
        if key not in settings:
            continue
        if _is_valid_setting(key, value):
            settings[key] = value
        else:
            warnings.append(f"Ignored invalid setting: {key}.")

    return settings, warnings


def save_settings(settings, path=SETTINGS_PATH):
    """Atomically save supported, validated preferences to the local JSON file."""
    validated = copy.deepcopy(DEFAULT_SETTINGS)
    for key, value in settings.items():
        if key in validated and key != "schema_version" and _is_valid_setting(key, value):
            validated[key] = value

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(validated, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(path)


def _is_valid_setting(key, value):
    if key == "speech_enabled":
        return isinstance(value, bool)
    if key == "language_mode":
        return value in ("auto", "en", "xh")
    if key == "personality":
        return value in PERSONALITIES
    if key == "answer_style":
        return value in ANSWER_STYLES
    if key == "custom_personality":
        return isinstance(value, str) and len(value) <= 3000
    if key == "theme":
        return value in ("dark", "light")
    if key in ("ollama_url", "model", "logo_path"):
        return isinstance(value, str) and bool(value.strip())
    if key in ("ollama_connect_timeout", "ollama_read_timeout"):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
    return False
