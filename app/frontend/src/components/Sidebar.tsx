import { AlertTriangle, Bell, FileSignature, FileText, Flame, Inbox, Mail, Scale, type LucideIcon } from "lucide-react";
import type { ViewCounter } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Skeleton } from "@/components/ui/skeleton";

const ICONS: Record<string, LucideIcon> = {
  a_traiter: Inbox, urgents: Flame, devis: FileText, arrets_valeur: Scale, accords_irrevocables: FileSignature,
  relances: Bell, a_verifier: AlertTriangle, tous: Mail,
};
const GROUPS: { title: string | null; ids: string[] }[] = [
  { title: null, ids: ["a_traiter", "urgents"] },
  { title: "Vues métier", ids: ["devis", "arrets_valeur", "accords_irrevocables", "relances"] },
  { title: "Contrôle", ids: ["a_verifier", "tous"] },
];

function Counter({ view, active }: { view: ViewCounter; active: boolean }) {
  if (view.a_traiter === 0) return null;
  const tone = view.id === "urgents" ? "bg-p1 text-white"
    : view.id === "a_verifier" ? "bg-review-soft text-review"
      : active ? "bg-accent text-white" : "text-ink-3";
  return <span className={cn("tabular min-w-5 rounded px-1.5 text-center text-meta font-semibold", tone)}>{view.a_traiter}</span>;
}

export function Sidebar({ views, loading, current, onSelect, footer }: {
  views: ViewCounter[] | undefined; loading: boolean; current: string; onSelect: (id: string) => void;
  footer?: React.ReactNode;
}) {
  const byId = new Map(views?.map((v) => [v.id, v]));
  return (
    <nav className="flex min-h-0 flex-col border-r bg-canvas" aria-label="Vues de la boîte de réception">
      <div className="min-h-0 flex-1 overflow-y-auto px-2 py-2">
        {loading && !views
          ? Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} className="mx-1 my-2 h-6" />)
          : GROUPS.map((group, gi) => (
            <div key={gi} className={cn(gi > 0 && "mt-4")}>
              {group.title && <div className="px-2.5 pb-1 text-meta font-medium text-ink-3">{group.title}</div>}
              <ul>
                {group.ids.map((id) => {
                  const view = byId.get(id);
                  if (!view) return null;
                  const Icon = ICONS[id] ?? Mail;
                  const active = id === current;
                  return (
                    <li key={id}>
                      <button
                        type="button"
                        onClick={() => onSelect(id)}
                        aria-current={active ? "page" : undefined}
                        title={`${view.a_traiter} à traiter, ${view.total} au total`}
                        className={cn(
                          "flex h-8 w-full items-center gap-2.5 rounded-md px-2.5 text-left text-ui transition-colors",
                          active ? "bg-selected font-semibold text-accent" : "text-ink-2 hover:bg-hover hover:text-ink",
                        )}
                      >
                        <Icon className={cn("size-4 shrink-0", active ? "text-accent" : "text-ink-3",
                          id === "urgents" && !active && "text-p1")} />
                        <span className="flex-1 truncate">{view.label}</span>
                        <Counter view={view} active={active} />
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
      </div>
      {footer}
      <p className="border-t px-4 py-2.5 text-meta text-ink-3">
        Les compteurs indiquent les e-mails à traiter.
      </p>
    </nav>
  );
}
