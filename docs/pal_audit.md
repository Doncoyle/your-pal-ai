# Pal Stage 0 Audit and Baseline

Audit date: 2026-12-28

## Project map

- `pal.py` is the command-line and Tkinter application entry point.
- `pal_ui.py` implements the Tkinter desktop chat. It sends chat and speech work
  to worker threads; conversation history is held in memory for the current run.
- `pal_chat.py` calls the local Ollama HTTP API (`/api/chat`, `/api/tags`) and
  builds the system prompt. The default model is `qwen2.5`.
- `pal_settings.py` loads and atomically saves a version-1 JSON settings file
  next to the application. Current language choices are automatic, English, and
  isiXhosa.
- `pal_speech.py` uses gTTS for speech output. This requires internet access;
  there is no microphone capture or speech recognition.
- `tests/` contains chat, settings, and speech unit tests.
- `requirements.txt` lists `requests>=2.31` and `gTTS>=2.5`. Python itself is
  not version-pinned; the inspected runtime is Python 3.14.3 on Windows.

No separate avatar implementation, disk-backed conversation-history store,
language resource packs, or travel/cultural data service was found in the
inspected project files. Existing user preferences are persisted locally.

## Baseline

| Check | Result |
|---|---|
| Regression tests | `python -m unittest discover -s tests -v`: 7 passed, 0 failed (0.115 s) |
| Core-module import time | 1.955 s in one measured Python process; this is not GUI startup time |
| Working set after core-module imports | 36.7 MiB in the same process |
| GUI startup / idle RAM | Not measured; an interactive desktop launch was not part of this headless baseline |
| Chat response latency | Not measurable: no `ollama` executable was found on PATH and `localhost:11434/api/tags` did not respond within the 3-second probe |
| Current dependency versions | requests 2.34.2; gTTS 2.5.4 |

The latency and memory figures are environment-specific observations, not
performance guarantees. A real chat latency baseline requires an installed
Ollama model and a representative prompt on target hardware.

## Existing behavior and integration points

- English/isiXhosa behavior currently comes from the system prompt and a saved
  language-mode setting, not a language identification library.
- The prompt says Pal adapts to many languages and dialects, but there is no
  capability registry, calibrated confidence, abstention, evidence tracking,
  or language evaluation corpus.
- The Tkinter UI is a single chat view. It already has settings controls,
  theme handling, busy/error states, and background request handling that can
  serve as integration points.
- Preferences are separate from the in-memory chat transcript. Closing the app
  loses chat history.
- Speech output sends text to the online gTTS service; there is no speech input
  or local audio pipeline. This network behavior must remain explicit.
- Existing tests cover Ollama request construction, language/personality
  prompt selection, settings recovery/round-trip, and speech language fallback.
  They do not cover GUI behavior, data export/deletion, avatars, or persistent
  chat history.

## Dependency assessment for planning

No new dependency is proposed for Stage 0. The current direct dependencies
remain `requests` (Apache-2.0; already installed) and `gTTS` (MIT; already
installed, but online service required).

Language-ID candidates checked against current PyPI metadata:

| Candidate | License / artifact observation | Assessment |
|---|---|---|
| `langdetect` 1.0.9 | MIT; universal wheel 0.95 MiB. Advertises 55 languages, including Swahili, but not isiXhosa. Classifiers stop at Python 3.8. | Small candidate for evaluation only; short-text and code-switching quality and Python 3.14 behavior must be tested. Not sufficient alone for Pal's target languages. |
| `lingua-language-detector` 2.2.0 | Apache-2.0 project classifier; PyPI metadata has no explicit license value. Windows CPython 3.14 x64 wheel is 162.19 MiB. | Python 3.14-compatible artifact, but its download size conflicts with the low-resource target. Measure detection quality, runtime memory, and actual license metadata before considering it. |
| `fasttext-wheel` 0.9.2 | MIT; PyPI lists no CPython 3.14 Windows wheel. | Do not select for the current Python runtime without a maintained compatible build and a separately licensed, evaluated model. |

Package sizes are compressed PyPI artifacts observed on the audit date and
vary by platform. They do not include optional model files or runtime memory.
Sources: [langdetect on PyPI](https://pypi.org/project/langdetect/),
[lingua-language-detector on PyPI](https://pypi.org/project/lingua-language-detector/),
and [fasttext-wheel on PyPI](https://pypi.org/project/fasttext-wheel/).

No model, dataset, map tiles, or content source is approved by this audit.
Licenses, terms, language coverage, download sizes, and hardware impact must be
checked before introducing any of them.

## Proposed staged integration plan

Each stage is a separate review point. File names below are provisional and
should be narrowed after the preceding stage is approved.

| Stage | Likely files | Dependencies / size | Key risks and tests |
|---|---|---|---|
| 1. Language foundation | Add `capability_registry.py`, `language_detection.py`, `data/capabilities.json`; update `pal_settings.py`, `pal_chat.py`, `pal_ui.py`; add focused unit/evaluation tests. | Start with Python standard library. Evaluate ID candidates above before selecting one. | Avoid claiming detection for unsupported languages; include abstention, NFC preservation, mixed-language handling, response preference migration, and identity-inference probes. Preserve English/isiXhosa regression behavior. |
| 2. Knowledge and Culture Explorer | Add pack manifest/validation and source retrieval modules plus starter data only after source review; add explorer UI incrementally. | Prefer `sqlite3`/FTS where adequate (standard library); no vector model until retrieval evaluation and license/size review. | Source licensing, provenance/citation enforcement, and avoiding unsupported regional/cultural claims. Test invalid packs, citation allow-listing, and empty retrieval behavior. |
| 3. Tutor | Add curated lesson data and `learning_storage.py`; add tutor UI and data controls. | `sqlite3` and an SM-2 baseline can use the standard library. | Keep user data separate from chat; test persistence, export, reset/delete, and reviewed-content-only lesson behavior. |
| 4. Regional analysis | Add evidence-based analysis and correction/report flow; focused UI and tests. | No new dependency until approved sources and evaluation justify one. | Default to insufficient evidence for short text; never infer identity or location. Test profiling prompts and required caveats. |
| 5. Translation and phrase assistant | Add a provider interface and curated phrase content; integrate only an evaluated, licensed offline engine if selected. | Model/runtime choice, license, and download size remain unresolved; no mandatory cloud API. | Do not imply generated text is verified translation. Test uncertainty, regional alternatives, and unsupported-language fallback. |
| 6. Speech | Extend speech UI/service only after selecting an optional, local ASR/TTS path and documenting model files. | No new package/model selected. Candidate engine/model licenses, sizes, Python 3.14 compatibility, and resource needs require research. | Transcript must be separate/editable; recording requires explicit user action; test no audio retention by default and label synthetic voice. |
| 7. Travel Companion | Add editable itinerary data, travel source adapters, and UI; make online lookups explicit. | Existing `requests` may suffice; any map/routing service or data source needs terms and rate-limit review. | No invented live facts. Test offline labels, source links/check dates, and no fabricated prices/schedules. |
| 8. Coach, polish, and expansion | Add reviewed role-play scenarios, accessibility work, data management, performance/evaluation documentation, and packaging changes as justified. | No additional dependencies selected at this point. | Avoid dead controls and regressions; run full regression and feature evaluations before claiming support. |

### Review gate

Stage 0 is complete. No feature code or dependency changes have been made. The
plan should be reviewed before Stage 1 begins. No blocking question was found
during inspection; the key unresolved implementation choice is which language
identification approach meets quality and resource targets on the project's
actual target machines.
