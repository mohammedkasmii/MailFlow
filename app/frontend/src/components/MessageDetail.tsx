import type { ReactNode } from "react";
import {
  AlertTriangle, CheckCheck, CheckCircle2, ChevronRight, CircleHelp, Clock, ExternalLink, FileText, Inbox, Loader2, Mail, Pencil,
  RefreshCw, ShieldCheck, UserCheck, XCircle,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { CorrectableValues, Fact, HistoryEvent, MessageDetail as Detail, Taxonomy, TriageState } from "@/lib/api";
import { actorLabel, describeEvent, EVIDENCE_FIELD, PRIORITY_BASIS } from "@/lib/labels";
import { cn, formatLongDate, formatSize } from "@/lib/utils";
import { AutoTag, categoryName, Priority, priorityLabel, StatusTag, subcategoryName } from "./indicators";
import { ErrorNotice } from "./ErrorNotice";

const TRIAGE: { id: TriageState; label: string; key: string; icon: typeof Inbox }[] = [
  { id: "A_TRAITER", label: "À traiter", key: "A", icon: Inbox },
  { id: "REPORTE", label: "Reporté", key: "R", icon: Clock },
  { id: "TRIE", label: "Trié", key: "T", icon: CheckCheck },
];
const FACT_OF_FIELD: Record<string, string> = {
  deadline: "deadline_today_or_past", vehicle_immobilised: "vehicle_immobilised",
  complaint_or_escalation: "complaint_or_escalation", is_reminder: "is_reminder",
};
const dateTime = (iso: string) =>
  new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(iso));

/** Who corrected a field and when, from the audit trail (latest correction that set it). */
function provenance(history: HistoryEvent[], field: keyof CorrectableValues) {
  const event = history.find((e) => e.action === "CORRECTION" && ((e.details.set as string[] | undefined) ?? []).includes(field));
  return event ? `${actorLabel(event.actor)} le ${dateTime(event.created_at)}` : null;
}

function Source({ m, field, autoText }: { m: Detail; field: keyof CorrectableValues; autoText?: string }) {
  if (field in m.corrections) {
    return (
      <span className="inline-flex items-center gap-1 text-meta text-human" title={autoText ? `Valeur automatique : ${autoText}` : undefined}>
        <UserCheck className="size-3.5" />{`Corrigé par ${provenance(m.history, field) ?? "un opérateur"}.`}
        {autoText !== undefined && <span className="text-ink-3">{`Valeur automatique : ${autoText}.`}</span>}
      </span>
    );
  }
  return null; // automatic values are labelled once, at the top of the synthesis
}

function Row({ label, children, source }: { label: string; children: ReactNode; source?: ReactNode }) {
  return (
    <div className="grid grid-cols-[132px_minmax(0,1fr)] gap-3 py-1.5">
      <dt className="text-ui text-ink-3">{label}</dt>
      <dd className="min-w-0 text-ui text-ink">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1">{children}</div>
        {source && <div className="mt-0.5">{source}</div>}
      </dd>
    </div>
  );
}

function Fold({ title, hint, children, defaultOpen = false }: { title: string; hint?: string; children: ReactNode; defaultOpen?: boolean }) {
  return (
    <details className="group border-t" open={defaultOpen}>
      <summary className="flex cursor-pointer select-none list-none items-center gap-2 px-6 py-3 hover:bg-hover [&::-webkit-details-marker]:hidden">
        <ChevronRight className="size-4 text-ink-3 transition-transform group-open:rotate-90" />
        <span className="text-ui font-semibold text-ink">{title}</span>
        {hint && <span className="text-meta text-ink-3">{hint}</span>}
      </summary>
      <div className="px-6 pb-5 pl-12">{children}</div>
    </details>
  );
}

function EvidenceStatus({ field, verified, source, fact }: { field: string; verified: boolean; source: string; fact?: Fact }) {
  if (!verified) {
    return (
      <span className="inline-flex items-center gap-1 text-meta font-medium text-review">
        {source === "QUOTED_HISTORY" ? <AlertTriangle className="size-3.5" /> : <CircleHelp className="size-3.5" />}
        {source === "QUOTED_HISTORY" ? "Présente seulement dans l'historique cité" : "Introuvable dans le message"}
      </span>
    );
  }
  if (field !== "request" && fact?.predicted === true && fact.support && fact.support !== "supported") {
    return (
      <span className="inline-flex items-center gap-1 text-meta font-medium text-review">
        <AlertTriangle className="size-3.5" />Citation retrouvée, mais elle ne confirme pas le fait
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-meta font-medium text-accent">
      <CheckCircle2 className="size-3.5" />Retrouvée dans le message
    </span>
  );
}

export function MessageDetail(props: {
  message: Detail | undefined; loading: boolean; error: unknown; taxonomy?: Taxonomy; busy: boolean;
  leftView: string | null; onOpenNext: () => void; onShowAll: () => void;
  onTriage: (state: TriageState) => void; onReanalyse: () => void; onCorrect: () => void; onConfirmReview: () => void;
}) {
  const { message: m, taxonomy, busy } = props;
  if (props.error) return <div className="p-6"><ErrorNotice error={props.error} title="Cet e-mail n'a pas pu être chargé." /></div>;
  if (props.loading && !m) {
    return (
      <div className="space-y-3 p-6">
        <Skeleton className="h-6 w-2/3" /><Skeleton className="h-4 w-1/3" /><Skeleton className="h-28 w-full" /><Skeleton className="h-48 w-full" />
      </div>
    );
  }
  if (!m) {
    return (
      <div className="flex h-full flex-col items-center justify-center bg-surface text-center">
        <Mail className="mb-3 size-8 text-ink-3" />
        <p className="text-ui font-medium text-ink">Aucun e-mail sélectionné</p>
        <p className="mt-1 text-ui text-ink-3">Choisissez un e-mail dans la liste, ou utilisez les flèches du clavier.</p>
      </div>
    );
  }

  const pending = m.analysis.status === "PENDING" || m.analysis.pending_jobs > 0;
  const failedOrInvalid = m.analysis.status === "FAILED" || m.analysis.status === "INVALID";
  const reviewConfirmed = m.corrections.review_required === false;
  const intents = m.requested_actions.map((a) => taxonomy?.intents[a] ?? a);
  const autoPriority = m.automatic.priority ? `${m.automatic.priority} ${priorityLabel(m.automatic.priority, taxonomy)}` : "non déterminée";
  const autoAction = m.automatic.action_required === null ? "inconnue" : m.automatic.action_required ? "oui" : "non";
  const autoCategory = m.automatic.primary_category_id ? categoryName(m.automatic.primary_category_id, taxonomy) : "non déterminée";

  return (
    <article className="flex min-h-0 flex-col bg-surface" aria-label="E-mail sélectionné">
      {props.leftView && (
        <div className="flex items-center gap-3 border-b border-accent/20 bg-accent-soft px-6 py-2 text-ui text-accent" role="status">
          <span className="flex-1">{`Après votre modification, cet e-mail ne figure plus dans « ${props.leftView} ».`}</span>
          <Button size="xs" variant="outline" onClick={props.onOpenNext}>Ouvrir l'e-mail suivant</Button>
          <Button size="xs" variant="ghost" onClick={props.onShowAll}>Voir dans Tous les e-mails</Button>
        </div>
      )}

      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="max-w-[920px]">
        {/* 1. Subject and sender */}
        <header className="px-6 pb-4 pt-5">
          <h2 className="text-title font-semibold text-ink">{m.subject}</h2>
          <div className="mt-1.5 flex flex-wrap items-baseline gap-x-2 text-ui">
            <span className="font-semibold text-ink">{m.sender_name ?? m.sender_email}</span>
            <span className="text-ink-3">{m.sender_email}</span>
            <span className="ml-auto text-meta text-ink-3 first-letter:uppercase">{formatLongDate(m.received_at)}</span>
          </div>
          {m.recipients?.length > 0 && (
            <p className="mt-0.5 text-meta text-ink-3">
              {(["to", "cc"] as const).map((kind) => {
                const list = m.recipients.filter((r) => r.kind === kind);
                return list.length ? <span key={kind} className="mr-3">{kind === "to" ? "À" : "Cc"} : {list.map((r) => r.name ?? r.email).join(", ")}</span> : null;
              })}
            </p>
          )}
        </header>

        {/* 2. Review or failure warning */}
        <div className="space-y-2 px-6">
          {m.source === "gmail" && (
            <div className="flex items-start gap-2 rounded-md border bg-canvas px-3 py-2.5 text-ui text-ink-2">
              <Mail className="mt-px size-4 shrink-0" />
              <div className="flex-1">
                <p><span className="font-semibold text-ink">E-mail réel importé de Gmail, en lecture seule.</span>{" "}
                  L'analyse automatique n'est pas activée pour les e-mails réels (prévue en M3) : classez-le manuellement si nécessaire.
                  MailFlow ne modifie jamais la boîte Gmail.</p>
                {m.body_truncated && <p className="mt-1 text-review">Le texte est tronqué dans MailFlow ; ouvrez Gmail pour le message complet.</p>}
              </div>
              {m.gmail_url && (
                <a href={m.gmail_url} target="_blank" rel="noopener noreferrer"
                  className="inline-flex h-7 shrink-0 items-center gap-1.5 rounded-md border bg-surface px-2.5 text-ui font-medium text-ink hover:bg-hover">
                  <ExternalLink className="size-3.5" />Ouvrir dans Gmail
                </a>
              )}
            </div>
          )}
          {m.analysis.status === "PENDING" && (
            <div className="flex items-center gap-2 rounded-md border bg-canvas px-3 py-2.5 text-ui text-ink-2">
              <Loader2 className="size-4 animate-spin" />Analyse automatique en cours. Vous pouvez déjà lire et trier cet e-mail.
            </div>
          )}
          {failedOrInvalid && (
            <div className="rounded-md border border-danger-line bg-danger-soft px-3 py-2.5 text-ui text-danger" role="alert">
              <div className="flex gap-2">
                <XCircle className="mt-px size-4 shrink-0" />
                <div className="flex-1">
                  <p className="font-semibold">
                    {m.analysis.status === "FAILED" ? "L'analyse automatique a échoué." : "L'analyse automatique a été rejetée : sa réponse n'était pas conforme."}
                  </p>
                  <p className="text-ink-2">L'e-mail reste disponible. Classez-le vous-même ou relancez l'analyse ; il reste dans « À vérifier » en attendant.</p>
                  <div className="mt-2 flex gap-2">
                    <Button size="xs" onClick={props.onCorrect} disabled={busy || !taxonomy}><Pencil />Classer manuellement</Button>
                    <Button size="xs" variant="outline" onClick={props.onReanalyse} disabled={busy || pending}><RefreshCw />Relancer l'analyse</Button>
                  </div>
                </div>
              </div>
            </div>
          )}
          {m.review.required && m.analysis.status === "ANALYSED" && (
            <div className="rounded-md border border-review-line bg-review-soft px-3 py-2.5 text-ui text-review" role="status">
              <div className="flex gap-2">
                <AlertTriangle className="mt-px size-4 shrink-0" />
                <div className="flex-1">
                  <p className="font-semibold">Vérification humaine nécessaire</p>
                  <ul className="mt-0.5 list-disc pl-4 text-ink-2">{m.review.reasons.map((r) => <li key={r.code}>{r.label}</li>)}</ul>
                  <div className="mt-2 flex gap-2">
                    <Button size="xs" onClick={props.onConfirmReview} disabled={busy}><ShieldCheck />Confirmer la vérification</Button>
                    <Button size="xs" variant="outline" onClick={props.onCorrect} disabled={busy || !taxonomy}><Pencil />Corriger la classification</Button>
                  </div>
                  <p className="mt-1.5 text-meta text-ink-3">Confirmer ne modifie ni la priorité ni les catégories.</p>
                </div>
              </div>
            </div>
          )}
          {reviewConfirmed && (
            <p className="flex items-center gap-1.5 text-meta text-human">
              <ShieldCheck className="size-3.5" />{`Vérification confirmée par ${provenance(m.history, "review_required") ?? "un opérateur"}.`}
            </p>
          )}
        </div>

        {/* 3. Summary and requested action */}
        <section className="mx-6 mt-4 rounded-md border bg-canvas px-4 py-3" aria-label="Synthèse">
          <div className="mb-1.5 flex flex-wrap items-center gap-2">
            {m.analysis.status === "ANALYSED" && <AutoTag>Analyse automatique</AutoTag>}
            {Object.keys(m.corrections).length > 0 && (
              <StatusTag tone="human" icon={UserCheck}>Valeurs corrigées par une personne</StatusTag>
            )}
            {m.analysis.status === "ANALYSED" && (
              <span className="text-meta text-ink-3">Résumé et classification proposés automatiquement, à vérifier</span>
            )}
          </div>
          {m.summary_fr ? (
            <p className="text-body text-ink">{m.summary_fr}</p>
          ) : (
            <p className="text-ui text-ink-3">Aucun résumé automatique disponible pour cet e-mail.</p>
          )}
          <dl className="mt-2 border-t pt-1.5">
            <Row label="Demande" source={<Source m={m} field="action_required" autoText={autoAction} />}>
              <span className="font-medium">
                {m.action_required === true ? "Action requise" : m.action_required === false ? "Aucune action requise" : "Action à confirmer"}
              </span>
              {intents.length > 0 && <span className="text-ink-2">{intents.join(", ")}</span>}
            </Row>
            <Row label="Priorité" source={<Source m={m} field="priority" autoText={autoPriority} />}>
              <Priority priority={m.priority} taxonomy={taxonomy} className="text-ui" />
              {!("priority" in m.corrections) && m.priority_detail?.basis?.length ? (
                <span className="text-ink-3">{m.priority_detail.basis.map((b) => PRIORITY_BASIS[b] ?? b).join(" ; ")}</span>
              ) : null}
            </Row>
            <Row label="Catégorie" source={<Source m={m} field="primary_category_id" autoText={autoCategory} />}>
              {m.primary_category_id ? <span className="font-medium">{categoryName(m.primary_category_id, taxonomy)}</span>
                : <span className="text-ink-3">Non déterminée</span>}
              {m.category_ids.filter((c) => c !== m.primary_category_id).map((c) => (
                <span key={c} className="text-ink-2">et {categoryName(c, taxonomy)}</span>
              ))}
            </Row>
          </dl>
        </section>

        {/* 4. Primary triage actions */}
        <div className="flex items-center gap-2 px-6 py-4">
          <div className="inline-flex rounded-md border border-line-strong bg-surface p-0.5" role="group" aria-label="Tri de l'e-mail">
            {TRIAGE.map((t) => {
              const active = m.triage_state === t.id;
              return (
                <button key={t.id} type="button" disabled={busy} aria-pressed={active}
                  onClick={() => !active && props.onTriage(t.id)}
                  title={`${t.label} (touche ${t.key})`}
                  className={cn("inline-flex h-8 items-center gap-1.5 rounded px-3 text-ui font-medium transition-colors disabled:opacity-60",
                    active ? "bg-accent text-white" : "text-ink-2 hover:bg-hover")}>
                  <t.icon className="size-4" />{t.label}
                  <kbd className={cn("ml-0.5", active && "border-white/40 bg-transparent text-white")}>{t.key}</kbd>
                </button>
              );
            })}
          </div>
          <div className="ml-auto flex gap-1.5">
            <Button size="sm" variant="outline" onClick={props.onCorrect} disabled={busy || !taxonomy}><Pencil />Corriger</Button>
            {m.source === "fixture" && <Button size="sm" variant="ghost" onClick={props.onReanalyse} disabled={busy || pending}
              title="Relancer l'analyse automatique ; vos corrections restent appliquées">
              <RefreshCw className={cn(pending && "animate-spin")} />{pending ? "Analyse en cours" : "Réanalyser"}
            </Button>}
          </div>
        </div>

        {/* 5. Original e-mail and attachment metadata */}
        <section className="border-t px-6 py-4" aria-label="Message d'origine">
          <h3 className="mb-2 text-ui font-semibold text-ink">Message d'origine</h3>
          <pre className="max-w-[72ch] whitespace-pre-wrap break-words font-sans text-body text-ink">{m.body_text}</pre>
          {m.quoted_history && (
            <details className="mt-3 max-w-[72ch]">
              <summary className="cursor-pointer select-none text-meta text-ink-3 hover:text-ink">Afficher l'historique cité</summary>
              <pre className="mt-2 whitespace-pre-wrap break-words border-l-2 pl-3 font-sans text-ui text-ink-3">{m.quoted_history}</pre>
            </details>
          )}
          {m.attachments.length > 0 && (
            <div className="mt-4">
              <h4 className="mb-1.5 text-meta font-medium text-ink-3">
                {m.attachments.length} pièce{m.attachments.length > 1 ? "s" : ""} jointe{m.attachments.length > 1 ? "s" : ""}, contenu non analysé
              </h4>
              <ul className="divide-y rounded-md border">
                {m.attachments.map((a) => (
                  <li key={a.filename} className="flex items-center gap-2.5 px-3 py-2">
                    <FileText className="size-4 shrink-0 text-ink-3" />
                    <span className="min-w-0 flex-1 truncate text-ui text-ink" title={a.filename}>{a.filename}</span>
                    <span className="tabular shrink-0 text-meta text-ink-3">{formatSize(a.size_bytes)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>

        {/* 6. Classification and evidence */}
        <Fold title="Classification et justificatifs" hint={`${m.evidence.length} citation${m.evidence.length > 1 ? "s" : ""}`}>
          <dl>
            <Row label="Catégories" source={<Source m={m} field="category_ids" />}>
              {m.category_ids.length === 0 ? <span className="text-ink-3">Aucune</span>
                : m.category_ids.map((c) => <span key={c}>{categoryName(c, taxonomy)}{c === m.primary_category_id ? " (principale)" : ""}</span>)}
            </Row>
            <Row label="Sous-catégories" source={<Source m={m} field="subcategory_ids" />}>
              {m.subcategory_ids.length === 0 ? <span className="text-ink-3">Aucune</span>
                : m.subcategory_ids.map((s) => <span key={s}>{subcategoryName(s, taxonomy)}</span>)}
            </Row>
          </dl>
          <h4 className="mb-2 mt-4 text-meta font-medium text-ink-3">Citations relevées par l'analyse automatique et contrôlées par MailFlow</h4>
          {m.evidence.length === 0 ? <p className="text-ui text-ink-3">Aucune citation.</p> : (
            <ul className="space-y-2">
              {m.evidence.map((e) => (
                <li key={e.id} className="border-l-2 pl-3">
                  <div className="flex flex-wrap items-center gap-x-3">
                    <span className="text-ui font-medium text-ink">{EVIDENCE_FIELD[e.field] ?? e.field}</span>
                    <EvidenceStatus field={e.field} verified={e.verified} source={e.source} fact={m.facts[FACT_OF_FIELD[e.field]]} />
                  </div>
                  {e.quote && <p className="mt-0.5 text-ui text-ink-2">« {e.quote} »</p>}
                </li>
              ))}
            </ul>
          )}
        </Fold>

        {/* 7. Analysis and correction history */}
        <Fold title="Analyse et historique" hint={`${m.history.length} événement${m.history.length > 1 ? "s" : ""}`}>
          <ol className="space-y-1.5">
            {m.history.map((h) => (
              <li key={h.id} className="grid grid-cols-[112px_minmax(0,1fr)] gap-3 text-ui">
                <span className="tabular text-meta leading-[18px] text-ink-3">{dateTime(h.created_at)}</span>
                <span className="text-ink">{describeEvent(h)} <span className="text-ink-3">par {actorLabel(h.actor)}</span></span>
              </li>
            ))}
          </ol>
          <details className="mt-4">
            <summary className="cursor-pointer select-none text-meta text-ink-3 hover:text-ink">Diagnostic technique de l'analyse</summary>
            <div className="mt-2 space-y-1 rounded-md border bg-canvas p-3 text-meta text-ink-2">
              <p>{m.runs.length} analyse{m.runs.length > 1 ? "s" : ""} conservée{m.runs.length > 1 ? "s" : ""} ; fournisseur : {m.analysis.provider ?? "aucun"} ; contrat : {m.analysis.record_version ?? "aucun"}.</p>
              {m.analysis.error_code && <p>Code d'erreur : <code className="font-mono">{m.analysis.error_code}</code></p>}
              {m.analysis.hard_violations.length > 0 && <p>Violations du contrat : <code className="font-mono">{m.analysis.hard_violations.join(", ")}</code></p>}
              {m.analysis.soft_findings.length > 0 && <p>Contrôles : <code className="font-mono">{m.analysis.soft_findings.join(", ")}</code></p>}
              {m.original_prediction != null && (
                <>
                  <p className="pt-1">Prédiction automatique d'origine, conservée sans modification :</p>
                  <pre className="max-h-64 overflow-auto rounded border bg-surface p-2 font-mono text-[11px] leading-relaxed">
                    {JSON.stringify(m.original_prediction, null, 2)}
                  </pre>
                </>
              )}
            </div>
          </details>
        </Fold>
        <div className="h-8" />
        </div>
      </div>
    </article>
  );
}
