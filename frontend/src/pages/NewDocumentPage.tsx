import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ErrorBox } from "../components/Badges";
import { api } from "../lib/api";
import { LANG_LABEL, LANGS, SOURCE_TYPES } from "../lib/langs";
import { SAMPLES } from "../lib/samples";
import type { Lang } from "../lib/types";

export function NewDocumentPage() {
  const nav = useNavigate();
  const qc = useQueryClient();
  const [title, setTitle] = useState("");
  const [source, setSource] = useState("");
  const [sourceType, setSourceType] = useState("text");
  const [lang, setLang] = useState<"auto" | Lang>("auto");
  const [splitLines, setSplitLines] = useState(false);
  const [text, setText] = useState("");
  const [detected, setDetected] = useState<{ lang: Lang; confidence: number } | null>(null);

  useEffect(() => setSplitLines(sourceType === "lyrics"), [sourceType]);

  useEffect(() => {
    if (text.trim().length < 8) {
      setDetected(null);
      return;
    }
    const t = setTimeout(() => {
      api.detectLanguage(text).then((d) => setDetected(d), () => setDetected(null));
    }, 400);
    return () => clearTimeout(t);
  }, [text]);

  const create = useMutation({
    mutationFn: () =>
      api.createDocument({
        title: title.trim() || text.trim().slice(0, 40),
        text,
        source: source || null,
        source_type: sourceType,
        source_lang: lang === "auto" ? null : lang,
        split_lines: splitLines,
      }),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: ["documents"] });
      nav(`/documents/${d.id}`);
    },
  });

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">新しい教材</h1>

      <div className="card p-4">
        <p className="mb-2 text-sm font-medium">サンプルから始める</p>
        <div className="flex flex-wrap gap-2">
          {SAMPLES.map((s) => (
            <button
              key={s.title}
              className="btn-ghost text-left"
              onClick={() => {
                setTitle(s.title);
                setSource(s.source);
                setSourceType(s.source_type);
                setText(s.text);
                setLang("auto");
              }}
            >
              <span className="font-mono text-xs uppercase text-stone-400">{s.lang}</span> {s.title}
            </button>
          ))}
        </div>
      </div>

      <form
        className="card space-y-4 p-4"
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
      >
        <div>
          <label className="label" htmlFor="text">
            文章（貼り付け）
          </label>
          <textarea
            id="text"
            className="input min-h-56 font-reading leading-relaxed"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="論文の一節、ニュース、AIとの会話、歌詞などを貼り付けてください。段落は空行で区切ります。"
            required
          />
          {detected && (
            <p className="mt-1 text-xs text-stone-500" data-testid="detected">
              自動判定: <strong>{LANG_LABEL[detected.lang]}</strong>（信頼度 {(detected.confidence * 100).toFixed(0)}%）
            </p>
          )}
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label" htmlFor="title">
              タイトル
            </label>
            <input id="title" className="input" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="省略時は冒頭から自動" />
          </div>
          <div>
            <label className="label" htmlFor="source">
              出典
            </label>
            <input id="source" className="input" value={source} onChange={(e) => setSource(e.target.value)} placeholder="著者・作品名・URL など" />
          </div>
          <div>
            <label className="label" htmlFor="stype">
              種類
            </label>
            <select id="stype" className="input" value={sourceType} onChange={(e) => setSourceType(e.target.value)}>
              {SOURCE_TYPES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="lang">
              原文の言語
            </label>
            <select id="lang" className="input" value={lang} onChange={(e) => setLang(e.target.value as "auto" | Lang)}>
              <option value="auto">自動判定{detected ? `（${LANG_LABEL[detected.lang]}）` : ""}</option>
              {LANGS.map((l) => (
                <option key={l} value={l}>
                  {LANG_LABEL[l]}
                </option>
              ))}
            </select>
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={splitLines} onChange={(e) => setSplitLines(e.target.checked)} />
          改行ごとに区切る（歌詞・詩向け）
        </label>
        <ErrorBox error={create.error} />
        <button type="submit" className="btn-primary w-full sm:w-auto" disabled={!text.trim() || create.isPending}>
          {create.isPending ? "保存中…" : "保存して開く"}
        </button>
      </form>
    </div>
  );
}
