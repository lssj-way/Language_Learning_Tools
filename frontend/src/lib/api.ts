import type {
  AnalysisEnvelope,
  AudioAsset,
  DocumentDetail,
  DocumentSummary,
  Lang,
  ReviewStats,
  SystemStatus,
  VocabItem,
  VoicesResponse,
} from "./types";

const BASE = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError(0, "サーバーに接続できません。バックエンドが起動しているか確認してください。");
  }
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") msg = body.detail;
      else if (Array.isArray(body.detail)) msg = body.detail.map((d: { msg: string }) => d.msg).join(", ");
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, msg);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

const json = (body: unknown) => JSON.stringify(body);

export interface DocumentCreateInput {
  title: string;
  text: string;
  source?: string | null;
  source_type?: string;
  source_lang?: Lang | null;
  split_lines?: boolean | null;
}

export interface VocabCreateInput {
  lang: Lang;
  lemma: string;
  surface: string;
  pos?: string;
  is_multiword?: boolean;
  context_meaning?: string;
  glosses?: Record<string, string>;
  ipa?: string | null;
  provider?: string;
  is_mock?: boolean;
  segment_id?: number | null;
  context_text?: string | null;
  char_start?: number | null;
  char_end?: number | null;
}

export interface TTSInput {
  text: string;
  lang: Lang;
  voice?: string | null;
  speed?: number;
  format?: "mp3" | "wav";
  scope?: "word" | "sentence" | "paragraph" | "text";
  segment_id?: number | null;
}

export const api = {
  status: () => request<SystemStatus>("/api/system/status"),
  detectLanguage: (text: string) =>
    request<{ lang: Lang; confidence: number; scores: Record<Lang, number> }>("/api/detect-language", {
      method: "POST",
      body: json({ text }),
    }),

  listDocuments: () => request<DocumentSummary[]>("/api/documents"),
  getDocument: (id: number) => request<DocumentDetail>(`/api/documents/${id}`),
  createDocument: (data: DocumentCreateInput) =>
    request<DocumentDetail>("/api/documents", { method: "POST", body: json(data) }),
  updateDocument: (id: number, data: { title?: string; source?: string; source_lang?: Lang }) =>
    request<DocumentDetail>(`/api/documents/${id}`, { method: "PATCH", body: json(data) }),
  deleteDocument: (id: number) => request<void>(`/api/documents/${id}`, { method: "DELETE" }),
  translate: (id: number, target_lang: Lang, force = false) =>
    request<{ target_lang: Lang; provider: string; is_mock: boolean; translated: number; cached: number }>(
      `/api/documents/${id}/translate`,
      { method: "POST", body: json({ target_lang, force }) },
    ),

  analyze: (body: { segment_id?: number; context?: string; lang?: Lang; start: number; end: number }) =>
    request<AnalysisEnvelope>("/api/analyze", { method: "POST", body: json(body) }),

  voices: () => request<VoicesResponse>("/api/tts/voices"),
  tts: (body: TTSInput) => request<AudioAsset>("/api/tts", { method: "POST", body: json(body) }),
  listAudio: () => request<AudioAsset[]>("/api/audio"),
  deleteAudio: (id: number) => request<void>(`/api/audio/${id}`, { method: "DELETE" }),
  zipAudio: async (ids: number[]): Promise<Blob> => {
    const res = await fetch(BASE + "/api/audio/zip", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: json({ ids }),
    });
    if (!res.ok) throw new ApiError(res.status, "ZIPの作成に失敗しました");
    return res.blob();
  },
  audioUrl: (a: AudioAsset, download = false) => BASE + a.url + (download ? "?download=true" : ""),

  listVocab: (params: { lang?: string; q?: string } = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v) as [string, string][]);
    return request<VocabItem[]>(`/api/vocab${qs.toString() ? `?${qs}` : ""}`);
  },
  addVocab: (data: VocabCreateInput) => request<VocabItem>("/api/vocab", { method: "POST", body: json(data) }),
  deleteVocab: (id: number) => request<void>(`/api/vocab/${id}`, { method: "DELETE" }),
  dueReviews: (limit = 20) => request<VocabItem[]>(`/api/review/due?limit=${limit}`),
  reviewStats: () => request<ReviewStats>("/api/review/stats"),
  grade: (recordId: number, grade: number) =>
    request<VocabItem["learning"]>(`/api/review/${recordId}`, { method: "POST", body: json({ grade }) }),
};
