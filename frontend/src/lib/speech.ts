import { api } from "./api";
import { LANG_BCP47 } from "./langs";
import { getSettings } from "./settings";
import type { AudioAsset, Lang } from "./types";

/**
 * Two clearly separated audio paths:
 *  - "server": backend TTS generates a real audio file (cacheable, downloadable).
 *  - "browser": Web Speech API speaks directly; NOTHING is saved as a file.
 */

let current: HTMLAudioElement | null = null;

export function stopAll() {
  current?.pause();
  current = null;
  if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
}

export function browserSpeechSupported(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function browserVoices(lang: Lang): SpeechSynthesisVoice[] {
  if (!browserSpeechSupported()) return [];
  const prefix = LANG_BCP47[lang].slice(0, 2);
  return window.speechSynthesis.getVoices().filter((v) => v.lang.toLowerCase().startsWith(prefix));
}

export function speakInBrowser(text: string, lang: Lang, speed?: number) {
  if (!browserSpeechSupported()) throw new Error("このブラウザは音声合成に対応していません");
  stopAll();
  const s = getSettings();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = LANG_BCP47[lang];
  u.rate = speed ?? s.speed;
  const wanted = s.browserVoice[lang];
  const v = browserVoices(lang).find((x) => x.voiceURI === wanted) ?? browserVoices(lang)[0];
  if (v) u.voice = v;
  window.speechSynthesis.speak(u);
}

export async function synthesizeOnServer(
  text: string,
  lang: Lang,
  opts: { format?: "mp3" | "wav"; scope?: "word" | "sentence" | "paragraph" | "text"; segment_id?: number } = {},
): Promise<AudioAsset> {
  const s = getSettings();
  return api.tts({
    text,
    lang,
    voice: s.serverVoice[lang] ?? null,
    speed: s.speed,
    format: opts.format ?? "mp3",
    scope: opts.scope ?? "text",
    segment_id: opts.segment_id ?? null,
  });
}

export async function playOnServer(
  text: string,
  lang: Lang,
  opts: { scope?: "word" | "sentence" | "paragraph" | "text"; segment_id?: number } = {},
): Promise<AudioAsset> {
  const asset = await synthesizeOnServer(text, lang, { ...opts, format: "mp3" });
  stopAll();
  current = new Audio(api.audioUrl(asset));
  await current.play();
  return asset;
}

/** Play using the engine chosen in Settings (falls back to the browser if the server has no TTS). */
export async function play(
  text: string,
  lang: Lang,
  opts: { scope?: "word" | "sentence" | "paragraph" | "text"; segment_id?: number; serverAvailable?: boolean } = {},
): Promise<"server" | "browser"> {
  const s = getSettings();
  if (s.playback === "server" && opts.serverAvailable !== false) {
    await playOnServer(text, lang, opts);
    return "server";
  }
  speakInBrowser(text, lang);
  return "browser";
}

export function downloadBlob(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadAsset(asset: AudioAsset) {
  const a = document.createElement("a");
  a.href = api.audioUrl(asset, true);
  a.download = "";
  document.body.appendChild(a);
  a.click();
  a.remove();
}
