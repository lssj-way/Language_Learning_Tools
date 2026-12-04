import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { LANG_LABEL, LANGS, POS_JA } from "../lib/langs";
import { downloadAsset, synthesizeOnServer } from "../lib/speech";
import { useSettings } from "../lib/settings";
import type { Lang } from "../lib/types";
import { useStatus } from "../lib/useStatus";
import { AudioButton } from "./AudioButton";
import { AiBadge, ErrorBox, MockBadge, Spinner } from "./Badges";
import { Icon } from "./Icon";

export interface PanelTarget {
  text: string;
  lang: Lang;
  /** stored sentence (absolute offsets) */
  segmentId?: number;
  /** ad-hoc context (offsets inside contextText) */
  contextText: string;
  start: number;
  end: number;
}

export function WordPanel({ target, onClose }: { target: PanelTarget; onClose: () => void }) {
  const qc = useQueryClient();
  const { data: status } = useStatus();
  const [settings] = useSettings();
  const [saved, setSaved] = useState(false);
  const [audioMsg, setAudioMsg] = useState<string | null>(null);

  useEffect(() => {
    setSaved(false);
    setAudioMsg(null);
  }, [target.segmentId, target.start, target.end, target.contextText]);

  const body = target.segmentId
    ? { segment_id: target.segmentId, start: target.start, end: target.end }
    : { context: target.contextText, lang: target.lang, start: target.start, end: target.end };

  const q = useQuery({
    queryKey: ["analysis", body],
    queryFn: () => api.analyze(body),
    staleTime: Infinity,
    retry: false,
  });

  const addVocab = useMutation({
    mutationFn: () => {
      const a = q.data!.analysis;
      return api.addVocab({
        lang: target.lang,
        lemma: a.lemma || a.surface,
        surface: a.surface,
        pos: a.pos ?? "",
        is_multiword: a.is_multiword,
        context_meaning: a.context_meaning,
        glosses: { ...a.meanings },
        ipa: a.ipa,
        provider: q.data!.provider,
        is_mock: q.data!.is_mock,
        segment_id: target.segmentId ?? null,
        context_text: target.segmentId ? null : target.contextText,
        char_start: target.segmentId ? target.start : null,
        char_end: target.segmentId ? target.end : null,
      });
    },
    onSuccess: () => {
      setSaved(true);
      qc.invalidateQueries({ queryKey: ["vocab"] });
      qc.invalidateQueries({ queryKey: ["reviewStats"] });
    },
  });

  const saveAudio = useMutation({
    mutationFn: (format: "mp3" | "wav") => synthesizeOnServer(target.text, target.lang, { format, scope: "word" }),
    onSuccess: (asset) => {
      downloadAsset(asset);
      setAudioMsg(`${asset.format.toUpperCase()} を保存しました（${asset.cached ? "キャッシュ" : "新規生成"}）`);
      qc.invalidateQueries({ queryKey: ["audio"] });
    },
  });

  const a = q.data?.analysis;
  const serverTTS = !!status?.tts.provider;

  return (
    <div className="flex h-full flex-col" data-testid="word-panel">
      <div className="flex items-start gap-2 border-b border-stone-200 px-4 py-3 dark:border-stone-800">
        <div className="min-w-0 flex-1">
          <p className="text-xs text-stone-500">{LANG_LABEL[target.lang]} · 選択</p>
          <h2 className="truncate font-reading text-2xl font-semibold" lang={target.lang}>
            {target.text}
          </h2>
        </div>
        <AudioButton text={target.text} lang={target.lang} scope="word" label="選択した語を再生" />
        <button className="btn-icon" onClick={onClose} aria-label="パネルを閉じる">
          <Icon name="close" />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-3 text-sm">
        {q.isLoading && <Spinner label="解析中…" />}
        <ErrorBox error={q.error} />
        {q.data && a && (
          <>
            <div className="flex flex-wrap items-center gap-2">
              {q.data.is_mock ? <MockBadge label="モック解析" /> : <AiBadge provider={q.data.provider} />}
              {q.data.cached && <span className="chip bg-stone-200 text-stone-600 dark:bg-stone-800 dark:text-stone-300">キャッシュ</span>}
              {a.is_multiword && <span className="chip bg-accent-100 text-accent-900 dark:bg-accent-900/50 dark:text-accent-100">複数語の意味単位</span>}
              {a.do_not_translate && <span className="chip bg-stone-200 text-stone-700 dark:bg-stone-800 dark:text-stone-300">翻訳対象外</span>}
            </div>

            <dl className="grid grid-cols-[6.5rem_1fr] gap-x-3 gap-y-1.5">
              <dt className="text-stone-500">表層形</dt>
              <dd lang={target.lang}>{a.surface}</dd>
              <dt className="text-stone-500">原形</dt>
              <dd lang={target.lang} className="font-medium">{a.lemma}</dd>
              <dt className="text-stone-500">品詞</dt>
              <dd>{POS_JA[a.pos] ?? a.pos}{POS_JA[a.pos] ? <span className="ml-1 text-stone-400">({a.pos})</span> : null}</dd>
              <dt className="text-stone-500">IPA</dt>
              <dd className="font-mono">
                {a.ipa ? `/${a.ipa}/` : <span className="text-stone-400">取得できません</span>}
                {a.ipa && q.data.sources.ipa && <span className="ml-1 font-sans text-xs text-stone-400">({q.data.sources.ipa})</span>}
              </dd>
            </dl>

            <section>
              <h3 className="mb-1 text-xs font-semibold tracking-wide text-stone-500 uppercase">文脈上の意味</h3>
              <p className="rounded-xl bg-stone-100 p-3 leading-relaxed dark:bg-stone-800/70">{a.context_meaning}</p>
            </section>

            <section>
              <h3 className="mb-1 text-xs font-semibold tracking-wide text-stone-500 uppercase">4言語での意味</h3>
              <table className="w-full text-left">
                <tbody>
                  {LANGS.map((l) => (
                    <tr key={l} className="border-b border-stone-100 last:border-0 dark:border-stone-800">
                      <th className="w-24 py-1.5 pr-2 font-normal text-stone-500">{LANG_LABEL[l]}</th>
                      <td className="py-1.5" lang={l}>
                        {a.meanings[l] || <span className="text-stone-400">—</span>}
                        {a.equivalents[l] && a.equivalents[l] !== a.meanings[l] && (
                          <div className="text-xs text-stone-500">訳文中の対応表現: <span lang={l}>{a.equivalents[l]}</span></div>
                        )}
                      </td>
                      <td className="w-8">
                        {a.meanings[l] && <AudioButton size="sm" text={a.meanings[l].split(/[,;(（]/)[0].trim()} lang={l} scope="word" label={`${LANG_LABEL[l]}で再生`} />}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            {a.grammar.length > 0 && (
              <section>
                <h3 className="mb-1 text-xs font-semibold tracking-wide text-stone-500 uppercase">文法的特徴</h3>
                <ul className="flex flex-wrap gap-1.5">
                  {a.grammar.map((g, i) => (
                    <li key={i} className="chip bg-stone-100 text-stone-700 dark:bg-stone-800 dark:text-stone-200">
                      {g.name}: {g.value}
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {a.examples.length > 0 && (
              <section>
                <h3 className="mb-1 text-xs font-semibold tracking-wide text-stone-500 uppercase">例文</h3>
                <ul className="space-y-2">
                  {a.examples.map((ex, i) => (
                    <li key={i} className="border-l-2 border-accent-300 pl-3">
                      <p lang={target.lang} className="font-reading">{ex.text}</p>
                      {ex.translation && <p className="text-stone-500">{ex.translation}</p>}
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {a.notes && <p className="text-xs leading-relaxed text-stone-500">ℹ︎ {a.notes}</p>}
          </>
        )}
      </div>

      <div className="space-y-2 border-t border-stone-200 px-4 py-3 dark:border-stone-800">
        <div className="flex flex-wrap gap-2">
          <button
            className="btn-primary flex-1"
            disabled={!q.data || addVocab.isPending || saved}
            onClick={() => addVocab.mutate()}
            data-testid="add-vocab"
          >
            <Icon name={saved ? "check" : "plus"} className="h-4 w-4" />
            {saved ? "単語帳に登録済み" : "単語帳に登録"}
          </button>
          <button
            className="btn-ghost"
            disabled={!serverTTS || saveAudio.isPending}
            onClick={() => saveAudio.mutate(settings.exportFormat)}
            title={serverTTS ? "音声ファイルを保存" : "ファイル保存にはサーバーTTSが必要です"}
          >
            <Icon name="download" className="h-4 w-4" />
            {settings.exportFormat.toUpperCase()}
          </button>
          <button
            className="btn-ghost"
            disabled={!serverTTS || saveAudio.isPending}
            onClick={() => saveAudio.mutate(settings.exportFormat === "mp3" ? "wav" : "mp3")}
          >
            {settings.exportFormat === "mp3" ? "WAV" : "MP3"}
          </button>
        </div>
        {!serverTTS && <p className="text-xs text-stone-500">サーバーTTS未設定のため、音声はブラウザ再生のみ（ファイル保存不可）です。</p>}
        {audioMsg && <p className="text-xs text-accent-700 dark:text-accent-300">{audioMsg}</p>}
        <ErrorBox error={addVocab.error || saveAudio.error} />
      </div>
    </div>
  );
}
