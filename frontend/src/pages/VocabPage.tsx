import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { AudioButton } from "../components/AudioButton";
import { ErrorBox, LangChip, MockBadge, Spinner } from "../components/Badges";
import { Icon } from "../components/Icon";
import { api } from "../lib/api";
import { LANG_LABEL, LANGS, POS_JA } from "../lib/langs";
import type { Lang, VocabItem } from "../lib/types";

export function VocabPage() {
  const qc = useQueryClient();
  const [lang, setLang] = useState<"" | Lang>("");
  const [q, setQ] = useState("");
  const vocab = useQuery({ queryKey: ["vocab", lang, q], queryFn: () => api.listVocab({ lang, q }) });
  const del = useMutation({
    mutationFn: api.deleteVocab,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["vocab"] });
      qc.invalidateQueries({ queryKey: ["reviewStats"] });
    },
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">単語帳</h1>
        <Link to="/review" className="btn-primary ml-auto">
          復習する
        </Link>
      </div>
      <div className="flex flex-wrap gap-2">
        <input className="input max-w-xs" placeholder="原形で検索" value={q} onChange={(e) => setQ(e.target.value)} aria-label="検索" />
        <select className="input w-auto" value={lang} onChange={(e) => setLang(e.target.value as "" | Lang)} aria-label="言語で絞り込み">
          <option value="">すべての言語</option>
          {LANGS.map((l) => (
            <option key={l} value={l}>
              {LANG_LABEL[l]}
            </option>
          ))}
        </select>
      </div>
      {vocab.isLoading && <Spinner />}
      <ErrorBox error={vocab.error || del.error} />
      <ul className="grid gap-3 lg:grid-cols-2">
        {vocab.data?.map((v) => <VocabCard key={v.id} v={v} onDelete={() => del.mutate(v.id)} />)}
      </ul>
      {vocab.data?.length === 0 && <p className="text-stone-500">まだ単語がありません。文章ビュワーで単語をタップして登録してください。</p>}
    </div>
  );
}

function VocabCard({ v, onDelete }: { v: VocabItem; onDelete: () => void }) {
  const [open, setOpen] = useState(false);
  const sense = v.senses[0];
  return (
    <li className="card p-4" data-testid="vocab-item">
      <div className="flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <LangChip lang={v.lang} />
            <span className="font-reading text-xl font-semibold" lang={v.lang}>
              {v.lemma}
            </span>
            {v.pos && <span className="text-xs text-stone-500">{POS_JA[v.pos] ?? v.pos}</span>}
            {v.ipa && <span className="font-mono text-xs text-stone-500">/{v.ipa}/</span>}
            {sense?.is_mock && <MockBadge />}
          </div>
          {sense && <p className="mt-1 text-sm">{sense.definition}</p>}
          {sense && (
            <p className="mt-1 text-xs text-stone-500">
              {LANGS.filter((l) => sense.glosses[l]).map((l) => `${l.toUpperCase()}: ${sense.glosses[l]}`).join(" · ")}
            </p>
          )}
        </div>
        <AudioButton text={v.lemma} lang={v.lang} scope="word" label={`${v.lemma} を再生`} />
        <button className="btn-icon" onClick={onDelete} aria-label={`${v.lemma} を削除`}>
          <Icon name="trash" />
        </button>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-stone-500">
        <span>習熟度 {"●".repeat(v.learning?.proficiency ?? 0)}{"○".repeat(5 - (v.learning?.proficiency ?? 0))}</span>
        <span>復習 {v.learning?.review_count ?? 0}回</span>
        {v.learning?.last_reviewed_at && <span>最終 {new Date(v.learning.last_reviewed_at).toLocaleDateString()}</span>}
        {v.learning && <span>次回 {new Date(v.learning.next_review_at).toLocaleString()}</span>}
        <button className="ml-auto text-accent-700 hover:underline dark:text-accent-300" onClick={() => setOpen(!open)}>
          出現文脈 {v.occurrences.length}件 {open ? "▲" : "▼"}
        </button>
      </div>
      {open && (
        <ul className="mt-2 space-y-2">
          {v.occurrences.map((o) => (
            <li key={o.id} className="rounded-xl bg-stone-100 p-2 text-sm dark:bg-stone-800/60">
              <p className="font-reading" lang={v.lang}>
                <Highlight text={o.context_text} needle={o.surface} />
              </p>
              <p className="mt-1 text-xs text-stone-500">
                {o.document_id ? <Link to={`/documents/${o.document_id}`} className="underline">{o.source_label}</Link> : o.source_label ?? "手入力"} ·{" "}
                {new Date(o.created_at).toLocaleString()}
              </p>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}

export function Highlight({ text, needle }: { text: string; needle: string }) {
  const i = needle ? text.indexOf(needle) : -1;
  if (i < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, i)}
      <mark className="rounded bg-amber-200 px-0.5 dark:bg-amber-500/70 dark:text-stone-950">{needle}</mark>
      {text.slice(i + needle.length)}
    </>
  );
}
