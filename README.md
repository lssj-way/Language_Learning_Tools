# Multilingual Learning Platform（仮）

英語・ドイツ語・イタリア語・日本語の4言語を、研究論文・ニュース・書籍・AIとの会話・オペラの歌詞など
**実際の文章**を教材にして学ぶ AI 語学学習 Web アプリです。

- 文章を貼り付けて保存 → 言語自動判定（手動修正可）→ 段落・文に分割
- 表示言語を **原文 / English / Deutsch / Italiano / 日本語** で切り替え、原文と訳文の並列表示
- 単語・フレーズ・専門用語（例: *Knudsen number*, *Direct Simulation Monte Carlo*）をタップして文脈上の意味を4言語で表示
- 単語・文・段落の読み上げ、MP3 / WAV 保存、複数音声の ZIP 出力、生成音声のキャッシュ
- 単語帳（同じ語の複数教材での出現文脈を個別に保存）と間隔反復（SM-2）による復習
- PC ではサイドパネル、スマートフォンでは下部パネル。ダークモード、PWA 対応

> **AI未接続時はモック動作です。** APIキーがない場合、翻訳・文脈解析はモックで動作し、
> 画面上に「モック」バッジを表示します。実際の AI 解析のように見せることはしません。
> 詳しくは [docs/STATUS.md](docs/STATUS.md) を参照してください。

## クイックスタート

必要なもの: Python 3.11+ と [uv](https://docs.astral.sh/uv/)、Node.js 22+、（任意）`ffmpeg` と `espeak-ng`

```bash
# 1. 依存関係
make setup                     # = (cd backend && uv sync) && (cd frontend && npm install)

# 2. 自然な読み上げ音声（任意・無料・ローカル）
make voices                    # Piper のニューラル音声（英・独・伊）をダウンロード
#    日本語は Mac の「Kyoko」「Otoya」を自動で使用（下の「読み上げエンジン」参照）
#    MP3 保存と予備エンジン:
#    macOS:  brew install ffmpeg espeak-ng
#    Ubuntu: sudo apt-get install espeak-ng ffmpeg
#    Windows: winget install eSpeak-NG.eSpeak-NG Gyan.FFmpeg

# 3. 起動（バックエンド :8000 とフロントエンド :5173）
make dev                       # または ./scripts/dev.sh
```

ブラウザで **http://localhost:5173** を開きます。同じ Wi‑Fi の iPhone / iPad からは
`http://<PCのIPアドレス>:5173` でアクセスできます（Vite は `--host` で起動します）。

個別に起動する場合:

```bash
cd backend  && uv run uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev
```

本番ビルドを 1 ポートで配信する場合（FastAPI がビルド済みフロントエンドも配信）:

```bash
make serve                     # http://127.0.0.1:8000
```

## AI と TTS の設定（環境変数）

`.env.example` を `backend/.env` にコピーして編集します。**APIキーはソースコードやブラウザに保存しません。**

| 変数 | 説明 | 既定値 |
|---|---|---|
| `MLP_LLM_PROVIDER` | `auto` / `mock` / `anthropic` / `openai_compatible` | `auto` |
| `ANTHROPIC_API_KEY` | Claude API キー。設定すると `auto` で Claude を使用 | なし |
| `MLP_ANTHROPIC_MODEL` | 使用モデル | `claude-opus-5-5` |
| `MLP_ANTHROPIC_EFFORT` | 推論の深さ (`low`〜`max`) | `low` |
| `MLP_OPENAI_COMPAT_BASE_URL` | Ollama / LM Studio などローカル LLM の URL（例 `http://localhost:11434/v1`） | なし |
| `MLP_OPENAI_COMPAT_MODEL` | ローカル LLM のモデル名 | `llama3.1` |
| `MLP_TTS_PROVIDER` | `auto`（言語ごとに下の優先順で選択）/ `piper` / `say` / `espeak` / `none` | `auto` |
| `MLP_TTS_ENGINES` | `auto` の優先順 | `piper,say,espeak` |
| `MLP_PIPER_VOICES_DIR` | Piper 音声モデル（`*.onnx` + `*.onnx.json`）の置き場所 | `backend/data/piper-voices` |
| `MLP_DATA_DIR` | SQLite と音声ファイルの保存先 | `backend/data` |
| `MLP_DATABASE_URL` | 別の DB を使う場合（将来 PostgreSQL） | SQLite |

### 読み上げエンジン（すべて無料・ローカル）

| エンジン | 対応 | 音質 | 準備 |
|---|---|---|---|
| **Piper**（ニューラル） | 英・独・伊 | なめらかで自然 | `make voices`（約60MB/音声）。バックエンドを再起動 |
| **macOS の音声**（`say`） | 英・独・伊・日 | 自然。「拡張」「プレミアム」音声はさらに高品質 | Mac なら設定不要。高品質音声は「システム設定 › アクセシビリティ › 読み上げコンテンツ › システムの声 › 声を管理」から無料で追加 |
| eSpeak NG | 英・独・伊・日 | 機械的（予備） | `brew install espeak-ng`。IPA 表示にも使用 |

言語ごとに、インストールされている中で最も自然なエンジンが自動で選ばれます（例: 英独伊=Piper、日本語=macOS の Kyoko）。
設定画面の「サーバー話者」で、言語ごとに別のエンジン・声を選ぶこともできます。どのエンジンでも MP3 / WAV 保存・キャッシュ・ZIP 出力が使えます。

`auto` の場合の優先順: `ANTHROPIC_API_KEY` → `MLP_OPENAI_COMPAT_BASE_URL` → モック。
現在の状態は画面の「設定」または `GET /api/system/status` で確認できます。

## テスト

```bash
make test        # = ./scripts/test.sh（ruff + pytest + tsc + vitest + playwright）
```

| 種類 | コマンド | 内容 |
|---|---|---|
| Backend | `cd backend && uv run pytest` | NLP、API、キャッシュ、TTS/MP3/ZIP、単語帳、SM-2、LLM 出力検証 |
| Frontend unit | `cd frontend && npm test` | 選択ロジック、単語パネル |
| E2E | `cd frontend && npm run e2e` | 完了条件（入力・保存・4言語切替・単語詳細・音声・単語帳・復習・レスポンシブ）を PC と iPhone サイズで検証 |

## ドキュメント

- [docs/STATUS.md](docs/STATUS.md) — 実装済み / モック / 未実装の一覧
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — 構成、データモデル、Provider 設計、API
- [docs/DECISIONS.md](docs/DECISIONS.md) — 設計判断の記録（ADR）
- [docs/PLAN.md](docs/PLAN.md) — 実装計画とタスク一覧、次の作業
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — 開発中に遭遇した問題と対処
- [AGENTS.md](AGENTS.md) — Claude Code / Codex などのエージェント向け開発ガイド

## ディレクトリ構成

```
backend/    FastAPI + SQLAlchemy + Alembic（Python）
  app/nlp/        言語判定・文分割・形態素解析・専門用語抽出・内蔵辞書
  app/providers/  翻訳/単語解析 Provider（mock / Anthropic / OpenAI互換ローカルLLM）
  app/tts/        TTS Provider（Piper / macOS say / espeak-ng と言語別の振り分け）
  app/services/   文書取り込み、解析キャッシュ、音声生成、単語帳、SM-2
frontend/   React + TypeScript + Vite + Tailwind CSS + TanStack Query + PWA
  src/pages/      ホーム、教材一覧、新規教材、文章ビュワー、単語帳、復習、音声管理、設定
  e2e/            Playwright テスト
docs/       設計ドキュメント
```
