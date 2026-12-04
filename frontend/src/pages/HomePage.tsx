import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { LangChip, MockBadge } from "../components/Badges";
import { api } from "../lib/api";
import { LANG_LABEL } from "../lib/langs";
import { useStatus } from "../lib/useStatus";

export function HomePage() {
  const docs = useQuery({ queryKey: ["documents"], queryFn: api.listDocuments });
  const stats = useQuery({ queryKey: ["reviewStats"], queryFn: api.reviewStats });
  const { data: status } = useStatus();

  return (
    <div className="space-y-6">
      <section className="card overflow-hidden">
        <div className="bg-gradient-to-br from-accent-700 to-accent-900 p-6 text-white">
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">あらゆる文章を、4言語の教材に。</h1>
          <p className="mt-2 max-w-2xl text-accent-100">
            論文、ニュース、AIとの会話、オペラの歌詞を貼り付けて、English · Deutsch · Italiano · 日本語 を行き来しながら学びます。
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Link to="/documents/new" className="btn bg-white text-accent-900 hover:bg-accent-50">
              ＋ 文章を追加
            </Link>
            <Link to="/review" className="btn border border-white/40 text-white hover:bg-white/10">
              復習する{stats.data ? `（${stats.data.due}件）` : ""}
            </Link>
          </div>
        </div>
      </section>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="教材" value={docs.data?.length ?? "–"} />
        <Stat label="単語帳" value={stats.data?.total ?? "–"} />
        <Stat label="今日の復習" value={stats.data ? `${stats.data.reviewed_today}` : "–"} />
      </div>

      {status && (
        <section className="card p-4 text-sm">
          <h2 className="mb-2 font-semibold">システム状態</h2>
          <ul className="space-y-1 text-stone-600 dark:text-stone-300">
            <li className="flex items-center gap-2">
              翻訳・解析: <code>{status.llm.analysis_provider}</code>
              {status.llm.is_mock && <MockBadge label="モック（AI未接続）" />}
            </li>
            <li>
              音声ファイル生成: {status.tts.provider ? <code>{status.tts.provider}</code> : "未設定（ブラウザ再生のみ）"}
              {status.tts.provider && ` · ${status.tts.formats.map((f) => f.toUpperCase()).join(" / ")}`}
            </li>
          </ul>
        </section>
      )}

      <section>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="font-semibold">最近の教材</h2>
          <Link to="/documents" className="text-sm text-accent-700 hover:underline dark:text-accent-300">
            すべて表示
          </Link>
        </div>
        <ul className="grid gap-3 md:grid-cols-2">
          {docs.data?.slice(0, 4).map((d) => (
            <li key={d.id}>
              <Link to={`/documents/${d.id}`} className="card block p-4 hover:border-accent-300">
                <div className="flex items-center gap-2">
                  <LangChip lang={d.source_lang} />
                  <span className="truncate font-medium">{d.title}</span>
                </div>
                <p className="mt-1 line-clamp-2 text-sm text-stone-500">{d.preview}</p>
              </Link>
            </li>
          ))}
          {docs.data?.length === 0 && (
            <li className="text-sm text-stone-500">
              まだ教材がありません。<Link to="/documents/new" className="text-accent-700 underline">サンプルから始める</Link>
            </li>
          )}
        </ul>
      </section>
      <p className="text-xs text-stone-400">対応言語: {Object.values(LANG_LABEL).join(" · ")}</p>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="card p-4">
      <p className="text-sm text-stone-500">{label}</p>
      <p className="mt-1 text-3xl font-semibold tabular-nums">{value}</p>
    </div>
  );
}
