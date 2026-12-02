import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Mail, RefreshCw, Unplug } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, explain, type GmailStatus } from "@/lib/api";
import { cn } from "@/lib/utils";

const when = (iso: string | null) =>
  iso ? new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(iso)) : null;

function describe(s: GmailStatus): { tone: string; text: string } {
  if (!s.enabled) return { tone: "text-ink-3", text: "Connexion Gmail désactivée (données fictives uniquement)." };
  if (s.connected && s.last_error) return { tone: "text-review", text: s.last_error };
  if (s.connected) return { tone: "text-human", text: `Connectée en lecture seule : ${s.mailbox}` };
  if (s.status === "REVOKED" || s.status === "ERROR") return { tone: "text-danger", text: s.last_error ?? "Connexion interrompue." };
  return { tone: "text-ink-2", text: `Non connectée. Boîte attendue : ${s.expected_mailbox ?? "non configurée"}.` };
}

/** Read-only Gmail connection status and administrator actions (connect, synchronise, disconnect). */
export function GmailPanel({ onNotice }: { onNotice: (text: string) => void }) {
  const qc = useQueryClient();
  const status = useQuery({
    queryKey: ["gmail"], queryFn: api.gmailStatus,
    refetchInterval: (q) => (q.state.data?.sync_in_progress ? 2000 : 15000),
  });
  const refresh = (s: GmailStatus) => {
    qc.setQueryData(["gmail"], s);
    qc.invalidateQueries({ queryKey: ["messages"] });
    qc.invalidateQueries({ queryKey: ["views"] });
  };
  const fail = (e: unknown) => onNotice(explain(e).message);
  const connect = useMutation({ mutationFn: api.gmailConnect, onSuccess: (r) => window.location.assign(r.authorization_url), onError: fail });
  const sync = useMutation({ mutationFn: api.gmailSync, onSuccess: (s) => { refresh(s); onNotice("Synchronisation Gmail demandée."); }, onError: fail });
  const disconnect = useMutation({
    mutationFn: api.gmailDisconnect,
    onSuccess: (s) => { refresh(s); onNotice(s.revoked_at_google ? "Boîte Gmail déconnectée et autorisation révoquée chez Google." : "Boîte Gmail déconnectée. Vérifiez la révocation dans le compte Google."); },
    onError: fail,
  });

  const s = status.data;
  if (!s) return null;
  const d = describe(s);
  const busy = connect.isPending || sync.isPending || disconnect.isPending;
  return (
    <section className="border-t px-3 py-3" aria-label="Boîte Gmail">
      <div className="mb-1 flex items-center gap-2 px-1 text-meta font-medium text-ink-2">
        <Mail className="size-3.5" />Boîte Gmail
        {s.sync_in_progress && <Loader2 className="size-3.5 animate-spin text-ink-3" aria-label="Synchronisation en cours" />}
      </div>
      <p className={cn("px-1 text-meta", d.tone)}>{d.text}</p>
      {s.connected && (
        <p className="px-1 text-meta text-ink-3">
          {s.last_success_at ? `Dernière synchronisation réussie : ${when(s.last_success_at)}.` : "Aucune synchronisation encore."}
          {" "}{s.messages_imported} e-mail{s.messages_imported > 1 ? "s" : ""} importé{s.messages_imported > 1 ? "s" : ""}.
        </p>
      )}
      {s.can_manage && (
        <div className="mt-2 flex flex-wrap gap-1.5 px-1">
          {!s.connected && (
            <Button size="xs" onClick={() => connect.mutate()} disabled={busy}
              title={`Ouvre la page d'autorisation Google (lecture seule) pour ${s.expected_mailbox}`}>
              <Mail />Connecter Gmail
            </Button>
          )}
          {s.connected && (
            <>
              <Button size="xs" variant="outline" onClick={() => sync.mutate()} disabled={busy || s.sync_in_progress}
                title={s.initial_sync_done ? `Nouveaux e-mails seulement (${s.limits.per_run} au plus)` : `Import initial limité à ${s.limits.initial} e-mails`}>
                <RefreshCw className={cn(s.sync_in_progress && "animate-spin")} />Synchroniser
              </Button>
              <Button size="xs" variant="ghost" disabled={busy}
                onClick={() => window.confirm("Déconnecter la boîte Gmail et révoquer l'autorisation ? Les e-mails déjà importés restent consultables.") && disconnect.mutate()}>
                <Unplug />Déconnecter
              </Button>
            </>
          )}
        </div>
      )}
    </section>
  );
}
