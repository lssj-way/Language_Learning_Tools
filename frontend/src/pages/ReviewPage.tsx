import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { AudioButton } from "../components/AudioButton";
import { ErrorBox, LangChip, MockBadge, Spinner } from "../components/Badges";
import { api } from "../lib/api";
import { LANGS } from "../lib/langs";
import { Highlight } from "./VocabPage";

const GRADES = [
  { grade: 1, label: "もう一度", cls: "bg-red-600 hover:bg-red-700" },
  { grade: 3, label: "難しい", cls: "bg-amber-600 hover:bg-amber-700" },
  { grade: 4, label: "良い", cls: "bg-accent-700 hover:bg-accent-800" },
  { grade: 5, label: "簡単", cls: "bg-sky-700 hover:bg-sky-800" },
];

export function ReviewPage() {
  const qc = useQueryClient();
  const due = useQuery({ queryKey: ["due"], queryFn: () => api.dueReviews(50) });
  const stats = useQuery({ queryKey: ["reviewStats"], queryFn: api.reviewStats });
  const [idx, setIdx] = useState(0);
  const [revealed, setRevealed] = useState(false);

  const grade = useMutation({
    mutationFn: ({ id, g }: { id: number; g: number }) => api.grade(id, g),
    onSuccess: () => {
      setRevealed(false);
      setIdx((i) => i + 1);
      qc.invalidateQueries({ queryKey: ["reviewStats"] });
      qc.invalidateQueries({ queryKey: ["vocab"] });
    },
  });

  if (due.isLoading) return <Spinner />;
  const items = due.data ?? [];
  const card = items[idx];

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-center gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">復習</h1>
        {stats.data && (
          <span className="ml-auto text-sm text-stone-500">
            期限 {stats.data.due} · 合計 {stats.data.total} · 今日 {stats.data.reviewed_today}
          </span>
        )}
      </div>
      <ErrorBox error={due.error || grade.error} />
      {!card ? (
        <div className="card p-8 text-center">
          <p className="text-lg font-medium">{items.length ? "今回の復習は完了しました 🎉" : "復習期限の単語はありません"}</p>
          <div className="mt-4 flex justify-center gap-2">
            <button
              className="btn-ghost"
              onClick={() => {
                setIdx(0);
                due.refetch();
              }}
            >
              再読み込み
            </button>
            <Link to="/vocab" className="btn-primary">
              単語帳へ
            </Link>
          </div>
        </div>
      ) : (
        <div className="card p-6" data-testid="review-card">
          <div className="flex items-center gap-2 text-xs text-stone-500">
            <LangChip lang={card.lang} />
            {idx + 1} / {items.length}
            {card.senses[0]?.is_mock && <MockBadge />}
          </div>
          <div className="mt-4 flex items-center justify-center gap-2">
            <p className="font-reading text-4xl font-semibold" lang={card.lang}>
              {card.lemma}
            </p>
            <AudioButton text={card.lemma} lang={card.lang} scope="word" label="再生" />
          </div>
          {card.occurrences[0] && (
            <p className="mt-4 text-center font-reading text-stone-600 dark:text-stone-300" lang={card.lang}>
              <Highlight text={card.occurrences[0].context_text} needle={card.occurrences[0].surface} />
            </p>
          )}
          {revealed ? (
            <div className="mt-6 space-y-2 border-t border-stone-200 pt-4 text-center dark:border-stone-800">
              {card.ipa && <p className="font-mono text-sm text-stone-500">/{card.ipa}/</p>}
              <p className="text-lg">{card.senses[0]?.definition || "（意味未登録）"}</p>
              {card.senses[0] && (
                <p className="text-sm text-stone-500">
                  {LANGS.filter((l) => card.senses[0].glosses[l]).map((l) => `${l.toUpperCase()}: ${card.senses[0].glosses[l]}`).join(" · ")}
                </p>
              )}
              <div className="grid grid-cols-4 gap-2 pt-4">
                {GRADES.map((g) => (
                  <button
                    key={g.grade}
                    className={`btn text-white ${g.cls}`}
                    disabled={grade.isPending || !card.learning}
                    onClick={() => grade.mutate({ id: card.learning!.id, g: g.grade })}
                  >
                    {g.label}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <button className="btn-primary mt-6 w-full" onClick={() => setRevealed(true)}>
              答えを見る
            </button>
          )}
        </div>
      )}
    </div>
  );
}
