import { useCallback, useEffect, useSyncExternalStore } from "react";
import type { Lang } from "./types";

/** Per-device preferences (stored in localStorage; secrets never live here). */
export interface Settings {
  theme: "system" | "light" | "dark";
  /** server = file-producing TTS on the backend; browser = Web Speech API (playback only) */
  playback: "server" | "browser";
  speed: number;
  serverVoice: Partial<Record<Lang, string>>;
  browserVoice: Partial<Record<Lang, string>>;
  exportFormat: "mp3" | "wav";
  fontScale: number;
}

const KEY = "mlp.settings";
export const DEFAULT_SETTINGS: Settings = {
  theme: "system",
  playback: "server",
  speed: 1,
  serverVoice: {},
  browserVoice: {},
  exportFormat: "mp3",
  fontScale: 1,
};

let cache: Settings | null = null;
const listeners = new Set<() => void>();

function read(): Settings {
  if (cache) return cache;
  try {
    cache = { ...DEFAULT_SETTINGS, ...JSON.parse(localStorage.getItem(KEY) || "{}") };
  } catch {
    cache = { ...DEFAULT_SETTINGS };
  }
  return cache!;
}

export function saveSettings(patch: Partial<Settings>) {
  cache = { ...read(), ...patch };
  try {
    localStorage.setItem(KEY, JSON.stringify(cache));
  } catch {
    /* private mode etc. */
  }
  listeners.forEach((l) => l());
}

export function getSettings(): Settings {
  return read();
}

export function useSettings(): [Settings, (patch: Partial<Settings>) => void] {
  const s = useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    read,
    read,
  );
  const set = useCallback((patch: Partial<Settings>) => saveSettings(patch), []);
  return [s, set];
}

export function applyTheme(theme: Settings["theme"]) {
  const dark = theme === "dark" || (theme === "system" && window.matchMedia?.("(prefers-color-scheme: dark)").matches);
  document.documentElement.classList.toggle("dark", !!dark);
}

export function useThemeEffect() {
  const [s] = useSettings();
  useEffect(() => {
    applyTheme(s.theme);
    document.documentElement.style.setProperty("--reader-scale", String(s.fontScale));
    if (s.theme !== "system" || !window.matchMedia) return;
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const fn = () => applyTheme("system");
    mq.addEventListener?.("change", fn);
    return () => mq.removeEventListener?.("change", fn);
  }, [s.theme, s.fontScale]);
}
