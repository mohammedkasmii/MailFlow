export type Priority = "P1" | "P2" | "P3" | "P4";
export type TriageState = "A_TRAITER" | "REPORTE" | "TRIE";
export type AnalysisStatus = "PENDING" | "ANALYSED" | "INVALID" | "FAILED" | "NOT_ANALYSED";

export interface ViewCounter { id: string; label: string; a_traiter: number; total: number }

export interface MessageSummary {
  id: number; external_id: string; received_at: string; sender_name: string | null; sender_email: string;
  subject: string; snippet: string; summary_fr: string | null; triage_state: TriageState;
  analysis_status: AnalysisStatus; version: number; priority: Priority | null; primary_category_id: string | null;
  category_ids: string[]; subcategory_ids: string[]; action_required: boolean | null; review_required: boolean;
  is_reminder: boolean; attachment_count: number; corrected: boolean;
  source: "fixture" | "gmail"; gmail_url: string | null;
}

export interface Evidence { id: string; field: string; source: string; verified: boolean; quote?: string }
export interface Fact { predicted: boolean | null; quote_status: string; support?: string; confirmed: boolean | null }
export interface CorrectableValues {
  primary_category_id: string | null; category_ids: string[]; subcategory_ids: string[]; priority: Priority | null;
  action_required: boolean | null; review_required: boolean;
}
export interface HistoryEvent { id: number; actor: string; action: string; details: Record<string, unknown>; created_at: string }

export interface MessageDetail extends MessageSummary {
  body_text: string; quoted_history: string; thread_id: string | null; body_truncated: boolean;
  recipients: { kind: "to" | "cc"; name: string | null; email: string }[];
  attachments: { filename: string; mime_type: string | null; size_bytes: number | null; document_type_candidate?: string }[];
  analysis: {
    status: AnalysisStatus; pending_jobs: number; run_id: number | null; run_status: string | null;
    provider: string | null; created_at: string | null; hard_violations: string[]; soft_findings: string[];
    error_code: string | null; record_version: string | null;
  };
  evidence: Evidence[];
  facts: Record<string, Fact>;
  priority_detail: { level: Priority | null; basis: string[] } | null;
  requested_actions: string[];
  review: { required: boolean; reasons: { code: string; label: string }[] };
  automatic: CorrectableValues;
  original_prediction: unknown;
  corrections: Partial<CorrectableValues>;
  runs: { id: number; status: string; created_at: string; error_code: string | null; priority: Priority | null }[];
  history: HistoryEvent[];
}

export interface Taxonomy {
  version: string | null;
  categories: { id: string; name_fr: string; kind: string; subcategories: { id: string; name_fr: string }[] }[];
  priorities: { id: Priority; label: string }[];
  triage_states: { id: TriageState; label: string }[];
  review_reasons: Record<string, string>;
  intents: Record<string, string>;
  terminology_note: string;
}

export interface GmailStatus {
  enabled: boolean; can_manage: boolean; expected_mailbox: string | null; public_origin: string; connected: boolean;
  status: "NOT_CONNECTED" | "CONNECTED" | "REVOKED" | "DISCONNECTED" | "ERROR"; mailbox: string | null;
  connected_at: string | null; last_sync_started_at: string | null; last_success_at: string | null;
  last_error_code: string | null; last_error: string | null; messages_imported: number; initial_sync_done: boolean;
  sync_in_progress: boolean; limits: { initial: number; per_run: number; label: string };
}

export interface Me { user: string; environment: string; fictional_data_only: boolean; provider: string }

/** An error the operator can understand (``message``), with the technical diagnostic kept separately. */
export class ApiError extends Error {
  constructor(public status: number, message: string, public technical: string) {
    super(message);
  }
}

const STATUS_MESSAGE: Record<number, string> = {
  401: "Accès refusé : l'authentification de développement n'est active qu'en environnement de développement.",
  404: "Cet élément n'existe plus.",
  409: "Cet e-mail a été modifié entre-temps. La version à jour est affichée ; vérifiez-la puis recommencez.",
  422: "La modification n'est pas valide.",
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const method = init?.method ?? "GET";
  let response: Response;
  try {
    response = await fetch(path, { ...init, headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) } });
  } catch (error) {
    throw new ApiError(0, "Le serveur MailFlow ne répond pas. Vérifiez que l'application est démarrée, puis réessayez.",
      `${method} ${path} : ${error instanceof Error ? error.message : String(error)}`);
  }
  if (!response.ok) {
    let detail: string | undefined;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* not JSON */
    }
    const message = response.status === 422 && detail ? detail
      : STATUS_MESSAGE[response.status] ?? (response.status >= 500
        ? "Le serveur a rencontré une erreur. Réessayez ; si le problème persiste, signalez-le avec les détails techniques."
        : "La demande n'a pas abouti.");
    throw new ApiError(response.status, message, `${method} ${path} → HTTP ${response.status}${detail ? ` : ${detail}` : ""}`);
  }
  return response.json() as Promise<T>;
}

export function explain(error: unknown): { message: string; technical: string | null } {
  if (error instanceof ApiError) return { message: error.message, technical: error.technical };
  return { message: "Une erreur inattendue est survenue.", technical: error instanceof Error ? error.message : String(error) };
}

export const api = {
  me: () => request<Me>("/api/me"),
  taxonomy: () => request<Taxonomy>("/api/taxonomy"),
  views: () => request<ViewCounter[]>("/api/views"),
  messages: (params: { view: string; q?: string; state?: string }) => {
    const search = new URLSearchParams({ view: params.view });
    if (params.q) search.set("q", params.q);
    if (params.state) search.set("state", params.state);
    return request<{ items: MessageSummary[] }>(`/api/messages?${search}`);
  },
  message: (id: number) => request<MessageDetail>(`/api/messages/${id}`),
  correct: (id: number, body: { version: number; set?: Partial<CorrectableValues>; revert?: string[] }) =>
    request<MessageDetail>(`/api/messages/${id}/classification`, { method: "PATCH", body: JSON.stringify(body) }),
  triage: (id: number, body: { version: number; state: TriageState }) =>
    request<MessageDetail>(`/api/messages/${id}/triage`, { method: "POST", body: JSON.stringify(body) }),
  reanalyse: (id: number) => request<MessageDetail>(`/api/messages/${id}/reanalyse`, { method: "POST" }),
  gmailStatus: () => request<GmailStatus>("/api/gmail/status"),
  gmailConnect: () => request<{ authorization_url: string }>("/api/gmail/connect", { method: "POST" }),
  gmailSync: () => request<GmailStatus>("/api/gmail/sync", { method: "POST" }),
  gmailDisconnect: () => request<GmailStatus & { revoked_at_google: boolean }>("/api/gmail/disconnect", { method: "POST" }),
};

/** French explanation of the OAuth result codes returned on /?gmail=error&code=... */
export const GMAIL_RESULT: Record<string, string> = {
  STATE_INVALID: "La demande d'autorisation n'est pas valide ou a été terminée dans un autre navigateur. Recommencez depuis MailFlow.",
  STATE_EXPIRED: "La demande d'autorisation a expiré. Recommencez depuis MailFlow.",
  STATE_REUSED: "Cette autorisation a déjà été utilisée. Recommencez depuis MailFlow.",
  ACCESS_DENIED: "L'autorisation a été refusée dans Google. Aucune donnée n'a été lue.",
  AUTHORIZATION_ERROR: "Google a renvoyé une erreur d'autorisation. Recommencez.",
  CODE_MISSING: "La réponse de Google est incomplète. Recommencez.",
  CODE_EXCHANGE_FAILED: "L'échange avec Google a échoué : vérifiez l'identifiant client, le secret et l'adresse de redirection.",
  SCOPE_MISMATCH: "Google a accordé d'autres autorisations que la lecture seule demandée. Connexion refusée.",
  NO_REFRESH_TOKEN: "Google n'a pas fourni d'autorisation durable. Recommencez la connexion.",
  PROFILE_FAILED: "L'identité de la boîte Gmail n'a pas pu être vérifiée. Connexion annulée.",
  MAILBOX_MISMATCH: "Le compte Google utilisé n'est pas la boîte attendue. Connexion refusée et autorisation révoquée.",
  GMAIL_DISABLED: "La connexion Gmail est désactivée dans la configuration.",
  NOT_ALLOWED: "Seul un administrateur MailFlow peut connecter la boîte Gmail.",
};
