# Design decisions (ADR log)

Each entry: context → decision → consequences. Newest last.

## ADR-001 Recommended stack adopted as specified
React + TS + Vite 8 + Tailwind 4 + TanStack Query + vite-plugin-pwa / FastAPI + Pydantic 2 +
SQLAlchemy 2 + Alembic / SQLite / Pytest + Vitest + Playwright. Everything was available in the
environment; no substitutions were needed. TypeScript is pinned to 5.9 (not 7.x) for tooling
stability. Playwright is pinned to 1.63 to match the pre-installed Chromium build.

## ADR-002 Mock-first AI with honest labelling
No API key is available during development. Mock providers implement the same interfaces but:
translations are visibly prefixed (`〔MOCK JA〕 …`), analysis only reports what local tools know
(MeCab, built-in mini dictionary, heuristic lemmatiser), and every response carries `is_mock`.
The UI shows a "モック" badge in the header, on translations and in the word panel.

## ADR-003 Anthropic SDK with structured outputs; OpenAI-compatible endpoint for local LLMs
Claude is called through the official `anthropic` SDK using `messages.parse(output_format=Model)` so
responses are schema-validated. Default model `claude-opus-5-5`, effort `low` (fast, cheap for short
word lookups; configurable). The server-side refusal fallback (`fallbacks: "default"`) is enabled by
default and can be disabled with `MLP_ANTHROPIC_FALLBACKS=`. Local LLMs (Ollama, LM Studio, vLLM)
are supported through a separate provider that speaks the OpenAI-compatible chat API via `httpx`
and validates JSON with the same Pydantic models.

## ADR-004 Absolute character offsets everywhere
Tokens, sentences, occurrences and alignments store offsets into `documents.raw_text`.
This makes selection/highlighting trivial, survives re-rendering, and is the hook for PDF ingestion
(`segments.page`, `segments.bbox`).

## ADR-005 Local NLP: MeCab for Japanese, heuristics for en/de/it
Japanese requires real morphological analysis (no spaces), so `fugashi` + `unidic-lite` (pip-installable,
no system dependency) is used. For en/de/it a regex tokenizer + irregular-form table + suffix rules
is used and **marked as heuristic**. spaCy/Stanza were not added initially: large model downloads per
language, and the LLM provider supplies lemma/POS/grammar when configured. They can be added behind
`nlp/tokenizer.py` later.

## ADR-006 Technical terms as concept units
Multi-word terms are found by (a) a curated glossary and (b) acronym definitions
("Direct Simulation Monte Carlo (DSMC)"). Tapping any word of a term selects the whole term;
tapping again narrows to the single word. Formulae, units, citations, DOIs/URLs and acronyms are
emitted as single `protected` tokens and are never translated.

## ADR-007 espeak-ng as the default file-producing TTS
Free, offline, cross-platform, supports all 4 languages and also produces IPA. Quality is robotic, so the
TTS layer is a provider interface; neural engines (Piper, cloud TTS) can be added without touching
callers. espeak-ng cannot read kanji, so Japanese is converted to its katakana pronunciation with
MeCab first. Sentences and paragraphs are synthesized as single utterances (never concatenated
word clips). Browser speech synthesis is offered separately and labelled "playback only".

## ADR-008 SM-2 for spaced repetition
Simple, well-known, pure function (`services/srs.py`); `review_events` keeps full history so FSRS or
other schedulers can be introduced and back-filled later.

## ADR-009 Portable schema for PostgreSQL
Only portable column types (JSON, String, Integer, Float, DateTime). A `UTCDateTime` type stores naive
UTC and returns aware UTC so SQLite and PostgreSQL behave identically. Migrations are generated with
`render_as_batch=True` (SQLite-safe ALTERs).

## ADR-010 Per-device preferences in localStorage, secrets only on the server
Theme, playback engine, voices, speed and font size are per device. API keys live only in the backend
environment and are never sent to the browser.

## ADR-011 Translation on demand
Switching the viewer to a language that has no translation yet triggers translation of that document
for that language only (one batched request per 40 sentences), then stores it. This avoids paying for
languages the learner never looks at.

## ADR-012 CI is manual-only
`.github/workflows/ci.yml` runs on `workflow_dispatch` only, so no GitHub Actions minutes are used
without the owner's decision.

## ADR-013 Natural local TTS: Piper + macOS voices, routed per language
espeak-ng (ADR-007) sounds robotic. We add two free, local engines and pick, per language, the first
installed one in `MLP_TTS_ENGINES` (default `piper,say,espeak`):
* **Piper** (neural VITS on ONNX Runtime; `piper-tts` is a regular dependency, voices are downloaded
  by `scripts/setup_piper.sh`) for English, German and Italian. Note: `piper-tts` is GPL-3.0; fine for
  this personal tool, revisit before distributing the app.
* **macOS `say`** for Japanese (Kyoko/Otoya, and the free Enhanced/Premium voices) and as a second
  choice for the others. No official Japanese Piper voice was confirmed.
* espeak-ng stays as fallback and remains the IPA source.
Voice ids are namespaced `<engine>:<voice>`; the cache key and `AudioAsset.provider` use the engine
that actually rendered the clip. All engines produce WAV, which is header-normalized before saving
(fixes the ~48,696 s duration from espeak-ng's piped WAV) and converted to MP3 by FFmpeg.
