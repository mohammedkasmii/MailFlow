import { AlertTriangle, Loader2, Paperclip, Sparkles, UserCheck, XCircle } from "lucide-react";
import type { AnalysisStatus, Priority, Taxonomy } from "@/lib/api";
import { PRIORITY_TONE, SHORT_CATEGORY } from "@/lib/labels";
import { cn } from "@/lib/utils";

export function priorityLabel(priority: Priority, taxonomy?: Taxonomy): string {
  return taxonomy?.priorities.find((p) => p.id === priority)?.label ?? priority;
}

/** Priority as a coloured dot + word: readable at a glance, quiet in a dense list. */
export function Priority({ priority, taxonomy, className }: { priority: Priority | null; taxonomy?: Taxonomy; className?: string }) {
  if (!priority) {
    return <span className={cn("inline-flex items-center gap-1.5 text-meta text-ink-3", className)}>
      <span className="size-2 rounded-full border border-ink-3" />Priorité à déterminer</span>;
  }
  const tone = PRIORITY_TONE[priority];
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-meta font-medium", tone.text, className)} title={`Priorité ${priority}`}>
      <span className={cn("size-2 rounded-full", tone.dot)} />
      {priorityLabel(priority, taxonomy)}
    </span>
  );
}

export function categoryName(id: string, taxonomy?: Taxonomy): string {
  return taxonomy?.categories.find((c) => c.id === id)?.name_fr ?? id;
}

export function subcategoryName(id: string, taxonomy?: Taxonomy): string {
  return taxonomy?.categories.flatMap((c) => c.subcategories).find((s) => s.id === id)?.name_fr ?? id;
}

export function CategoryTag({ id, taxonomy, strong }: { id: string; taxonomy?: Taxonomy; strong?: boolean }) {
  return (
    <span title={categoryName(id, taxonomy)}
      className={cn("inline-flex h-5 items-center rounded-sm px-1.5 text-meta",
        strong ? "bg-hover font-medium text-ink-2" : "text-ink-3 ring-1 ring-inset ring-line")}>
      {SHORT_CATEGORY[id] ?? categoryName(id, taxonomy)}
    </span>
  );
}

export function StatusTag({ tone, icon: Icon, children, title }: {
  tone: "review" | "danger" | "human" | "neutral" | "auto"; icon: typeof AlertTriangle; children: React.ReactNode; title?: string;
}) {
  const styles = {
    review: "bg-review-soft text-review ring-review-line",
    danger: "bg-danger-soft text-danger ring-danger-line",
    human: "bg-human-soft text-human ring-human-line",
    neutral: "bg-hover text-ink-2 ring-line",
    auto: "bg-accent-soft text-accent ring-transparent",
  }[tone];
  return (
    <span title={title} className={cn("inline-flex h-5 items-center gap-1 rounded-sm px-1.5 text-meta font-medium ring-1 ring-inset [&_svg]:size-3", styles)}>
      <Icon />{children}
    </span>
  );
}

export function AnalysisTag({ status }: { status: AnalysisStatus }) {
  if (status === "PENDING") return <StatusTag tone="neutral" icon={Loader2}>Analyse en cours</StatusTag>;
  if (status === "FAILED") return <StatusTag tone="danger" icon={XCircle}>Analyse échouée</StatusTag>;
  if (status === "INVALID") return <StatusTag tone="danger" icon={XCircle}>Analyse rejetée</StatusTag>;
  if (status === "NOT_ANALYSED") return <StatusTag tone="neutral" icon={Sparkles} title="E-mail réel : analyse automatique non activée (M3)">Non analysé</StatusTag>;
  return null;
}

export const ReviewTag = () => <StatusTag tone="review" icon={AlertTriangle}>À vérifier</StatusTag>;
export const CorrectedTag = () => (
  <StatusTag tone="human" icon={UserCheck} title="Au moins une valeur a été corrigée par une personne">Corrigé</StatusTag>
);
export const AutoTag = ({ children = "Automatique" }: { children?: React.ReactNode }) => (
  <StatusTag tone="auto" icon={Sparkles} title="Produit par l'analyse automatique (fournisseur simulé en M1), à vérifier">{children}</StatusTag>
);

export function AttachmentCount({ count }: { count: number }) {
  if (!count) return null;
  return (
    <span className="inline-flex items-center gap-0.5 text-meta text-ink-3" title={`${count} pièce${count > 1 ? "s" : ""} jointe${count > 1 ? "s" : ""}`}>
      <Paperclip className="size-3.5" />{count}
    </span>
  );
}
