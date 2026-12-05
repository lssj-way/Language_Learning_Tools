import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { MockBadge } from "../components/Badges";
import { api } from "../lib/api";
import { engineLabel, LANG_LABEL, LANGS } from "../lib/langs";
import { useSettings } from "../lib/settings";
import { browserSpeechSupported, browserVoices, speakInBrowser } from "../lib/speech";
import { useStatus } from "../lib/useStatus";

const SAMPLE = { en: "Hello, nice to meet you.", de: "Guten Tag, schön Sie kennenzulernen.", it: "Buongiorno, piacere di conoscerla.", ja: "こんにちは、はじめまして。" } as const;

export function SettingsPage() {
  const [s, set] = useSettings();
  const { data: status } = useStatus();
  const voices = useQuery({ queryKey: ["voices"], queryFn: api.voices });
  const [, force] = useState(0);
  useEffect(() => {
    if (!browserSpeechSupported()) return;
    const fn = () => force((n) => n + 1);
    window.speechSynthesis.addEventListener?.("voiceschanged", fn);
    return () => window.speechSynthesis.removeEventListener?.("voiceschanged", fn);
  }, []);

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">設定</h1>

      <section className="card space-y-3 p-4">
        <h2 className="font-semibold">表示</h2>
        <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="テーマ">
          {(["system", "light", "dark"] as const).map((t) => (
            <button key={t} role="radio" aria-checked={s.theme === t} className={s.theme === t ? "btn-primary" : "btn-ghost"} onClick={() => set({ theme: t })}>
              {{ system: "システムに合わせる", light: "ライト", dark: "ダーク" }[t]}
            </button>
          ))}
        </div>
        <label className="block text-sm">
          本文の文字サイズ: ×{s.fontScale.toFixed(2)}
          <input type="range" min={0.85} max={1.6} step={0.05} value={s.fontScale} onChange={(e) => set({ fontScale: Number(e.target.value) })} className="w-full" />
        </label>
      </section>

      <section className="card space-y-3 p-4">
        <h2 className="font-semibold">音声</h2>
        <div className="grid gap-2 sm:grid-cols-2">
          <label className={`card cursor-pointer p-3 ${s.playback === "server" ? "ring-2 ring-accent-500" : ""}`}>
            <input type="radio" name="pb" className="mr-2" checked={s.playback === "server"} onChange={() => set({ playback: "server" })} disabled={!status?.tts.provider} />
            <strong>サーバーTTS</strong>
            <p className="mt-1 text-xs text-stone-500">
              音声ファイルを生成（MP3/WAV保存・キャッシュ可）。{status?.tts.provider ? `エンジン: ${status.tts.provider}` : "未設定"}
            </p>
          </label>
          <label className={`card cursor-pointer p-3 ${s.playback === "browser" ? "ring-2 ring-accent-500" : ""}`}>
            <input type="radio" name="pb" className="mr-2" checked={s.playback === "browser"} onChange={() => set({ playback: "browser" })} disabled={!browserSpeechSupported()} />
            <strong>ブラウザ音声合成</strong>
            <p className="mt-1 text-xs text-stone-500">端末の音声で再生のみ。ファイルとして保存はできません。</p>
          </label>
        </div>
        <label className="block text-sm">
          再生速度: ×{s.speed.toFixed(2)}
          <input type="range" min={0.5} max={1.5} step={0.05} value={s.speed} onChange={(e) => set({ speed: Number(e.target.value) })} className="w-full" />
        </label>
        <label className="block text-sm">
          保存形式（既定）:
          <select className="input mt-1 w-auto" value={s.exportFormat} onChange={(e) => set({ exportFormat: e.target.value as "mp3" | "wav" })}>
            <option value="mp3">MP3</option>
            <option value="wav">WAV</option>
          </select>
        </label>

        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-stone-500">
              <th className="py-1 font-normal">言語</th>
              <th className="py-1 font-normal">サーバー話者</th>
              <th className="py-1 font-normal">ブラウザ話者</th>
            </tr>
          </thead>
          <tbody>
            {LANGS.map((l) => (
              <tr key={l}>
                <td className="py-1 pr-2">{LANG_LABEL[l]}</td>
                <td className="py-1 pr-2">
                  <select
                    className="input py-1 text-sm"
                    aria-label={`${LANG_LABEL[l]} サーバー話者`}
                    value={s.serverVoice[l] ?? ""}
                    onChange={(e) => set({ serverVoice: { ...s.serverVoice, [l]: e.target.value || undefined } })}
                    disabled={!voices.data?.provider}
                  >
                    <option value="">既定{voices.data?.default_engine?.[l] ? `（${engineLabel(voices.data.default_engine[l])}）` : ""}</option>
                    {[...new Set((voices.data?.voices[l] ?? []).map((v) => v.engine ?? ""))].map((eng) => (
                      <optgroup key={eng} label={engineLabel(eng || null)}>
                        {voices.data!.voices[l]!.filter((v) => (v.engine ?? "") === eng).map((v) => (
                          <option key={v.id} value={v.id}>
                            {v.name}
                          </option>
                        ))}
                      </optgroup>
                    ))}
                  </select>
                </td>
                <td className="py-1">
                  <div className="flex gap-1">
                    <select
                      className="input py-1 text-sm"
                      aria-label={`${LANG_LABEL[l]} ブラウザ話者`}
                      value={s.browserVoice[l] ?? ""}
                      onChange={(e) => set({ browserVoice: { ...s.browserVoice, [l]: e.target.value || undefined } })}
                    >
                      <option value="">既定</option>
                      {browserVoices(l).map((v) => (
                        <option key={v.voiceURI} value={v.voiceURI}>
                          {v.name}
                        </option>
                      ))}
                    </select>
                    <button className="btn-ghost px-2" onClick={() => speakInBrowser(SAMPLE[l], l)} disabled={!browserSpeechSupported()} title="ブラウザ音声で試聴">
                      ▶
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card space-y-2 p-4 text-sm">
        <h2 className="font-semibold">AIプロバイダー（サーバー側の環境変数で設定）</h2>
        {status ? (
          <ul className="space-y-1">
            <li className="flex items-center gap-2">
              現在: <code>{status.llm.analysis_provider}</code> {status.llm.is_mock && <MockBadge label="モック" />}
            </li>
            <li className="text-stone-500">
              APIキーはブラウザには保存しません。<code>backend/.env</code> に <code>ANTHROPIC_API_KEY</code>（Claude）または
              <code>MLP_OPENAI_COMPAT_BASE_URL</code>（Ollama などローカルLLM）を設定してバックエンドを再起動してください。
            </li>
          </ul>
        ) : (
          <p className="text-stone-500">バックエンドに接続できません。</p>
        )}
      </section>
    </div>
  );
}
