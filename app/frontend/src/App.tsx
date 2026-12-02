import { useCallback, useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FlaskConical, Mail, X } from "lucide-react";
import { ApiError, api, type CorrectableValues, type MessageDetail as Detail, type MessageSummary, type TriageState } from "@/lib/api";
import { Sidebar } from "@/components/Sidebar";
import { MessageList } from "@/components/MessageList";
import { MessageDetail } from "@/components/MessageDetail";
import { CorrectionDialog } from "@/components/CorrectionDialog";
import { ErrorNotice } from "@/components/ErrorNotice";
import { GmailPanel } from "@/components/GmailPanel";
import { GMAIL_RESULT } from "@/lib/api";

const TRIAGE_DONE: Record<TriageState, string> = { A_TRAITER: "remis à traiter", REPORTE: "reporté", TRIE: "trié" };
const TRIAGE_KEYS: Record<string, TriageState> = { a: "A_TRAITER", r: "REPORTE", t: "TRIE" };

function useDebounced<T>(value: T, ms: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return debounced;
}

interface Toast { text: string; undo?: () => void }

export default function App() {
  const qc = useQueryClient();
  const searchRef = useRef<HTMLInputElement>(null);
  const [view, setView] = useState("a_traiter");
  const [query, setQuery] = useState("");
  const [state, setState] = useState<TriageState | "">("");
  const [selected, setSelected] = useState<number | null>(null);
  const [leftView, setLeftView] = useState<string | null>(null);
  const [correcting, setCorrecting] = useState(false);
  const [failure, setFailure] = useState<unknown>(null);
  const [toast, setToast] = useState<Toast | null>(null);
  const q = useDebounced(query.trim(), 250);

  const me = useQuery({ queryKey: ["me"], queryFn: api.me, retry: false });
  const taxonomy = useQuery({ queryKey: ["taxonomy"], queryFn: api.taxonomy, staleTime: Infinity, enabled: me.isSuccess });
  const views = useQuery({ queryKey: ["views"], queryFn: api.views, refetchInterval: 5000, enabled: me.isSuccess });
  const listKey = ["messages", view, q, state] as const;
  const list = useQuery({
    queryKey: listKey,
    queryFn: () => api.messages({ view, q: q || undefined, state: state || undefined }),
    enabled: me.isSuccess,
    refetchInterval: (query) => (query.state.data?.items.some((m) => m.analysis_status === "PENDING") ? 2000 : 8000),
  });
  const detail = useQuery({
    queryKey: ["message", selected],
    queryFn: () => api.message(selected!),
    enabled: selected !== null && me.isSuccess,
    refetchInterval: (query) => {
      const d = query.state.data;
      return d && (d.analysis.status === "PENDING" || d.analysis.pending_jobs > 0) ? 2000 : false;
    },
  });
  const items = list.data?.items;
  const currentView = views.data?.find((v) => v.id === view);

  // Result of the Google authorization redirect (/?gmail=connected | /?gmail=error&code=...), then clean the URL.
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const result = params.get("gmail");
    if (!result) return;
    if (result === "connected") setToast({ text: "Boîte Gmail connectée en lecture seule. Lancez la synchronisation quand vous êtes prêt." });
    else setFailure(new ApiError(0, GMAIL_RESULT[params.get("code") ?? ""] ?? "La connexion Gmail a échoué.", `gmail=${result} code=${params.get("code")}`));
    window.history.replaceState(null, "", window.location.pathname);
  }, []);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 7000);
    return () => clearTimeout(t);
  }, [toast]);

  const select = useCallback((id: number | null) => {
    setSelected(id);
    setLeftView(null);
    setFailure(null);
  }, []);

  /** Neighbour to open when the current e-mail leaves the list. */
  const neighbour = (rows: MessageSummary[] | undefined, id: number): number | null => {
    if (!rows) return null;
    const i = rows.findIndex((m) => m.id === id);
    if (i < 0) return null;
    return rows[i + 1]?.id ?? rows[i - 1]?.id ?? null;
  };

  /** After a change: refresh counters and the list, then tell whether the e-mail is still in the current view. */
  const refresh = async (data: Detail): Promise<boolean> => {
    qc.setQueryData(["message", data.id], data);
    qc.invalidateQueries({ queryKey: ["views"] });
    await qc.invalidateQueries({ queryKey: ["messages"] });
    const fresh = qc.getQueryData<{ items: MessageSummary[] }>(listKey);
    return !!fresh?.items.some((m) => m.id === data.id);
  };

  const onError = (e: unknown) => {
    setFailure(e);
    if (e instanceof ApiError && e.status === 409) qc.invalidateQueries({ queryKey: ["message", selected] });
  };

  const triage = useMutation({
    mutationFn: async ({ to }: { to: TriageState; undo?: boolean }) => api.triage(detail.data!.id, { version: detail.data!.version, state: to }),
    onSuccess: async (data, { to, undo }) => {
      const before = detail.data?.triage_state ?? "A_TRAITER";
      const next = neighbour(items, data.id);
      const stillHere = await refresh(data);
      if (!stillHere && !undo) select(next);
      if (undo) {
        setToast({ text: "Tri annulé." });
        return;
      }
      setToast({
        text: `E-mail ${TRIAGE_DONE[to]}.`,
        undo: () => {
          select(data.id);
          api.message(data.id).then((fresh) => api.triage(data.id, { version: fresh.version, state: before }))
            .then((restored) => { refresh(restored); setToast({ text: "Tri annulé." }); })
            .catch(onError);
        },
      });
    },
    onError,
  });
  const reanalyse = useMutation({
    mutationFn: () => api.reanalyse(detail.data!.id),
    onSuccess: async (data) => { await refresh(data); setToast({ text: "Nouvelle analyse demandée. Vos corrections restent appliquées." }); },
    onError,
  });
  const correct = useMutation({
    mutationFn: ({ body }: { body: { set?: Partial<CorrectableValues>; revert?: string[] }; label: string }) =>
      api.correct(detail.data!.id, { version: detail.data!.version, ...body }),
    onSuccess: async (data, { label }) => {
      setCorrecting(false);
      const stillHere = await refresh(data);
      if (!stillHere) setLeftView(currentView?.label ?? null);
      setToast({ text: label });
    },
    onError: (e) => { if (e instanceof ApiError && e.status === 409) setCorrecting(false); onError(e); },
  });
  const busy = triage.isPending || reanalyse.isPending || correct.isPending;

  // Keyboard: ↑/↓ (or k/j) move, "/" searches, A/R/T triage the open e-mail. Ignored while typing or in a dialog.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (correcting || e.ctrlKey || e.metaKey || e.altKey || el.closest("input, textarea, select, [role=dialog]")) return;
      if (e.key === "/") { e.preventDefault(); searchRef.current?.focus(); return; }
      if (!items?.length) return;
      const i = items.findIndex((m) => m.id === selected);
      if (e.key === "ArrowDown" || e.key === "j") { e.preventDefault(); select(items[Math.min(i + 1, items.length - 1)]?.id ?? items[0].id); }
      else if (e.key === "ArrowUp" || e.key === "k") { e.preventDefault(); select(items[Math.max(i - 1, 0)]?.id ?? items[0].id); }
      else if (TRIAGE_KEYS[e.key.toLowerCase()] && detail.data && !busy && detail.data.id === selected) {
        const to = TRIAGE_KEYS[e.key.toLowerCase()];
        if (to !== detail.data.triage_state) triage.mutate({ to });
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [items, selected, correcting, detail.data, busy, triage, select]);

  if (me.isError) {
    return (
      <div className="grid h-full place-items-center p-8">
        <div className="max-w-md text-center">
          <Mail className="mx-auto mb-3 size-8 text-ink-3" />
          <h1 className="text-body font-semibold">Accès impossible</h1>
          <div className="mt-3 text-left"><ErrorNotice error={me.error} /></div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      <header className="flex h-11 shrink-0 items-center gap-3 border-b bg-surface px-4">
        <span className="grid size-6 place-items-center rounded bg-accent text-white"><Mail className="size-3.5" /></span>
        <span className="text-body font-semibold tracking-tight text-ink">MailFlow</span>
        <span className="inline-flex items-center gap-1.5 rounded border border-review-line bg-review-soft px-2 py-0.5 text-meta font-medium text-review"
          title="Environnement de développement : e-mails fictifs, analyse automatique simulée">
          <FlaskConical className="size-3.5" />Données fictives, analyse simulée
        </span>
        <span className="ml-auto flex items-center gap-2 text-ui text-ink-2">
          <span className="grid size-6 place-items-center rounded-full bg-hover text-meta font-semibold text-ink-2">OP</span>
          {me.data?.user}
        </span>
      </header>

      {failure != null && (
        <div className="flex items-start gap-3 border-b bg-surface px-4 py-2">
          <div className="flex-1"><ErrorNotice error={failure} title="Votre action n'a pas été enregistrée." /></div>
          <button type="button" onClick={() => setFailure(null)} aria-label="Fermer le message" className="mt-2 rounded p-1 text-ink-3 hover:bg-hover">
            <X className="size-4" />
          </button>
        </div>
      )}

      <div className="grid min-h-0 flex-1 grid-cols-[232px_minmax(360px,440px)_minmax(0,1fr)] 2xl:grid-cols-[248px_480px_minmax(0,1fr)]">
        <Sidebar views={views.data} loading={views.isLoading} current={view}
          onSelect={(id) => { setView(id); select(null); }}
          footer={me.isSuccess ? <GmailPanel onNotice={(text) => setToast({ text })} /> : null} />
        <MessageList
          ref={searchRef}
          title={currentView?.label ?? "E-mails"}
          items={items}
          loading={list.isLoading}
          error={list.isError ? list.error : null}
          onRetry={() => list.refetch()}
          selectedId={selected}
          onSelect={select}
          query={query}
          onQuery={setQuery}
          state={state}
          onState={setState}
          taxonomy={taxonomy.data}
        />
        <MessageDetail
          message={selected !== null ? detail.data : undefined}
          loading={detail.isLoading}
          error={detail.isError ? detail.error : null}
          taxonomy={taxonomy.data}
          busy={busy}
          leftView={leftView}
          onOpenNext={() => select(items?.[0]?.id ?? null)}
          onShowAll={() => { setView("tous"); setState(""); setLeftView(null); }}
          onTriage={(to) => triage.mutate({ to })}
          onReanalyse={() => reanalyse.mutate()}
          onCorrect={() => { correct.reset(); setCorrecting(true); }}
          onConfirmReview={() => correct.mutate({ body: { set: { review_required: false } }, label: "Vérification confirmée." })}
        />
      </div>

      {correcting && detail.data && taxonomy.data && (
        <CorrectionDialog
          key={`${detail.data.id}-${detail.data.version}`}
          open={correcting}
          onOpenChange={setCorrecting}
          message={detail.data}
          taxonomy={taxonomy.data}
          saving={correct.isPending}
          error={correct.isError ? correct.error : null}
          onSave={(body) => correct.mutate({ body, label: body.revert ? "Valeurs automatiques rétablies." : "Correction enregistrée." })}
        />
      )}

      {toast && (
        <div role="status" aria-live="polite"
          className="fixed bottom-5 left-1/2 z-50 flex -translate-x-1/2 items-center gap-3 rounded-md bg-ink px-4 py-2.5 text-ui text-white shadow-lg">
          {toast.text}
          {toast.undo && (
            <button type="button" className="font-semibold text-[#9cc0ee] hover:underline" onClick={() => { const u = toast.undo; setToast(null); u?.(); }}>
              Annuler
            </button>
          )}
          <button type="button" aria-label="Fermer" onClick={() => setToast(null)} className="text-white/60 hover:text-white"><X className="size-4" /></button>
        </div>
      )}
    </div>
  );
}
