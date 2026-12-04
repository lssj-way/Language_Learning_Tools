import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ErrorBox, LangChip, Spinner } from "../components/Badges";
import { Icon } from "../components/Icon";
import { api } from "../lib/api";
import { SOURCE_TYPES } from "../lib/langs";

export function DocumentsPage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["documents"], queryFn: api.listDocuments });
  const del = useMutation({
    mutationFn: api.deleteDocument,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">教材一覧</h1>
        <Link to="/documents/new" className="btn-primary">
          <Icon name="plus" className="h-4 w-4" /> 新しい教材
        </Link>
      </div>
      {q.isLoading && <Spinner />}
      <ErrorBox error={q.error || del.error} />
      <ul className="space-y-3">
        {q.data?.map((d) => (
          <li key={d.id} className="card flex items-start gap-3 p-4">
            <Link to={`/documents/${d.id}`} className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <LangChip lang={d.source_lang} />
                <span className="font-medium">{d.title}</span>
                <span className="chip bg-stone-100 text-stone-600 dark:bg-stone-800 dark:text-stone-300">
                  {SOURCE_TYPES.find((s) => s.value === d.source_type)?.label ?? d.source_type}
                </span>
              </div>
              {d.source && <p className="mt-0.5 text-xs text-stone-500">出典: {d.source}</p>}
              <p className="mt-1 line-clamp-2 text-sm text-stone-600 dark:text-stone-400">{d.preview}</p>
              <p className="mt-1 text-xs text-stone-400">
                {d.sentence_count}文 · 翻訳済み: {d.translated_langs.length ? d.translated_langs.join(", ").toUpperCase() : "なし"} ·{" "}
                {new Date(d.created_at).toLocaleString()}
              </p>
            </Link>
            <button
              className="btn-icon"
              aria-label={`${d.title} を削除`}
              onClick={() => {
                if (window.confirm(`「${d.title}」を削除しますか？（単語帳の文脈は残ります）`)) del.mutate(d.id);
              }}
            >
              <Icon name="trash" className="h-5 w-5" />
            </button>
          </li>
        ))}
      </ul>
      {q.data?.length === 0 && <p className="text-stone-500">教材はまだありません。</p>}
    </div>
  );
}
