/** Minimal inline icon set (no extra dependency). */
const PATHS: Record<string, string> = {
  play: "M8 5v14l11-7z",
  stop: "M6 6h12v12H6z",
  download: "M12 3v12m0 0-4-4m4 4 4-4M4 19h16",
  plus: "M12 5v14M5 12h14",
  close: "M6 6l12 12M18 6 6 18",
  home: "M3 11 12 4l9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  book: "M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zm0 0v16",
  cards: "M7 4h12v14H7zM4 7v13h12",
  docs: "M7 3h7l5 5v13H7zM14 3v5h5",
  audio: "M4 9v6h4l5 4V5L8 9zm12 0a4 4 0 0 1 0 6m2-9a8 8 0 0 1 0 12",
  settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zm7.4-3a7.4 7.4 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a7 7 0 0 0-2-1.2L14.5 3h-5l-.4 2.6a7 7 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6a7.4 7.4 0 0 0 0 2.4l-2 1.6 2 3.4 2.4-1a7 7 0 0 0 2 1.2l.4 2.6h5l.4-2.6a7 7 0 0 0 2-1.2l2.4 1 2-3.4-2-1.6c.1-.4.1-.8.1-1.2z",
  trash: "M4 7h16M10 11v6m4-6v6M6 7l1 13h10l1-13M9 7V4h6v3",
  translate: "M3 5h12M9 3v2m1.5 0C9.5 10 6.5 13.5 3 15m4-6c1.5 3 4 5 7 6m-1 6 4-10 4 10m-1.5-3.5h-5",
  phrase: "M4 7h16M4 12h10M4 17h7",
  check: "M5 13l4 4L19 7",
  info: "M12 8h.01M11 12h1v4h1M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z",
  columns: "M4 4h7v16H4zM13 4h7v16h-7z",
};

export function Icon({ name, className = "h-5 w-5", title }: { name: keyof typeof PATHS | string; className?: string; title?: string }) {
  const filled = name === "play" || name === "stop";
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      fill={filled ? "currentColor" : "none"}
      stroke={filled ? "none" : "currentColor"}
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden={title ? undefined : true}
      role={title ? "img" : undefined}
    >
      {title && <title>{title}</title>}
      <path d={PATHS[name] ?? PATHS.info} />
    </svg>
  );
}
