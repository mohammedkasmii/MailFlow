import { forwardRef, useEffect, useRef } from "react";
import { CheckCheck, Clock, Inbox, Mail, RefreshCw, Search } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import type { MessageSummary, Taxonomy, TriageState } from "@/lib/api";
import { PRIORITY_TONE } from "@/lib/labels";
import { cn, formatListDate } from "@/lib/utils";
import { AnalysisTag, AttachmentCount, CategoryTag, categoryName, CorrectedTag, Priority, ReviewTag, StatusTag } from "./indicators";
import { ErrorNotice } from "./ErrorNotice";

const STATES: { id: TriageState | ""; label: string }[] = [
  { id: "", label: "Tous" },
  { id: "A_TRAITER", label: "À traiter" },
  { id: "REPORTE", label: "Reportés" },
  { id: "TRIE", label: "Triés" },
];

function Row({ m, selected, onSelect, taxonomy }: {
  m: MessageSummary; selected: boolean; onSelect: () => void; taxonomy?: Taxonomy;
}) {
  const ref = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (selected) ref.current?.scrollIntoView({ block: "nearest" });
  }, [selected]);
  const unread = m.triage_state === "A_TRAITER";
  const others = m.category_ids.filter((c) => c !== m.primary_category_id);
  return (
    <button
      ref={ref}
      type="button"
      onClick={onSelect}
      aria-current={selected ? "true" : undefined}
      className={cn(
        "relative block w-full border-b px-4 py-2.5 text-left outline-none transition-colors focus-visible:bg-hover focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-focus",
        selected ? "bg-selected" : "bg-surface hover:bg-hover",
      )}
    >
      {m.priority && <span className={cn("absolute inset-y-2 left-1 w-[3px] rounded-full", PRIORITY_TONE[m.priority].bar)} />}
      <div className="flex items-baseline gap-3">
        <span className={cn("min-w-0 flex-1 truncate text-ui", unread ? "font-semibold text-ink" : "text-ink-2")}>
          {m.sender_name ?? m.sender_email}
        </span>
        <span className={cn("tabular shrink-0 text-meta", unread ? "font-medium text-ink-2" : "text-ink-3")}>
          {formatListDate(m.received_at)}
        </span>
      </div>
      <div className={cn("truncate text-ui", unread ? "font-medium text-ink" : "text-ink-2")}>{m.subject}</div>
      <div className="truncate text-ui text-ink-3">{m.summary_fr ?? m.snippet}</div>
      <div className="mt-1.5 flex items-center gap-2">
        {m.analysis_status === "ANALYSED" || m.priority ? <Priority priority={m.priority} taxonomy={taxonomy} /> : <AnalysisTag status={m.analysis_status} />}
        {m.primary_category_id && <CategoryTag id={m.primary_category_id} taxonomy={taxonomy} strong />}
        {others.length > 0 && <span className="text-meta text-ink-3" title={others.map((c) => categoryName(c, taxonomy)).join(", ")}>+{others.length}</span>}
        <span className="ml-auto flex items-center gap-1.5">
          {m.review_required && m.analysis_status === "ANALYSED" && <ReviewTag />}
          {m.source === "gmail" && <StatusTag tone="neutral" icon={Mail} title="E-mail réel importé de Gmail (lecture seule)">Gmail</StatusTag>}
          {m.corrected && <CorrectedTag />}
          {m.triage_state === "REPORTE" && <StatusTag tone="neutral" icon={Clock}>Reporté</StatusTag>}
          {m.triage_state === "TRIE" && <StatusTag tone="neutral" icon={CheckCheck}>Trié</StatusTag>}
          <AttachmentCount count={m.attachment_count} />
        </span>
      </div>
    </button>
  );
}

export const MessageList = forwardRef<HTMLInputElement, {
  title: string; items: MessageSummary[] | undefined; loading: boolean; error: unknown;
  onRetry: () => void; selectedId: number | null; onSelect: (id: number) => void;
  query: string; onQuery: (q: string) => void; state: TriageState | ""; onState: (s: TriageState | "") => void;
  taxonomy?: Taxonomy;
}>(function MessageList(props, searchRef) {
  const { items, loading, error, selectedId, taxonomy } = props;
  return (
    <section className="flex min-h-0 flex-col border-r bg-surface" aria-label="Liste des e-mails">
      <div className="space-y-2.5 border-b px-4 pb-2.5 pt-3">
        <div className="flex items-baseline justify-between gap-2">
          <h1 className="text-body font-semibold">{props.title}</h1>
          {items && <span className="tabular text-meta text-ink-3">{items.length} e-mail{items.length > 1 ? "s" : ""}</span>}
        </div>
        <label className="relative block">
          <Search className="pointer-events-none absolute left-2.5 top-2 size-4 text-ink-3" />
          <input
            ref={searchRef}
            value={props.query}
            onChange={(e) => props.onQuery(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Escape") { props.onQuery(""); e.currentTarget.blur(); } }}
            placeholder="Rechercher un expéditeur, un objet, un dossier"
            aria-label="Rechercher dans la vue"
            className="h-8 w-full rounded-md border border-line-strong bg-surface pl-8 pr-10 text-ui placeholder:text-ink-3 focus:border-focus focus:outline-none focus:ring-2 focus:ring-focus/25"
          />
          <kbd className="absolute right-2 top-[7px]">/</kbd>
        </label>
        <div className="flex gap-1" role="group" aria-label="Filtrer par état de tri">
          {STATES.map((s) => (
            <button
              key={s.id || "all"}
              type="button"
              onClick={() => props.onState(s.id)}
              aria-pressed={props.state === s.id}
              className={cn(
                "h-6 rounded px-2 text-meta font-medium transition-colors",
                props.state === s.id ? "bg-ink text-white" : "text-ink-2 hover:bg-hover",
              )}
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto">
        {error ? (
          <div className="p-4">
            <ErrorNotice error={error} title="Les e-mails n'ont pas pu être chargés." />
            <Button variant="outline" size="xs" className="mt-2" onClick={props.onRetry}><RefreshCw />Réessayer</Button>
          </div>
        ) : loading && !items ? (
          Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="space-y-2 border-b px-4 py-3">
              <Skeleton className="h-3.5 w-1/2" /><Skeleton className="h-3.5 w-4/5" /><Skeleton className="h-3 w-3/5" />
            </div>
          ))
        ) : items && items.length === 0 ? (
          <div className="flex flex-col items-center px-8 py-16 text-center">
            <Inbox className="mb-3 size-7 text-ink-3" />
            <p className="text-ui font-medium text-ink">{props.query ? "Aucun résultat" : "Aucun e-mail dans cette vue"}</p>
            <p className="mt-1 text-ui text-ink-3">
              {props.query ? "Modifiez la recherche ou le filtre de tri." : "Les nouveaux e-mails apparaîtront ici après leur réception."}
            </p>
          </div>
        ) : (
          <ul aria-label="E-mails">
            {items?.map((m) => (
              <li key={m.id}>
                <Row m={m} selected={m.id === selectedId} onSelect={() => props.onSelect(m.id)} taxonomy={taxonomy} />
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="flex items-center gap-3 border-t px-4 py-2 text-meta text-ink-3">
        <span className="flex items-center gap-1"><kbd>↑</kbd><kbd>↓</kbd> naviguer</span>
        <span className="flex items-center gap-1"><kbd>A</kbd><kbd>R</kbd><kbd>T</kbd> trier</span>
        <span className="flex items-center gap-1"><kbd>/</kbd> rechercher</span>
      </div>
    </section>
  );
});
