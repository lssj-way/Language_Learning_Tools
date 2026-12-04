import { useState } from "react";
import { useStatus } from "../lib/useStatus";
import { play, stopAll } from "../lib/speech";
import type { Lang } from "../lib/types";
import { Icon } from "./Icon";

/** Plays text with the engine selected in Settings (server TTS file, or browser speech). */
export function AudioButton({
  text,
  lang,
  scope = "text",
  segmentId,
  label,
  size = "md",
}: {
  text: string;
  lang: Lang;
  scope?: "word" | "sentence" | "paragraph" | "text";
  segmentId?: number;
  label: string;
  size?: "sm" | "md";
}) {
  const { data: status } = useStatus();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const onClick = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setErr(null);
    setBusy(true);
    try {
      await play(text, lang, { scope, segment_id: segmentId, serverAvailable: !!status?.tts.provider });
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : String(ex));
      stopAll();
    } finally {
      setBusy(false);
    }
  };

  const dim = size === "sm" ? "h-8 w-8" : "h-10 w-10";
  return (
    <span className="inline-flex items-center align-middle">
      <button
        type="button"
        onClick={onClick}
        className={`inline-flex ${dim} shrink-0 items-center justify-center rounded-full text-accent-700 hover:bg-accent-100 dark:text-accent-300 dark:hover:bg-accent-900/50`}
        aria-label={label}
        title={label}
        disabled={busy}
      >
        {busy ? (
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-accent-200 border-t-accent-700" />
        ) : (
          <Icon name="play" className={size === "sm" ? "h-4 w-4" : "h-5 w-5"} />
        )}
      </button>
      {err && (
        <span role="alert" className="ml-1 font-sans text-xs text-red-600">
          {err}
        </span>
      )}
    </span>
  );
}
