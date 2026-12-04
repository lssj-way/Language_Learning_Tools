# 実装計画とタスク一覧

## 方針
依存の少ないものから順に実装し、各段階でテストを追加した（ADR は [DECISIONS.md](DECISIONS.md)）。

## Phase 1: 基本アプリ ✅
- [x] プロジェクト構成（backend/ frontend/ docs/ scripts/）
- [x] FastAPI + React 起動、Vite proxy、単一ポート配信（`make serve`）
- [x] 文章入力・保存、言語自動判定・手動修正、段落/文分割
- [x] 4言語ビュワー（表示言語切替、並列表示）
- [x] 単語選択 UI（単語・専門用語・フレーズ、キーボード操作）
- [x] レスポンシブ（サイドパネル / ボトムシート、モバイル下部ナビ）

## Phase 2: 言語解析 ✅（AI 接続部はキーがあれば有効）
- [x] Provider 抽象化（翻訳・単語解析）
- [x] Mock / Anthropic / OpenAI 互換（ローカル LLM）Provider
- [x] Pydantic による AI 出力検証
- [x] 文脈解析リクエスト（文全体＋選択範囲＋ローカル解析ヒント）
- [x] キャッシュ（analysis_cache、translations）
- [x] 専門用語抽出、保護トークン

## Phase 3: 音声 ✅
- [x] TTS Provider 抽象化、espeak-ng 実装（日本語は読み変換）
- [x] 単語・文・段落の再生、話者・速度設定
- [x] MP3 / WAV 出力、ZIP 出力、キャッシュ
- [x] 音声管理画面

## Phase 4: 学習機能 ✅
- [x] 単語帳（語彙項目共有＋出現文脈を個別保存）
- [x] 学習履歴（review_events）
- [x] SM-2 復習画面

## Phase 5: 品質改善 ✅
- [x] Pytest / Vitest / Playwright（PC・iPhone サイズ）
- [x] エラーハンドリング（API エラーを日本語で表示、Provider 失敗は 502）
- [x] PWA（manifest、SW、アイコン）
- [x] ダークモード、文字サイズ
- [x] ドキュメント

## 次に実装すべき機能（優先順）
1. **実 AI 接続の検証**: `ANTHROPIC_API_KEY` を設定して翻訳・文脈解析の品質とコストを確認し、プロンプトと effort を調整
2. **高品質 TTS Provider**: Piper（ローカル・ニューラル）またはクラウド TTS を追加。オペラ歌詞の発音確認用に IPA の精度向上
3. **英独伊の形態素解析強化**: spaCy / Stanza を `nlp/tokenizer.py` の裏に追加（格・性・数・法・時制をローカルでも取得）
4. **PDF 論文の取り込み**: PyMuPDF でページ・座標付き抽出 → `segments.page/bbox` に保存、数式ブロックの保護
5. **URL / ChatGPT・Claude 会話ログ / EPUB の取り込み**
6. **翻訳・解析の非同期ジョブ化**: `processing_jobs` を使ったバックグラウンド実行と進捗表示（長文対応）
7. **オペラ・MusicXML 連携**: 歌詞の音節と音符の対応、既存の楽譜ビューアーとの統合
8. **PostgreSQL / Supabase 移行と認証、オンライン同期**、PWA の常時公開
9. **音声認識による発音練習**、AI との語学会話
10. 復習アルゴリズムの FSRS 化、復習カードの種類追加（訳→原語、聞き取り）
