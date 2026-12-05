import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { ErrorBox, LangChip, Spinner } from "../components/Badges";
import { Icon } from "../components/Icon";
import { api } from "../lib/api";
import { engineLabel, LANG_LABEL, LANGS } from "../lib/langs";
import { useSettings } from "../lib/settings";
import { downloadAsset, downloadBlob, synthesizeOnServer } from "../lib/speech";
import type { Lang } from "../lib/types";
import { useStatus } from "../lib/useStatus";

export function AudioPage() {
  const qc = useQueryClient();
  const { data: status } = useStatus();
  const [settings] = useSettings();
  const list = useQuery({ queryKey: ["audio"], queryFn: api.listAudio });
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [text, setText] = useState("");
  const [lang, setLang] = useState<Lang>("de");
  const [format, setFormat] = useState<"mp3" | "wav">(settings.exportFormat);

  const gen = useMutation({
    mutationFn: () => synthesizeOnServer(text, lang, { format, scope: "text" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["audio"] }),
  });
  const del = useMutation({
    mutationFn: api.deleteAudio,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["audio"] }),
  });
  const zip = useMutation({
    mutationFn: () => api.zipAudio([...selected]),
    onSuccess: (blob) => downloadBlob(blob, "audio_export.zip"),
  });

  const serverTTS = !!status?.tts.provider;
  const toggle = (id: number) =>
    setSelected((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">音声管理</h1>
      <div className="card space-y-1 p-4 text-sm">
        <p>
          <strong>サーバーTTS（ファイル生成）:</strong>{" "}
          {serverTTS ? `${status!.tts.provider} — ${status!.tts.formats.map((f) => f.toUpperCase()).join(" / ")} で保存できます` : "未設定（音声ファイルは作れません）"}
        </p>
        {serverTTS && status!.tts.engines && (
          <p data-testid="tts-engines">
            言語ごとの既定エンジン: {LANGS.map((l) => `${LANG_LABEL[l]} ${engineLabel(status!.tts.engines?.[l])}`).join(" / ")}
          </p>
        )}
        {serverTTS && LANGS.some((l) => status!.tts.engines?.[l] === "espeak-ng") && (
          <p className="text-amber-700 dark:text-amber-300">
            eSpeak は機械的な声です。<code>scripts/setup_piper.sh</code> で Piper の音声（英・独・伊）を入れるか、Mac の「システム設定 &gt; アクセシビリティ &gt; 読み上げコンテンツ」で日本語などの高品質音声を追加すると自然になります。
          </p>
        )}
        <p className="text-stone-500">
          ブラウザ音声合成は再生専用で、ファイルとしては保存されません。生成した音声はサーバーにキャッシュされ、同じ条件では再利用されます。
        </p>
      </div>

      <form
        className="card space-y-3 p-4"
        onSubmit={(e) => {
          e.preventDefault();
          gen.mutate();
        }}
      >
        <h2 className="font-semibold">音声ファイルを作成</h2>
        <textarea className="input min-h-24" value={text} onChange={(e) => setText(e.target.value)} placeholder="読み上げる文章" aria-label="読み上げる文章" />
        <div className="flex flex-wrap items-center gap-2">
          <select className="input w-auto" value={lang} onChange={(e) => setLang(e.target.value as Lang)} aria-label="言語">
            {LANGS.map((l) => (
              <option key={l} value={l}>
                {LANG_LABEL[l]}
              </option>
            ))}
          </select>
          <select className="input w-auto" value={format} onChange={(e) => setFormat(e.target.value as "mp3" | "wav")} aria-label="形式">
            <option value="mp3">MP3</option>
            <option value="wav">WAV</option>
          </select>
          <button className="btn-primary" disabled={!serverTTS || !text.trim() || gen.isPending}>
            {gen.isPending ? "生成中…" : "生成"}
          </button>
        </div>
        <ErrorBox error={gen.error} />
      </form>

      <div className="flex flex-wrap items-center gap-2">
        <h2 className="font-semibold">生成済み音声</h2>
        <span className="text-sm text-stone-500">{selected.size}件選択</span>
        <button className="btn-ghost ml-auto" disabled={!selected.size || zip.isPending} onClick={() => zip.mutate()}>
          <Icon name="download" className="h-4 w-4" /> ZIPでダウンロード
        </button>
      </div>
      {list.isLoading && <Spinner />}
      <ErrorBox error={list.error || del.error || zip.error} />
      <ul className="space-y-2">
        {list.data?.map((a) => (
          <li key={a.id} className="card flex flex-wrap items-center gap-3 p-3">
            <input type="checkbox" checked={selected.has(a.id)} onChange={() => toggle(a.id)} aria-label={`選択: ${a.text}`} />
            <LangChip lang={a.lang} />
            <div className="min-w-0 flex-1">
              <p className="truncate font-reading" lang={a.lang}>
                {a.text}
              </p>
              <p className="text-xs text-stone-500">
                {a.format.toUpperCase()} · {(a.size_bytes / 1024).toFixed(1)} KB
                {a.duration_seconds ? ` · ${a.duration_seconds.toFixed(1)}秒` : ""} · {a.voice} · ×{a.speed} · {a.provider}
              </p>
            </div>
            <audio controls preload="none" src={api.audioUrl(a)} className="h-9 max-w-full" />
            <button className="btn-icon" onClick={() => downloadAsset(a)} aria-label="ダウンロード">
              <Icon name="download" />
            </button>
            <button className="btn-icon" onClick={() => del.mutate(a.id)} aria-label="削除">
              <Icon name="trash" />
            </button>
          </li>
        ))}
      </ul>
      {list.data?.length === 0 && <p className="text-stone-500">まだ音声はありません。</p>}
    </div>
  );
}
