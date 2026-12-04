import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AudioButton } from "../components/AudioButton";
import { ErrorBox, MockBadge, Spinner } from "../components/Badges";
import { Icon } from "../components/Icon";
import { WordPanel, type PanelTarget } from "../components/WordPanel";
import { api } from "../lib/api";
import { LANG_LABEL, LANGS } from "../lib/langs";
import { nextSelection, splitWords, termAt, type Selection } from "../lib/selection";
import type { DocumentDetail, Lang, Sentence } from "../lib/types";

type View = "original" | Lang;

export function ViewerPage() {
  const { id } = useParams();
  const docId = Number(id);
  const qc = useQueryClient();
  const docQ = useQuery({ queryKey: ["document", docId], queryFn: () => api.getDocument(docId) });
  const [view, setView] = useState<View>("original");
  const [parallel, setParallel] = useState(false);
  const [phraseMode, setPhraseMode] = useState(false);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [panel, setPanel] = useState<PanelTarget | null>(null);

  const doc = docQ.data;
  const targetLang: Lang | null = view === "original" || (doc && view === doc.source_lang) ? null : view;

  const translate = useMutation({
    mutationFn: ({ lang, force }: { lang: Lang; force?: boolean }) => api.translate(docId, lang, force),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["document", docId] }),
  });

  // Fetch translations on demand when a not-yet-translated language is displayed.
  const missing = useMemo(() => {
    if (!doc || !targetLang) return false;
    return doc.paragraphs.some((p) => p.sentences.some((s) => !s.translations[targetLang]));
  }, [doc, targetLang]);
  useEffect(() => {
    if (missing && targetLang && !translate.isPending && !translate.isError) translate.mutate({ lang: targetLang });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [missing, targetLang]);

  const changeLang = useMutation({
    mutationFn: (lang: Lang) => api.updateDocument(docId, { source_lang: lang }),
    onSuccess: (d) => {
      qc.setQueryData(["document", docId], d);
      setSelection(null);
      setPanel(null);
    },
  });

  const closePanel = useCallback(() => {
    setPanel(null);
    setSelection(null);
  }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && closePanel();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [closePanel]);

  if (docQ.isLoading) return <Spinner />;
  if (docQ.error || !doc) return <ErrorBox error={docQ.error ?? "教材が見つかりません"} />;

  const onTokenTap = (s: Sentence, tokenIdx: number, extend: boolean, el?: HTMLElement) => {
    const tok = s.tokens[tokenIdx];
    // On phones the bottom sheet covers the lower part of the screen: keep the tapped word visible above it.
    if (el && window.innerWidth < 1024) {
      requestAnimationFrame(() => {
        const top = el.getBoundingClientRect().top;
        if (top > window.innerHeight * 0.3) window.scrollBy({ top: top - 140, behavior: "smooth" });
      });
    }
    const next = nextSelection(selection, s, tok, { extend: extend || phraseMode });
    setSelection(next);
    setPanel(
      next
        ? {
            text: next.text,
            lang: doc.source_lang,
            segmentId: s.id,
            contextText: s.text,
            start: next.start,
            end: next.end,
          }
        : null,
    );
  };

  const onTranslatedWordTap = (lang: Lang, sentenceText: string, start: number, end: number) => {
    setSelection(null);
    setPanel({ text: sentenceText.slice(start, end), lang, contextText: sentenceText, start, end });
  };

  const anyMock = targetLang
    ? doc.paragraphs.some((p) => p.sentences.some((s) => s.translations[targetLang]?.is_mock))
    : false;

  return (
    <div className={`lg:grid lg:gap-6 ${panel ? "pb-[62dvh] lg:grid-cols-[minmax(0,1fr)_400px] lg:pb-0" : ""}`}>
      <div className="min-w-0">
        <div className="mb-4">
          <Link to="/documents" className="text-sm text-accent-700 hover:underline dark:text-accent-300">
            ← 教材一覧
          </Link>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">{doc.title}</h1>
          {doc.source && <p className="text-sm text-stone-500">出典: {doc.source}</p>}
        </div>

        <Toolbar
          doc={doc}
          view={view}
          setView={(v) => {
            setView(v);
            closePanel();
          }}
          parallel={parallel}
          setParallel={setParallel}
          phraseMode={phraseMode}
          setPhraseMode={setPhraseMode}
          onChangeLang={(l) => changeLang.mutate(l)}
          changingLang={changeLang.isPending}
        />

        {translate.isPending && <Spinner label={`${targetLang ? LANG_LABEL[targetLang] : ""}に翻訳中…`} />}
        <ErrorBox error={translate.error || changeLang.error} />
        {targetLang && anyMock && (
          <p className="mb-3 flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
            <MockBadge label="モック翻訳" />
            AIプロバイダー未設定のため、翻訳は実際の翻訳ではありません（原文に印を付けて表示しています）。
          </p>
        )}

        <article className="reader card space-y-6 p-4 sm:p-6" data-testid="reader">
          {doc.paragraphs.map((p) => {
            const paraText = doc.raw_text.slice(p.char_start, p.char_end);
            return (
              <section key={p.id} className="group relative">
                <div className="-mt-2 -mb-1 flex items-center justify-end gap-1 font-sans text-xs text-stone-400 opacity-80 group-hover:opacity-100">
                  段落
                  <AudioButton size="sm" text={paraText} lang={doc.source_lang} scope="paragraph" segmentId={p.id} label="段落を再生" />
                </div>
                <div className={doc.split_lines ? "space-y-1" : "space-y-2"}>
                  {p.sentences.map((s) => (
                    <SentenceRow
                      key={s.id}
                      sentence={s}
                      doc={doc}
                      view={view}
                      targetLang={targetLang}
                      parallel={parallel}
                      selection={selection}
                      onTokenTap={onTokenTap}
                      onTranslatedWordTap={onTranslatedWordTap}
                    />
                  ))}
                </div>
              </section>
            );
          })}
        </article>
        <p className="mt-3 text-xs text-stone-500">
          ヒント: 単語をタップすると詳細を表示します。点線の語は専門用語（複数語で1つの概念）です。フレーズは Shift+クリック、
          またはスマートフォンでは「フレーズ選択」をオンにして範囲の端をタップします。
        </p>
      </div>

      {panel && (
        <aside
          className="fixed inset-x-0 bottom-0 z-40 max-h-[62dvh] overflow-hidden rounded-t-3xl border-t border-stone-200 bg-white shadow-2xl lg:sticky lg:top-[4.5rem] lg:z-0 lg:h-[calc(100dvh-6rem)] lg:max-h-none lg:rounded-2xl lg:border lg:shadow-sm dark:border-stone-800 dark:bg-stone-900"
          style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
          aria-label="単語詳細"
        >
          <div className="mx-auto mt-2 h-1.5 w-10 rounded-full bg-stone-300 lg:hidden dark:bg-stone-700" />
          <div className="h-[calc(62dvh-1rem)] lg:h-full">
            <WordPanel target={panel} onClose={closePanel} />
          </div>
        </aside>
      )}
    </div>
  );
}

function Toolbar(props: {
  doc: DocumentDetail;
  view: View;
  setView: (v: View) => void;
  parallel: boolean;
  setParallel: (b: boolean) => void;
  phraseMode: boolean;
  setPhraseMode: (b: boolean) => void;
  onChangeLang: (l: Lang) => void;
  changingLang: boolean;
}) {
  const { doc, view } = props;
  const opts: { v: View; label: string }[] = [
    { v: "original", label: `原文` },
    ...LANGS.filter((l) => l !== doc.source_lang).map((l) => ({ v: l as View, label: LANG_LABEL[l] })),
  ];
  return (
    <div className="z-20 -mx-4 mb-4 md:sticky md:top-14 space-y-2 border-b border-stone-200 bg-stone-50/95 px-4 py-2 backdrop-blur dark:border-stone-800 dark:bg-stone-950/95">
      <div className="flex flex-wrap items-center gap-2">
        <div role="tablist" aria-label="表示言語" className="flex overflow-x-auto rounded-xl bg-stone-200 p-1 dark:bg-stone-800">
          {opts.map((o) => (
            <button
              key={o.v}
              role="tab"
              aria-selected={view === o.v}
              onClick={() => props.setView(o.v)}
              className={`rounded-lg px-3 py-1.5 text-sm whitespace-nowrap ${
                view === o.v ? "bg-white font-semibold shadow-sm dark:bg-stone-950" : "text-stone-600 dark:text-stone-300"
              }`}
            >
              {o.label}
              {o.v === "original" && <span className="ml-1 font-mono text-xs uppercase opacity-70">{doc.source_lang}</span>}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-1.5 text-sm">
          <input type="checkbox" checked={props.parallel} onChange={(e) => props.setParallel(e.target.checked)} disabled={view === "original"} />
          <Icon name="columns" className="h-4 w-4" /> 並列表示
        </label>
        <button
          className={`btn min-h-8 px-2.5 py-1 ${props.phraseMode ? "bg-amber-200 text-stone-900" : "btn-ghost"}`}
          aria-pressed={props.phraseMode}
          onClick={() => props.setPhraseMode(!props.phraseMode)}
        >
          <Icon name="phrase" className="h-4 w-4" /> フレーズ選択
        </button>
      </div>
      <div className="flex flex-wrap items-center gap-2 text-xs text-stone-500">
        <span>原文の言語:</span>
        <select
          aria-label="原文の言語"
          className="rounded-lg border border-stone-300 bg-white px-2 py-1 text-xs dark:border-stone-700 dark:bg-stone-900"
          value={doc.source_lang}
          disabled={props.changingLang}
          onChange={(e) => props.onChangeLang(e.target.value as Lang)}
        >
          {LANGS.map((l) => (
            <option key={l} value={l}>
              {LANG_LABEL[l]}
            </option>
          ))}
        </select>
        <span>
          {doc.lang_manually_set ? "手動設定" : `自動判定（信頼度 ${(doc.lang_confidence * 100).toFixed(0)}%）`}
          {!doc.lang_manually_set && doc.lang_confidence < 0.5 && " ⚠ 判定に自信がありません。確認してください"}
        </span>
      </div>
    </div>
  );
}

function SentenceRow({
  sentence: s,
  doc,
  view,
  targetLang,
  parallel,
  selection,
  onTokenTap,
  onTranslatedWordTap,
}: {
  sentence: Sentence;
  doc: DocumentDetail;
  view: View;
  targetLang: Lang | null;
  parallel: boolean;
  selection: Selection | null;
  onTokenTap: (s: Sentence, idx: number, extend: boolean, el?: HTMLElement) => void;
  onTranslatedWordTap: (lang: Lang, text: string, start: number, end: number) => void;
}) {
  const tr = targetLang ? s.translations[targetLang] : undefined;
  const showOriginal = view === "original" || !targetLang || parallel;
  const showTranslation = !!targetLang;

  const original = (
    <div className="flex items-start gap-1">
      <p lang={doc.source_lang} className="flex-1" data-testid="sentence">
        <OriginalTokens s={s} selection={selection} onTokenTap={onTokenTap} />
      </p>
      <AudioButton size="sm" text={s.text} lang={doc.source_lang} scope="sentence" segmentId={s.id} label="文を再生" />
    </div>
  );

  const translation = tr ? (
    <div className="flex items-start gap-1">
      <p lang={targetLang!} className={`flex-1 ${parallel ? "text-stone-600 dark:text-stone-300" : ""}`} data-testid="translation">
        {tr.is_mock ? (
          <span className="text-stone-500">{tr.text}</span>
        ) : (
          splitWords(tr.text).map((w, i) =>
            w.word ? (
              <span key={i} className="tok" role="button" tabIndex={0} onClick={() => onTranslatedWordTap(targetLang!, tr.text, w.start, w.end)}>
                {w.text}
              </span>
            ) : (
              <span key={i}>{w.text}</span>
            ),
          )
        )}
      </p>
      {!tr.is_mock && <AudioButton size="sm" text={tr.text} lang={targetLang!} scope="sentence" label="訳文を再生" />}
    </div>
  ) : showTranslation ? (
    <p className="text-sm text-stone-400">（翻訳待ち）</p>
  ) : null;

  if (parallel && showTranslation) {
    return (
      <div className="grid gap-x-6 gap-y-1 border-b border-stone-100 pb-2 last:border-0 md:grid-cols-2 dark:border-stone-800">
        {original}
        {translation}
      </div>
    );
  }
  return <div>{showOriginal ? original : translation}</div>;
}

function OriginalTokens({
  s,
  selection,
  onTokenTap,
}: {
  s: Sentence;
  selection: Selection | null;
  onTokenTap: (s: Sentence, idx: number, extend: boolean, el?: HTMLElement) => void;
}) {
  const parts: React.ReactNode[] = [];
  let cursor = s.char_start;
  s.tokens.forEach((t, i) => {
    if (t.char_start > cursor) parts.push(s.text.slice(cursor - s.char_start, t.char_start - s.char_start));
    const selected = selection?.sentenceId === s.id && t.char_start >= selection.start && t.char_end <= selection.end && t.kind !== "punct";
    if (t.kind === "punct") {
      parts.push(<span key={t.id}>{t.surface}</span>);
    } else {
      const inTerm = !!termAt(s, t);
      parts.push(
        <span
          key={t.id}
          role="button"
          tabIndex={0}
          data-token={t.surface}
          className={`tok ${inTerm ? "tok-term" : ""} ${t.kind === "protected" || t.kind === "symbol" ? "tok-protected" : ""} ${selected ? "tok-selected" : ""}`}
          onClick={(e) => onTokenTap(s, i, e.shiftKey, e.currentTarget)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              onTokenTap(s, i, e.shiftKey, e.currentTarget);
            }
          }}
          title={t.lemma && t.lemma !== t.surface ? t.lemma : undefined}
        >
          {t.surface}
        </span>,
      );
    }
    cursor = t.char_end;
  });
  if (cursor < s.char_end) parts.push(s.text.slice(cursor - s.char_start));
  return <>{parts}</>;
}

