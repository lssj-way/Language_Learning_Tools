# Troubleshooting / 開発中に遭遇した問題

| 症状 | 原因 | 対処 |
|---|---|---|
| 日本語の音声やIPAが「Chinese letter」と読まれる | espeak-ng は漢字を読めない | MeCab で読み（カタカナ）に変換してから espeak-ng に渡す（`nlp/tokenizer.ja_reading`） |
| 短いドイツ語の歌詞行がイタリア語と判定された | 母音で終わる語を伊語の特徴として数えていた | 伊語の特徴を語尾 -are/-ere/-ire 等に限定、独語の機能語を追加。短い歌詞行のテストを追加 |
| 日本語の専門用語（平均自由行程）が検出されない | 正規表現の `\b` 相当の境界が日本語では成立しない | 日本語は境界なしで照合 |
| `vite` E2E 起動時に "Found another Vite dev process" | Vite 8 のプロジェクトロック | Playwright の webServer で `--bypass-lock` を付与 |
| SQLAlchemy SAWarning: DELETE expected N rows | 段落削除時に DB の ON DELETE CASCADE が先に文を削除 | `Segment` に `confirm_deleted_rows=False` |
| SQLite で日時のタイムゾーンが失われる | SQLite の DATETIME は tz を保持しない | `UTCDateTime` 型で UTC 正規化 |
| MP3 が作れない | FFmpeg 未インストール | WAV は利用可。`ffmpeg` をインストールすると MP3 が有効（設定画面に表示） |
| 音声ボタンを押しても何も起きない（サーバーTTS） | 読み上げエンジンが1つもない | `make voices`（Piper）、Mac の `say`、または espeak-ng を用意。設定で「ブラウザ音声合成」も選べる |
| 発音が機械的・なめらかでない | espeak-ng（フォルマント合成）で読み上げている | `make voices` で Piper を入れてバックエンドを再起動。日本語は Mac の高品質音声（Kyoko 拡張など）を追加 |
| MP3/WAV の再生時間が約48,696秒と表示される | espeak-ng `--stdout` は WAV ヘッダーのサイズを埋められず約2GBと書く | `services/audio.normalize_wav` で保存前に修正。既存データは起動時に `repair_audio_durations` が修復 |
| iPhone から接続できない | Vite が localhost のみで待ち受け | `npm run dev -- --host`（`make dev` は指定済み）、PC のファイアウォール許可 |
