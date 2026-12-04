# Architecture

```
┌──────────────── Browser / PWA (iPhone, iPad, macOS, Windows, Linux) ────────────────┐
│ React + TS + Vite + Tailwind + TanStack Query                                         │
│  pages/ (Home, Documents, NewDocument, Viewer, Vocab, Review, Audio, Settings)        │
│  lib/selection.ts  token → word/term/phrase selection (pure, unit-tested)             │
│  lib/speech.ts     "server" (file TTS) vs "browser" (Web Speech, playback only)       │
└───────────────┬──────────────────────────────────────────────────────────────────────┘
                │  /api (JSON)   — Vite proxy in dev, same origin in `make serve`
┌───────────────▼──────────────── FastAPI (backend/app) ───────────────────────────────┐
│ api/        documents · analysis · audio · vocab · system                             │
│ services/   documents (ingest/translate) · analysis (+cache, IPA) · audio (ffmpeg,   │
│             zip, cache) · vocab (+SM-2) · cache                                       │
│ nlp/        langdetect · segmenter · tokenizer (MeCab for ja) · terms · lexicon       │
│ providers/  base (interfaces + Pydantic output models) · mock · llm (Anthropic,       │
│             OpenAI-compatible) · registry                                             │
│ tts/        base · espeak · registry                                                  │
│ models.py   SQLAlchemy ORM  ── Alembic migrations ── SQLite (→ PostgreSQL)            │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## Processing pipeline (separated steps)

| # | Step | Module | Swappable? |
|---|---|---|---|
| 1 | Language detection | `nlp/langdetect.py` | yes (pure function) |
| 2 | Paragraph / sentence segmentation | `nlp/segmenter.py` | yes |
| 3 | Translation | `providers/*` `TranslationProvider` | yes (registry) |
| 4 | Morphological analysis | `nlp/tokenizer.py` (MeCab for ja, heuristic en/de/it) | yes |
| 5 | Context-dependent word sense | `providers/*` `WordAnalysisProvider` | yes |
| 6 | Technical-term extraction | `nlp/terms.py` (+ glossary in `nlp/lexicon.py`) | yes |
| 7 | Cross-language alignment | `WordAnalysis.equivalents` → `alignments` table | yes |

Every AI output is parsed into Pydantic models (`providers/base.py`: `TranslationBatch`,
`WordAnalysis`). The Anthropic provider uses structured outputs (`messages.parse(output_format=…)`);
the OpenAI-compatible provider validates the returned JSON with `model_validate_json`.
Invalid output raises `ProviderError` → HTTP 502 with a readable message.

Results are cached in `analysis_cache` keyed by `sha256(kind, provider, params)` (word analysis) and
persisted per sentence in `translations` (translation), so the same request never calls the API twice.

## Data model

All offsets are **absolute character offsets into `documents.raw_text`**, so tokens, sentences,
occurrences and alignments all point at the original source. `segments.page` / `segments.bbox`
reserve room for PDF layout positions.

| Table | Purpose |
|---|---|
| documents | source text, title, 出典, type, language (+confidence, manual flag) |
| segments | paragraphs and sentences (`kind`, `parent_id`, offsets, page/bbox) |
| translations | one row per (sentence, target language), provider + `is_mock` |
| tokens | surface, offsets, lemma, POS, kind (`word/number/punct/symbol/protected`), features JSON |
| lexemes | shared vocabulary item: (lang, lemma, POS) unique |
| senses | context meanings / glosses for a lexeme, provider + `is_mock` |
| occurrences | each place a lexeme was saved from: sentence snapshot, 出典 snapshot, offsets |
| alignments | source span ↔ target-language expression |
| audio_assets | generated audio files with cache key, voice, speed, format |
| learning_records | SRS state per lexeme (reps, ease, interval, proficiency, next review) |
| review_events | review history (grade, intervals) |
| processing_jobs | ingest/translate job log (status, error) — ready for async workers |
| analysis_cache | provider response cache |

## API (summary)

| Method | Path | |
|---|---|---|
| GET | `/api/health`, `/api/system/status` | health / active providers, mock flag, TTS formats |
| POST | `/api/detect-language` | |
| GET/POST | `/api/documents` | list / create (detect → segment → tokenize) |
| GET/PATCH/DELETE | `/api/documents/{id}` | detail with paragraphs→sentences→tokens+terms+translations / edit (language override re-segments) / delete |
| POST | `/api/documents/{id}/translate` | `{target_lang, force}` |
| POST | `/api/analyze` | `{segment_id,start,end}` (absolute) or `{context,lang,start,end}` |
| GET | `/api/tts/voices` | |
| POST | `/api/tts` | `{text,lang,voice,speed,format,scope}` → cached asset |
| GET/DELETE | `/api/audio`, `/api/audio/{id}`, `/api/audio/{id}/file?download=true` | |
| POST | `/api/audio/zip` | `{ids}` → zip with manifest.json |
| GET/POST/DELETE | `/api/vocab`, `/api/vocab/{id}` | |
| GET | `/api/review/due`, `/api/review/stats` | |
| POST | `/api/review/{record_id}` | `{grade: 0..5}` (SM-2) |

Interactive docs: http://127.0.0.1:8000/docs

## Adding a provider

* **LLM**: subclass `TranslationProvider` / `WordAnalysisProvider` (or `_LLMBase` in `providers/llm.py`
  and implement `_call(prompt, schema)`), then register it in `providers/registry.py`.
* **TTS**: subclass `TTSProvider` (`synthesize_wav`, `voices`, optional `ipa`) and register it in
  `tts/registry.py`. MP3 conversion, caching and ZIP export are provider-independent.
