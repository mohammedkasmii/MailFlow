import type { HistoryEvent, Priority } from "./api";

/** Short French labels for list chips; the full taxonomy name is shown on hover and in the detail panel. */
export const SHORT_CATEGORY: Record<string, string> = {
  CAT_MISSION_EXPERTISE: "Mission d'expertise",
  CAT_DOCS_BASE: "Documents de base",
  CAT_DEVIS: "Devis",
  CAT_FACTURE: "Facture",
  CAT_FORFAIT_QUITTANCE: "Forfait, quittance",
  CAT_CONTRADICTOIRE_ARBITRAGE: "Contradictoire",
  CAT_RAPPORT_PUBLICATION: "Rapport, publication",
  CAT_RECTIFICATION_GARANTIE: "Rectification",
  CAT_RECLAMATION_ESCALADE: "Réclamation",
  CAT_RELANCE_SUIVI: "Relance",
  CAT_REPORTING_PILOTAGE: "Reporting",
  CAT_COMPTA_HONORAIRES: "Comptabilité",
  CAT_INCIDENT_MESSAGERIE: "Incident de messagerie",
  CAT_A_QUALIFIER: "À qualifier",
  CAT_JUDICIAIRE: "Judiciaire",
  CAT_REFORME_ECONOMIQUE: "Réforme, épave",
  CAT_AUTO_SYSTEME: "Message automatique",
  CAT_INFO_SUIVI: "Information",
  CAT_ADMIN_INTERNE: "Interne",
};

export const PRIORITY_TONE: Record<Priority, { dot: string; text: string; soft: string; bar: string }> = {
  P1: { dot: "bg-p1", text: "text-p1", soft: "bg-p1-soft", bar: "bg-p1" },
  P2: { dot: "bg-p2", text: "text-p2", soft: "bg-p2-soft", bar: "bg-p2" },
  P3: { dot: "bg-p3", text: "text-p3", soft: "bg-p3-soft", bar: "bg-transparent" },
  P4: { dot: "bg-p4", text: "text-p4", soft: "bg-p4-soft", bar: "bg-transparent" },
};

export const PRIORITY_BASIS: Record<string, string> = {
  "supported:deadline_today_or_past": "échéance aujourd'hui ou dépassée, citée dans le message",
  "supported:vehicle_immobilised": "véhicule immobilisé, cité dans le message",
  "supported:complaint_or_escalation": "réclamation ou escalade, citée dans le message",
  action_required_without_verified_p1_signal: "action requise, sans signal d'urgence vérifié",
  action_unknown: "action à confirmer",
  "no_action_but_review_or_unverified_signal (never P4)": "aucune action, mais une vérification est nécessaire",
  no_action_no_review: "information sans action",
  "contract_invalid: no automatic priority, routed to review": "analyse invalide, aucune priorité automatique",
};

export const EVIDENCE_FIELD: Record<string, string> = {
  request: "Demande",
  deadline: "Échéance",
  vehicle_immobilised: "Véhicule immobilisé",
  complaint_or_escalation: "Réclamation ou escalade",
  is_reminder: "Relance",
};

export const FIELD_LABEL: Record<string, string> = {
  primary_category_id: "catégorie principale",
  category_ids: "catégories",
  subcategory_ids: "sous-catégories",
  priority: "priorité",
  action_required: "action requise",
  review_required: "vérification",
};

/** Plain-French description of an audit event (never shows raw codes to the operator). */
export function describeEvent(e: HistoryEvent): string {
  const d = e.details as Record<string, unknown>;
  switch (e.action) {
    case "INGESTED": return "E-mail reçu dans MailFlow";
    case "CLASSIFICATION_STORED":
      return d.status === "VALID" ? "Analyse automatique enregistrée" : "Analyse automatique rejetée (réponse non conforme)";
    case "ANALYSIS_RETRY_SCHEDULED": return "Analyse automatique interrompue, nouvel essai programmé";
    case "ANALYSIS_FAILED": return "Analyse automatique abandonnée après plusieurs essais";
    case "REANALYSIS_REQUESTED": return "Nouvelle analyse automatique demandée";
    case "TRIAGE": return `Tri : ${String(d.libelle ?? d.apres ?? "")}`;
    case "CORRECTION": {
      const set = (d.set as string[] | undefined) ?? [];
      const reverted = (d.reverted as string[] | undefined) ?? [];
      const changes = (d.changes as Record<string, { apres: unknown }> | undefined) ?? {};
      if (set.length === 1 && set[0] === "review_required" && changes.review_required?.apres === false) {
        return "Vérification humaine confirmée";
      }
      if (reverted.length && !set.length) return `Valeurs automatiques rétablies : ${reverted.map((k) => FIELD_LABEL[k] ?? k).join(", ")}`;
      return `Correction manuelle : ${set.map((k) => FIELD_LABEL[k] ?? k).join(", ")}`;
    }
    default: return e.action;
  }
}

export function actorLabel(actor: string): string {
  return actor.startsWith("system:") ? "MailFlow" : actor;
}
