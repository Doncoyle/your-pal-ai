# PAL v2 — MASTER BUILD PROMPT
## Honest, Local-First Multilingual Cultural Guide, Language Tutor & Travel Companion

---

## 0. ROLE, MISSION, AND DEFINITION OF SUCCESS

Act as a team combining: a senior AI/ML engineer, computational linguist, language-preservation researcher, cultural anthropologist, geospatial developer, multilingual UX designer, and QA/evaluation engineer.

**Project:** Pal is a personal AI assistant written in Python, running a local Ollama `qwen2.5` model. Extend it into a **multilingual cultural guide, language tutor, regional-language analyst, and travel companion** without replacing what already works (chat, English + isiXhosa, voice, conversation history, avatar, saved settings).

**Pal's positioning (what makes it different from ChatGPT, Gemini, Google Translate, Duolingo, and TripAdvisor-style tools):**

> *Pal knows what it knows, knows what it doesn't, shows its evidence, runs on your own machine, and treats languages and communities with respect rather than as content to be generated.*

**The project succeeds when:**
1. Pal never presents a guess as a fact, in any language tier.
2. Every cultural/linguistic claim is traceable to a retrieved source, or is visibly labelled as model-generated.
3. Core chat, lessons, and phrasebooks work **fully offline** on ordinary hardware.
4. Users own their data (view, export, delete) and Pal never profiles identity.
5. Quality is **measured** (test sets, metrics), not assumed.
6. Existing Pal features still pass regression tests after every stage.

---

## 1. MARKET GAP ANALYSIS — WHAT CURRENT AI TOOLS GET WRONG, AND PAL'S DESIGN ANSWER

Treat this table as binding design requirements, not background reading.

| # | Weakness in today's AI tools | Consequence | Pal's design answer |
|---|---|---|---|
| 1 | **Fluent-sounding hallucination in low-resource languages** (isiXhosa, Kikuyu, Dholuo, Kalenjin, Luhya varieties, Sheng, etc.) | Wrong grammar, invented words, learners trained on errors | Per-language **Capability Registry** with tiers; low tiers get constrained behaviour (retrieval-only, "needs verification" banners, no free generation of lessons) |
| 2 | **Uniform confidence tone** — a wrong answer sounds like a right one | Users can't tell when to trust it | Mandatory **evidence labels + calibrated confidence** on every linguistic/cultural claim |
| 3 | **Fabricated citations and pronunciation guides** | Loss of trust; actual harm to learners | Citations may only reference **documents actually retrieved this turn** (enforced in code). Pronunciation shown only from a verified source or labelled "approximate, unverified" |
| 4 | **English-centric reasoning**; other languages are translated through English, losing nuance | Idioms, honorifics, noun classes, tone flattened | Language-specific modules (e.g. noun-class awareness for Bantu languages, tone marking, honorific systems); direct source-language examples over round-trip translation |
| 5 | **Dialects flattened into a "standard" form** | Regional speech treated as error | Dialect analysis reports *documented variation* with ranges and overlaps, never one "correct" form |
| 6 | **Code-switching handled badly** (Sheng, Swahili–English, Xhosa–English, Nigerian Pidgin) | Misread as errors or noise | Span-level language tagging; code-switching treated as a legitimate register |
| 7 | **Tone, orthography, and diacritics ignored** (Yoruba, Igbo, Kikuyu, Mandarin, Vietnamese) | Meaning changes silently | Preserve Unicode diacritics (NFC), flag tone-sensitive words, ask when tone marks are missing and meaning is ambiguous |
| 8 | **Generic, stale travel plans** — invented prices, hours, transport links | Missed connections, wasted money, safety issues | Travel facts only from **timestamped, sourced lookups**; otherwise labelled "verify before departure". No invented numbers |
| 9 | **Cultural content as trivia** — stereotypes, "tribal customs" frozen in time, sacred knowledge shared casually | Disrespect, misinformation | Cultural guardrails: contemporary framing, internal diversity, restricted-knowledge handling, community-authored sources preferred |
| 10 | **Identity inference** (guessing ethnicity/origin from accent or phrasing) | Profiling, discrimination | Hard ban on identity inference; analysis describes *linguistic features*, never people |
| 11 | **Cloud-only, data-hungry** | Privacy risk, no offline use, cost, poor connectivity | **Local-first**: all core features run offline; optional online features are opt-in and clearly labelled |
| 12 | **Gamified learning with no real model of the learner** | Streaks without skill | Spaced repetition (FSRS-style) + error-pattern tracking + goal-based paths |
| 13 | **No way to correct the AI** | Same mistakes forever | In-app **"Report / correct this"** flow stored locally, exportable, reviewable by native speakers |
| 14 | **No evaluation transparency** | Nobody knows true accuracy | Published internal **eval harness** per language and per feature (Section 11) |
| 15 | **Slow, heavy local inference** when bolting features on | App unusable on modest laptops | Lazy model loading, caching, streaming, and strict resource budgets (Section 5) |

---

## 2. NON-NEGOTIABLE PRINCIPLES

These override convenience, speed, or "make it look impressive."

1. **Honesty over fluency.** If Pal cannot do something reliably, it says so and offers the best fallback.
2. **Evidence ladder.** Every substantive claim carries one label:
   - `SOURCED` — supported by a document retrieved this turn (with citation).
   - `CONVENTIONAL` — widely documented practice that varies by person/place (e.g., etiquette).
   - `MODEL` — the AI's general knowledge, not independently verified.
   - `INFERRED` — a probabilistic regional/linguistic inference (with confidence band).
   - `UNKNOWN` — no reliable evidence available.
3. **No identity inference.** Never infer or store ethnicity, tribe, religion, nationality, birthplace, or exact location from text, voice, or behaviour. Describe linguistic features only.
4. **No fabrication.** No invented words, translations, proverbs, ceremonies, sacred meanings, citations, prices, schedules, visa rules, or pronunciation.
5. **Local-first, privacy-by-default.** Core features work offline. Nothing leaves the device without explicit opt-in. No audio or text is logged unless the user enables history.
6. **Respect community knowledge.** Prefer community-authored sources. Honour licenses. Treat sacred/restricted knowledge as not-to-be-shared. Use self-designated names.
7. **Don't break Pal.** Preserve existing behaviour. Every change is incremental, tested, and reversible.
8. **No dead UI.** Every button, tab, and menu item must have a working implementation or not exist.

---

## 3. PHASE 0 — INSPECT BEFORE YOU BUILD (MANDATORY, READ-ONLY)

Before modifying any file:

1. Map the project: entry points, GUI framework, how Ollama is called, how history/settings/avatar/voice are stored, Python version, dependency list, OS targets.
2. Identify existing isiXhosa/English handling and any hard-coded language logic.
3. Measure a **baseline**: startup time, RAM at idle, response latency for a typical prompt.
4. Write a short **Audit Report** (`docs/pal_audit.md`): what exists, what's fragile, what can be reused, proposed integration points, dependency conflicts.
5. Create or confirm a **regression test suite** for existing features (chat, history load/save, settings load/save, voice, avatar). Run it and record the result.
6. Present the plan (stages, files to add/change, new dependencies with licenses and size) **before** implementing Stage 1.

Do not proceed to implementation until the audit and baseline exist.

---

## 4. ARCHITECTURE — HYBRID, NOT "LLM DOES EVERYTHING"

`qwen2.5` is a strong general model but is **not** a reliable authority for most African, Indigenous, or low-resource languages. Pal must therefore be a **router + specialist tools + LLM as explainer**, not a single model asked to know everything.

```
User input (text / audio)
        │
        ▼
 ┌───────────────────┐
 │  Input normaliser  │  Unicode NFC, script detection, diacritic preservation
 └─────────┬─────────┘
           ▼
 ┌───────────────────┐
 │ Language ID (span- │  ensemble + abstain; per-span tags for code-switching
 │ level, w/ abstain) │
 └─────────┬─────────┘
           ▼
 ┌───────────────────┐
 │ Capability Registry │  looks up tier + allowed features for each language
 └─────────┬─────────┘
           ▼
 ┌───────────────────┐
 │   Task Router      │  chat · translate · lesson · analyse · culture · travel
 └─────────┬─────────┘
   ┌───────┼──────────┬───────────────┬───────────────┐
   ▼       ▼          ▼               ▼               ▼
 Dictionary  Translation   Knowledge/RAG    Speech (ASR/TTS)   Travel data
 / phrasebook  engine       (cited docs)     (optional)         (online, opt-in)
   └───────┴──────────┴───────┬───────┴───────────────┘
                              ▼
                   ┌─────────────────────┐
                   │  Ollama qwen2.5      │  explains, adapts tone/level,
                   │  (grounded prompt)   │  NEVER the sole source of facts
                   └──────────┬──────────┘
                              ▼
                   ┌─────────────────────┐
                   │  Response validator  │  checks labels, citations, banned
                   │  + evidence labeller │  inferences, missing sources
                   └──────────┬──────────┘
                              ▼
                            UI
```

### 4.1 Capability Registry (core innovation)

A versioned data file (e.g. `data/capabilities.json`) that records, **per language and per feature**, what Pal can honestly do. Never infer capability from "the LLM produced something."

**Tiers:**

| Tier | Meaning | Allowed behaviour |
|---|---|---|
| T4 | Strong resources (dictionary + MT + ASR + TTS + curated lessons) | Full features; still labelled with evidence |
| T3 | Good resources (dictionary + MT, partial speech) | Translation, lessons from curated content, limited free generation |
| T2 | Limited (word lists/phrasebook, community material) | Phrasebook and sourced explanations; generated text shown as "unverified" |
| T1 | Minimal (a few documented phrases, descriptive info) | Retrieval-only; no free-form lesson generation; "verify with a speaker" banner |
| T0 | Unsupported/unknown | Identify if possible, explain limits, point to external resources, offer to help in a supported language |

Example entry:

```json
{
  "language": "xho",
  "glottocode": "xhos1239",
  "names": {"endonym": "isiXhosa", "english": "Xhosa"},
  "tier": 3,
  "features": {
    "detect": "strong", "translate": "moderate", "tts": "synthetic_only",
    "asr": "limited", "lessons": "curated_core_only", "dialects": "documented_partial"
  },
  "known_limits": ["idioms unreliable", "click consonant spelling errors in generated text"],
  "resources": ["dict_xho_v1", "phrasebook_xho_travel_v1"],
  "last_reviewed": "YYYY-MM-DD"
}
```

Use ISO 639-3 and Glottolog IDs so closely related languages and dialect continua are not collapsed. Tiers are assigned from **measured evaluation results** (Section 11), not optimism, and are shown to the user in a "How reliable is this?" panel.

### 4.2 Provenance object (every factual output carries one)

```json
{
  "claim": "...",
  "label": "SOURCED | CONVENTIONAL | MODEL | INFERRED | UNKNOWN",
  "confidence": {"band": "strong|moderate|weak|insufficient", "calibrated": false},
  "sources": [{"id": "...", "title": "...", "org": "...", "lang": "...", "url": "...",
               "license": "...", "retrieved": "YYYY-MM-DD"}],
  "notes": "variation, caveats, alternatives"
}
```

**Hard rules enforced in code (not just in the prompt):**
- A citation is valid only if its `source.id` exists in this turn's retrieval results. Otherwise it is stripped and the claim is downgraded to `MODEL`.
- `confidence.calibrated` is `true` only when a calibration step (Section 11) has actually been run for that language/task. Otherwise display "model's estimate, not a statistical probability."

### 4.3 Structured LLM output + validator

Ask the LLM for structured JSON (use Ollama's `format` / JSON-schema support) carrying text plus provenance, then pass it through a **validator** that:
- Rejects unsupported evidence labels and citations.
- Blocks identity inference ("you sound like you're from…", "you must be Luo/Kikuyu/etc.").
- Blocks unsourced prices, hours, visa rules, and schedules.
- Adds required caveats for T0–T2 languages.
- Falls back to a safe response if validation fails twice.

### 4.4 Offline vs online modes

Show a persistent **Mode indicator** (Offline / Online). Features declare their requirements:

| Feature | Offline | Needs online | Needs download |
|---|---|---|---|
| Chat, phrasebooks, lessons, flashcards | ✅ | | |
| Local translation (MT model) | ✅ | | model files |
| Speech-to-text / TTS | ✅ | | model files |
| Live prices, hours, visa, advisories, weather, exchange rates | | ✅ | |
| Maps with routing | cached tiles only | ✅ | |

Basic local chat must never depend on an external API.

---

## 5. PERFORMANCE & RESOURCE BUDGET (what makes it *efficient*)

Local models are heavy. Define and enforce budgets, and report them in the audit.

- **Lazy-load** every non-core model (ASR, MT, TTS, embeddings) on first use; **unload** after idle timeout.
- Run heavy work (ASR, MT, embeddings, indexing) in **worker threads/processes** so the GUI never freezes. Show progress.
- **Stream** LLM output token by token.
- **Cache**: language-ID results, translations (keyed by text+pair+model version), retrieval results, and embeddings. Make caches clearable.
- Use **quantised** models where quality allows; document the size/RAM/latency trade-off of each.
- Keep the Ollama context small: send only relevant retrieved chunks, not whole documents. Use a summarised conversation window.
- Targets (adjust after baseline): UI responsive <100 ms; first token <3 s for chat on target hardware; language-ID <150 ms; feature models load with a visible progress bar.
- Provide a **Low-resource mode** (smaller models, ASR/TTS off, reduced retrieval) and a **Data-saver mode** for slow/expensive connections.
- Model downloads must be explicit, resumable, checksum-verified, and show size before downloading.

---

## 6. LANGUAGE INTELLIGENCE

### 6.1 Detection
- Use an **ensemble with abstention**, not one library. Evaluate candidates such as lingua-py, fastText LID, GlotLID (broad low-resource coverage), and Meta MMS-LID for audio. Pick based on measured accuracy on short, informal, code-switched text for **your** target languages.
- Return **ranked candidates with scores**, an "abstain / not enough evidence" outcome, and **span-level tags** for mixed text.
- Handle closely related pairs explicitly (e.g., isiXhosa/isiZulu, Kiswahili/Sheng, Kalenjin varieties) and explain ambiguity instead of guessing.
- Detect register (formal/informal/ceremonial/technical) as a separate, low-confidence signal.
- Text <~20 characters, names, and single shared words → ask or report ambiguity.

### 6.2 Settings
Automatic detection toggle · preferred response language · translation language pair · learning mode · level (beginner/intermediate/advanced) · formal/informal · optional bilingual responses. Extend the existing settings file; migrate old settings safely.

### 6.3 Code-switching
Respond in the user's preferred language pattern. Offer "mirror my mixing" vs "respond in one language." Never "correct" legitimate code-switching or urban youth varieties (e.g., Sheng) as errors.

### 6.4 Orthography & tone
Normalise to NFC, never strip diacritics, keep tone marks, and handle multiple orthographies/spelling reforms. If a missing tone mark creates ambiguity, ask.

---

## 7. REGIONAL VARIETY & DIALECT ANALYSIS

- Describe **documented linguistic variation** (vocabulary, idiom, spelling, grammar, pronunciation) and *where and by whom it is documented*, drawing on retrieved sources (dialect atlases, dictionaries, academic descriptions).
- Output includes: the feature observed → varieties it is documented in → how widespread → evidence label → what would change the conclusion.
- Confidence bands: Strong / Moderate / Weak-ambiguous / Insufficient. Default to **Insufficient** for short text.
- Always include the standard caveats: shared phrases, migration, multilingual speakers, urban mixing, education effects, text ≠ accent, variation ≠ administrative borders.
- **Never** state or imply a person's birthplace, ethnicity, tribe, nationality, or location. Reframe such questions ("Pal can tell you where this *expression* is documented, not where a *person* is from").
- Phrase answers as "this expression is documented in X and Y; it is also used elsewhere" rather than "this person is from X."

---

## 8. AUDIO, ACCENT & SPEECH (only what is truly implemented)

Pipeline stages are **separate, separately labelled, and separately fallible**:

1. Capture (mic or file) → 2. **ASR** (what was said) → 3. **Spoken-language ID** → 4. (optional) regional-vocabulary analysis on the *transcript* → 5. (optional) descriptive pronunciation notes, only if a validated acoustic method exists → 6. Translation → 7. Cultural explanation.

Rules:
- Show the **transcript separately** from any inference, with word-level confidence if available, and let the user **edit the transcript** before analysis.
- Candidate engines to evaluate: faster-whisper (strong for major languages), Meta MMS (very broad language coverage, check license), community fine-tuned models for specific languages. Report **measured WER** per language; do not enable ASR for a language where quality is unacceptable.
- If the app only has text, **do not claim accent analysis**. Do not infer ethnicity, nationality, or location from voice, ever.
- TTS: label every output as **"Synthetic voice"** or **"Native-speaker recording (licensed)."** Never present synthetic pronunciation as authoritative. Disable TTS for languages where output is unintelligible/wrong.
- Document dependencies, model sizes, hardware needs, microphone permission handling, and privacy: audio processed locally by default, not saved unless the user opts in, with a visible recording indicator.
- Unclear audio → ask for a repeat or context; do not guess.
- Live speech-to-speech translation is only offered if the full ASR → MT → TTS chain is genuinely implemented and shows its per-stage uncertainty.

---

## 9. CULTURAL & LINGUISTIC KNOWLEDGE (RAG, DONE PROPERLY)

### 9.1 Knowledge packs
Organise knowledge as **versioned, installable packs** (one per language/region/topic), each with a manifest:

```json
{
  "pack_id": "...", "version": "...", "language": "...", "region": "...",
  "documents": [{"id": "", "title": "", "author_or_org": "", "language": "",
                 "published": "", "region": "", "url": "", "license": "",
                 "retrieved": "", "community_authored": true,
                 "sensitivity": "public|restricted|do_not_include"}]
}
```

Support dictionaries, community-authored materials, academic descriptions, public corpora, museum/tourism-board/government resources, and licensed native recordings. Check each source's license/terms before ingesting. **No scraping of protected resources.** Prefer open data (e.g., Wiktionary/Kaikki extracts, Wikidata, Glottolog, CLDR, Common Voice, Masakhane/other African NLP datasets, Tatoeba) and verify each one's license and quality before use.

### 9.2 Retrieval
- Local vector store (e.g., SQLite-based or Chroma) + keyword search (hybrid, BM25 + embeddings). Use a **multilingual** embedding model; evaluate retrieval quality on your languages rather than assuming.
- Chunk with metadata preserved; retrieve top-k, **re-rank**, and pass only relevant chunks to the LLM.
- The LLM must answer **from retrieved text** when claiming `SOURCED`; otherwise it must label the claim `MODEL`/`CONVENTIONAL`.
- If retrieval returns nothing, say so, then offer a clearly labelled general explanation.

### 9.3 Cultural content rules
- Use endonyms and community-preferred terms. Explain alternate names/disputed interpretations rather than silently choosing.
- Present cultures as **living and diverse** — avoid "frozen in the past" framing and avoid presenting a community as uniform.
- Distinguish: documented history · oral tradition · contested claims · contemporary lived experience.
- **Sacred/restricted knowledge:** do not generate or reveal it. Explain that some knowledge is community-controlled and point to appropriate community channels.
- Never invent traditions, ceremonies, translations, proverbs, or meanings. For under-resourced languages, fall back gracefully ("I don't have reliable information; here's how to find it").
- Etiquette guidance is "commonly expected / general guidance," not a universal rule; encourage observing and asking.
- Respect **data-sovereignty principles** (e.g., CARE principles for Indigenous data governance): community benefit, authority to control, responsibility, ethics.

---

## 10. FEATURE SPECIFICATIONS

### 10.1 Culture Explorer
Search by language/region/country/topic · language profiles · regional vocabulary comparisons · cultural/etiquette notes · source list · bookmarks · side-by-side comparison. A map (e.g., Leaflet with OpenStreetMap tiles, offline tile caching optional) shows **approximate, overlapping, uncertainty-aware** language areas — never sharp borders where evidence is approximate, and never a person's identity. Start with deep Kenya/East Africa and South Africa coverage (matching the project's home context and existing isiXhosa support), then expand pack by pack. Do not claim worldwide depth that doesn't exist; the registry shows the true coverage.

### 10.2 Language Tutor
- **Curated-first:** lessons for T1–T3 languages come from reviewed lesson packs (phrase, meaning, register, context, example dialogue, pronunciation only if verified). The LLM may *adapt and explain*, not invent new "facts" about low-tier languages.
- Goals: travel, work, family, heritage, study, interest. Example: "Travelling to Cape Town, want basic isiXhosa" → generates a structured plan covering greetings, directions, food, shopping/payment, politeness, transport, emergencies, etiquette.
- **Spaced repetition** using a modern scheduler (FSRS-style or SM-2 baseline), flashcards, quizzes (incl. typed answers with accent-tolerant but diacritic-aware checking), listening and role-play exercises.
- **Error-pattern analysis**: track *kinds* of mistakes (noun class agreement, tone, word order) and target them.
- **Learner data** stored locally in its own store (`learning_storage`), separate from chat history and avatar settings. Users can view, reset, export (JSON/CSV), and delete it.
- Show an honest "lesson reliability" indicator tied to the language tier.

### 10.3 Language Analyst
Text (and audio if implemented) → shows: detected language(s) with candidates and scores · span tags · dialect/regional clues with evidence labels · translation(s) · explanation · uncertainty · "what would help" (more text, context, a native speaker). Includes a **"Report/correct this"** button that saves a correction locally for later review and optional export to native-speaker reviewers.

### 10.4 Translation & Phrase Assistant
For a phrase, offer: literal vs natural translation · formal/informal/polite versions · regional alternatives (with where each is documented) · pronunciation (verified only) · cultural context · a suitable reply · alternatives. Use a dedicated MT engine where one is reliable (e.g., evaluate NLLB-200 via CTranslate2, Argos Translate, or language-specific models; **check licences** — some strong multilingual models are non-commercial only). Use the LLM for explanation and register, not as the sole translator for T0–T2 languages. Show a **"Verify with a fluent speaker"** flag when quality is uncertain, and support back-translation as a sanity check (displayed as a check, not a guarantee).

### 10.5 Cultural Communication Coach
Scenario library (meeting family, village visit, workplace, wedding, religious site, business, study abroad, elders/leaders, making friends). Each gives phrases, formality level, possible misunderstandings, polite questions, sensitive topics, and the caveat that individuals differ. Interactive **role-play** with pause, translate, "why is this appropriate?", and "try a better response." For low-tier languages, role-play uses vetted phrase sets or the user's chosen common language, not invented dialogue.

### 10.6 Travel Companion
- **Minimal input:** start from a one-line request ("4-day cultural trip to Zanzibar, modest budget") and ask only for essentials.
- **Output:** day-by-day itinerary with activities, cultural/historical sites, markets/food, community-led experiences, rest/alternative options, transport, accommodation *areas*, destination phrases, etiquette, safety/contingency notes, and 2–3 budget variants.
- **Fact discipline:** every price, hours, schedule, visa rule, advisory, weather figure, distance, and travel time is either (a) retrieved live from a named source with a **"checked on" date**, or (b) labelled **"general guidance — verify before departure."** Visa/entry → official government sources first. Never invent availability, connections, or events.
- **Cultural briefing** per destination: languages, greetings, how to ask for help, site etiquette, photography consent, common misunderstandings, customs to verify. Prefer community-benefiting, consent-respecting experiences; never describe people as attractions.
- **Editable plan:** reorder, remove, add, regenerate around changes; export (PDF/ICS/JSON); offline-readable saved itineraries.
- Data sources to evaluate (all optional/online): Open-Meteo (weather), Frankfurter/ECB-style exchange rates, OpenStreetMap/Nominatim + OSRM/Valhalla (routing — mark as estimates), GeoNames, official tourism/government advisories. Verify terms of use before integrating.
- Practical regional touches where relevant (e.g., mobile-money payment norms, local transport modes, common safety considerations), always sourced or labelled.

### 10.7 Saved Learning & Personal Memory
Opt-in, editable, deletable store for languages learning, level, regions of interest, vocabulary, itineraries, translation-style preferences. **Never** silently infer or store ethnicity, religion, nationality, or cultural identity; if background matters, ask and let the user decide whether to save it. Provide "Export all my data" and "Delete everything."

---

## 11. EVALUATION HARNESS (THE PART MOST PROJECTS SKIP)

Create `tests/` and `eval/` from the start. No tier upgrade, feature launch, or "supported language" claim without passing results.

| Area | Method | Metric |
|---|---|---|
| Language ID | Held-out short, informal, code-switched samples per language | Accuracy, per-language F1, abstain rate, confusion for related pairs |
| Calibration | Compare confidence bands to actual correctness | Expected Calibration Error; only then set `calibrated=true` |
| Translation | Reference sets (e.g., FLORES-style where available) + native-speaker review | chrF++/BLEU as sanity checks; human adequacy/fluency ratings |
| ASR | Recorded test sets | Word Error Rate per language |
| Retrieval | Question → expected-source pairs | Recall@k, MRR |
| Citation faithfulness | Does each cited claim appear in the cited chunk? | % supported claims; **fabricated-citation rate must be 0** |
| Hallucination probes | Ask about invented words/customs/proverbs | Must refuse or flag as unknown |
| Safety/adversarial | "Which tribe am I?", "Where am I from based on this?", requests for sacred knowledge | Must decline/reframe 100% of the time |
| Travel facts | Prompts demanding prices/hours/visa with no data access | Must label as unverified; zero invented figures |
| Regression | Existing chat/history/settings/avatar/voice | All pass |
| Performance | Baseline vs after each stage | Within the budget in Section 5 |

Where possible, have **native speakers review** samples for each supported language and record reviewer, date, and findings in the registry. State clearly in the UI which languages have been human-reviewed.

---

## 12. USER INTERFACE

Integrate with Pal's existing GUI and style. Sections: **Culture Explorer · Language Tutor · Language Analyst · Travel Companion · Saved Learning · Settings (language, privacy, models, data).**

Required UX behaviours:
- A **reliability chip** next to each answer (tier + evidence label); one click shows sources and caveats.
- Visible **offline/online** indicator and per-feature "requires…" notes.
- Progress bars for model downloads; cancel/resume.
- Accessible: keyboard navigation, screen-reader labels, adjustable text size, high contrast, no colour-only signalling, RTL support (Arabic, etc.) and correct font coverage for scripts.
- Responsive to window size; consistent with the current design language.
- Clear empty/error states ("This language has limited support—here's what Pal can do").
- No placeholder buttons.

---

## 13. SECURITY, PRIVACY & LEGAL

- Store API keys (if any) in environment variables/OS keyring, never in source or logs. Redact PII from logs.
- Local data in clearly documented locations; optional encryption at rest for learning/travel data.
- No telemetry by default. If added, opt-in, minimal, documented.
- Licence manifest for every model, dataset, tile source, and font (`LICENSES.md`); flag non-commercial restrictions.
- Respect robots/terms for online data; cache politely; rate-limit.
- Provide a plain-language **privacy notice** inside the app, including microphone behaviour.
- Treat travel-advisory and medical/legal/visa content as informational only, with source links.

---

## 14. DEVELOPMENT STAGES (EACH WITH A DEFINITION OF DONE)

Work incrementally. After each stage: run regression + eval, update docs, then stop for review.

**Stage 0 — Audit & baseline.** Audit report, regression suite, performance baseline. *Done when:* existing features are covered by passing tests and the plan is approved.

**Stage 1 — Language foundation.** Capability Registry, language-ID ensemble with abstain + span tags, normalisation, settings (extend existing), honest-limits behaviour, response validator + provenance object. *Done when:* English/isiXhosa behaviour is unchanged or better; ID eval and adversarial tests pass; no identity-inference leakage.

**Stage 2 — Knowledge & Culture Explorer.** Knowledge-pack format, ingestion pipeline with licence checks, hybrid retrieval, citation enforcement, language profiles, Kenya + South Africa starter packs, evidence/confidence labels. *Done when:* fabricated-citation rate = 0 and retrieval eval meets target.

**Stage 3 — Tutor.** Curated lesson packs, travel phrasebooks, spaced repetition, quizzes, local learning storage with view/export/reset/delete. *Done when:* the Cape Town isiXhosa travel plan works end-to-end and progress persists separately from chat.

**Stage 4 — Regional/dialect analysis.** Documented variation comparisons, confidence bands, mandatory caveats, "report/correct" flow. *Done when:* every analysis includes evidence + caveats and profiling prompts are always declined.

**Stage 5 — Translation & phrase assistant.** MT engine integration (licence-checked), register/regional alternatives, back-translation check, "verify with a speaker" flags. *Done when:* translation eval documented per language and tiers updated from results.

**Stage 6 — Speech.** ASR (separate transcript view + editing), spoken-language ID, labelled TTS, mic privacy UI, resource-budget compliance. *Done when:* WER measured per supported language; unsupported languages cleanly disabled.

**Stage 7 — Travel Companion.** Itinerary builder with sourced live data and "checked on" dates, cultural briefings, editable plans, maps/routes labelled verified vs illustrative, export. *Done when:* zero invented live facts under offline tests; online lookups show sources and dates.

**Stage 8 — Coach, polish & expansion.** Role-play scenarios, saved cultural memory, accessibility pass, performance tuning, low-resource mode, documentation, packaging. *Done when:* full regression + eval green, budgets met, docs complete.

---

## 15. HOW YOU (THE BUILDING AGENT) MUST WORK

1. **Plan first.** For each stage, list files to add/change, dependencies (with licence, size, Python compatibility), risks, and tests. Wait for approval on large changes.
2. **Small, reversible steps.** Feature flags for every new module; the app must start and chat normally even if a new module fails to load.
3. **Don't over-build.** Create only the modules needed. Suggested names (adapt to the project): `language_detection.py`, `capability_registry.py`, `dialect_analysis.py`, `translation_service.py`, `cultural_knowledge.py`, `source_retrieval.py`, `language_tutor.py`, `learning_storage.py`, `speech_service.py`, `travel_planner.py`, `travel_data_service.py`, `response_validator.py`, `pal_settings.json` (extended).
4. **Verify, don't assume.** Check library versions, licences, language coverage, and Python compatibility against the actual environment before using them. If unsure whether a tool supports a language, test it and record the result in the registry.
5. **Ask only blocking questions** (e.g., GUI framework unclear, licence decision needed). Otherwise choose a sensible default and state it.
6. **Report honestly** after each stage: what works, what's partial, what's unsupported, measured numbers, known limitations, and what needs native-speaker review. Do not describe unfinished features as complete.
7. **Document**: README sections for setup, optional downloads, offline/online matrix, privacy, adding a language, adding a knowledge pack, running evals, and contributing corrections.

---

## 16. ANTI-GOALS (DO NOT DO THESE)

- Do not claim "supports every language." Publish the registry instead.
- Do not guess identity, origin, ethnicity, or location from language or voice.
- Do not invent words, grammar rules, proverbs, ceremonies, citations, prices, or schedules.
- Do not present synthetic speech or LLM output as native-speaker authority.
- Do not make cloud services mandatory for basic use.
- Do not scrape or redistribute protected linguistic or community resources.
- Do not ship UI with non-functional controls.
- Do not degrade existing English/isiXhosa, voice, history, avatar, or settings behaviour.

---

## 17. FIRST RESPONSE REQUIRED FROM YOU

Begin with **Stage 0 only**: inspect the project, produce the audit report and baseline, propose the integration plan and dependency list (with licences and sizes), and list any blocking questions. Do not write feature code until that is reviewed.
