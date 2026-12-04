export function MockBadge({ label = "MOCK" }: { label?: string }) {
  return (
    <span
      className="chip bg-amber-100 text-amber-900 ring-1 ring-amber-300 dark:bg-amber-900/40 dark:text-amber-200 dark:ring-amber-700"
      title="AIに接続されていないモック動作です。実際のAI解析ではありません。"
      data-testid="mock-badge"
    >
      {label}
    </span>
  );
}

export function AiBadge({ provider }: { provider: string }) {
  return (
    <span className="chip bg-accent-100 text-accent-900 dark:bg-accent-900/50 dark:text-accent-200" title={provider}>
      AI: {provider}
    </span>
  );
}

export function LangChip({ lang }: { lang: string }) {
  return (
    <span className="chip bg-stone-200 font-mono uppercase text-stone-700 dark:bg-stone-800 dark:text-stone-300">{lang}</span>
  );
}

export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  const msg = error instanceof Error ? error.message : String(error);
  return (
    <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/50 dark:text-red-200">
      {msg}
    </div>
  );
}

export function Spinner({ label = "読み込み中…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 text-sm text-stone-500" role="status">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-stone-300 border-t-accent-600" />
      {label}
    </div>
  );
}
