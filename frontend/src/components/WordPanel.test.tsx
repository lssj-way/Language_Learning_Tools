import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { WordPanel } from "./WordPanel";

const analysis = {
  analysis: {
    surface: "Lieder",
    lemma: "Lied",
    pos: "NOUN",
    is_multiword: false,
    context_meaning: "歌（複数形）",
    meanings: { en: "songs", de: "Lieder", it: "canzoni", ja: "歌" },
    equivalents: { en: "", de: "", it: "", ja: "" },
    ipa: "liːdɐ",
    grammar: [{ name: "性", value: "Neutrum" }],
    examples: [],
    notes: null,
    do_not_translate: false,
  },
  provider: "mock",
  is_mock: true,
  cached: false,
  sources: { ipa: "espeak-ng" },
};

function mockFetch() {
  return vi.fn(async (url: string, init?: RequestInit) => {
    const body = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
    if (url.endsWith("/api/analyze")) return body(analysis);
    if (url.endsWith("/api/system/status"))
      return body({ llm: { is_mock: true }, tts: { provider: null, formats: [] }, languages: [] });
    if (url.endsWith("/api/vocab") && init?.method === "POST") return body({ id: 1 }, 201);
    return body({}, 404);
  });
}

function renderPanel() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <WordPanel target={{ text: "Lieder", lang: "de", segmentId: 3, contextText: "Leise flehen meine Lieder", start: 19, end: 25 }} onClose={() => {}} />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("WordPanel", () => {
  it("shows analysis fields in 4 languages and marks mock output", async () => {
    vi.stubGlobal("fetch", mockFetch());
    renderPanel();
    expect(await screen.findByText("Lied")).toBeInTheDocument();
    expect(screen.getByText("歌（複数形）")).toBeInTheDocument();
    expect(screen.getByText("songs")).toBeInTheDocument();
    expect(screen.getByText("canzoni")).toBeInTheDocument();
    expect(screen.getByText("/liːdɐ/")).toBeInTheDocument();
    expect(screen.getByText("性: Neutrum")).toBeInTheDocument();
    expect(screen.getByTestId("mock-badge")).toHaveTextContent("モック解析");
  });

  it("registers the word in the vocabulary", async () => {
    const f = mockFetch();
    vi.stubGlobal("fetch", f);
    renderPanel();
    await screen.findByText("Lied");
    await userEvent.click(screen.getByTestId("add-vocab"));
    await waitFor(() => expect(screen.getByTestId("add-vocab")).toHaveTextContent("登録済み"));
    const call = f.mock.calls.find(([u, i]) => String(u).endsWith("/api/vocab") && i?.method === "POST")!;
    const sent = JSON.parse(String(call[1]!.body));
    expect(sent).toMatchObject({ lemma: "Lied", lang: "de", segment_id: 3, is_mock: true, char_start: 19 });
  });

  it("disables file export without server TTS", async () => {
    vi.stubGlobal("fetch", mockFetch());
    renderPanel();
    await screen.findByText("Lied");
    expect(await screen.findByText(/ブラウザ再生のみ/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /MP3/ })).toBeDisabled();
  });
});
