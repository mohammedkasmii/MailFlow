# Phase 4.4 Step 1 — Workspace Studio capability discovery guide

**Date:** 1 December 2026 · **Status:** research and manual checklist only. No workflow was created, activated or modified; no package was uploaded; no inference was run; no agency credentials were used. The documentation was read on 1 December 2026; most Google Help pages show no update date, and the dates shown are given where available. Google states that Studio limits "are subject to change".

## Bottom line

The official documentation answers most questions already, and it points **against** the current Studio path for real mail.

1. **Backend invocation exists, but it is not a simple incoming webhook.** An external backend can start a flow only through a **custom starter**. That means a developer-built Workspace add-on and the Workspace Studio API, authorized with the `workspace.studio.trigger` scope. Google describes three authentication routes:
   - a stored **user** OAuth refresh token for HTTP add-ons;
   - automatically managed OAuth for Apps Script add-ons;
   - a **service account**, mentioned as a production option without enough detail to approve it here.

   The "Send a webhook" step is **outbound** only.
2. **Gemini's data sources by default include Gmail.** By default, an Ask Gemini step may use "all content that you can access in Google Workspace", **including Gmail**, plus the web.
   - **"Web only"** is documented to prevent access to Workspace data, but it would also remove access to the approved Drive knowledge.
   - The skills documentation lists source choices for **Ask Gemini with skills**, including specific Drive sources, but does not establish how that exact step behaves in this tenant.
   - **The decisive question:** can the Ask Gemini with skills step keep **approved Drive knowledge** available while **Gmail (raw mailbox content)** is unavailable?
3. **Gemini's actual input is not documented as observable.**
   - The Activity tab shows runs, status and the steps of a run.
   - Admin audit logs record step metadata only (step name, duration, run ID), not inputs or prompts.
   - Under the Phase 4.4 evidence standard, the input-boundary test would therefore be **inconclusive** unless your tenant shows step inputs.
4. **No structured output.** The Ask Gemini step's response format is "Text" or "List"; no JSON schema is documented, so `OUTPUT_SCHEMA.json` cannot be enforced by Studio.

**Recommendation.**

- **Do the short manual check below** (about 30–45 minutes, view-only), in this order:
  1. the Ask Gemini with skills sources;
  2. the run detail;
  3. custom starters, only if the first two are promising.

  A view-only check can show whether the controls appear to exist; it cannot prove the input boundary. That proof needs a separately authorized fictional test.
- **If it confirms what the documentation says, recommend direct Gemini integration.** In that design MailFlow builds, screens, sends and logs the exact model input itself, with schema-constrained JSON output (ADR-004).
- **Do not build a custom add-on only to keep Studio.** That would be a complex workaround, and it would still leave the input boundary unobservable.

## Capability matrix

Classification:
- **Documented** — official Google documentation says so.
- **Observed** — seen in the agency tenant during the 30/11/2026 proof of concept.
- **Unverified** — neither documented nor observed.
- **Unsupported** — documentation says it is not available, or offers only something else.

| # | Capability | Classification | Evidence | Implication for MailFlow |
|---|---|---|---|---|
| 1 | Incoming webhook **trigger** (an HTTP URL that starts a flow) | **Unsupported as a built-in starter.** "Send a webhook" is an outbound step. Custom starters can be fired by an external service (**Documented**) | [Sept 2026 update](https://workspaceupdates.googleblog.com/2026/09/automate-workflows-with-custom-starters-and-steps-third-party-integrations-and-webhooks-in-Workspace-Studio.html) (17 Sept 2026); [Build a starter](https://developers.google.com/workspace/add-ons/studio/build-a-starter); [Extend Workspace Studio](https://developers.google.com/workspace/add-ons/studio) ("Steps can't start a flow") | No simple webhook entry point. Backend invocation means building and operating an add-on |
| 2 | External backend (FastAPI) invokes a flow | **Documented** via a custom starter and `triggers.fire`; **Unverified** in the tenant (custom starters are off by default and need an admin setting) | [triggers.fire](https://developers.google.com/workspace/add-ons/studio/reference/rest/v1/triggers/fire); [Build a starter](https://developers.google.com/workspace/add-ons/studio/build-a-starter); quotas: 1,000 starter requests per minute per project and 100 per minute per user | Feasible only after an add-on, a Cloud project, OAuth consent and admin enablement |
| 3 | Business Standard supports Studio and these features | Studio in Business Standard: **Documented** (availability list includes Business Starter, Standard, Plus). Webhook **URL allowlist**: **Unsupported** on Business Standard (Business Plus and higher only). Custom starters/steps: no edition restriction stated, **off by default** | [Sept 2026 update](https://workspaceupdates.googleblog.com/2026/09/automate-workflows-with-custom-starters-and-steps-third-party-integrations-and-webhooks-in-Workspace-Studio.html) | Studio itself is licensed. Outbound webhook destinations cannot be restricted by allowlist on this edition |
| 4 | Authentication of incoming invocation | **Documented**: OAuth 2.0 with scope `https://www.googleapis.com/auth/workspace.studio.trigger`. Routes: HTTP add-ons store a **user** refresh token; Apps Script add-ons use automatically managed OAuth; a **service account** is mentioned as a production option without enough detail to approve it (**Unverified**). No shared-secret or signature mechanism is described | [Build a starter](https://developers.google.com/workspace/add-ons/studio/build-a-starter); [triggers.fire](https://developers.google.com/workspace/add-ons/studio/reference/rest/v1/triggers/fire) | Whatever the route, MailFlow (or the add-on) would hold a credential able to fire flows: a new secret to protect and rotate |
| 5 | Backend supplies the **entire** sanitized email payload | **Documented** in shape: `outputs` is a map of typed values (string, boolean, integer, timestamp, e-mail address, resource references). **Unverified**: size limits per value or request (none stated) | [triggers.fire](https://developers.google.com/workspace/add-ons/studio/reference/rest/v1/triggers/fire); [Output variables](https://developers.google.com/workspace/add-ons/studio/output-variables) | Plausible for subject, body, quoted history and attachment names as strings; long bodies untested |
| 6 | Gemini uses the supplied payload and approved Drive knowledge, with **no raw mailbox access** | **Unverified for the exact MailFlow step.** Default: "all content that you can access in Google Workspace and connectors", including Gmail. **"Web only" is documented** to prevent access to Workspace data, but it also removes the approved Drive knowledge. The skills documentation lists source choices for **Ask Gemini with skills**, including specific Drive sources; no page establishes that this step keeps Drive while excluding Gmail in this tenant | [Tips to use AI steps](https://support.google.com/workspace-studio/answer/16431105?hl=en); [How skills work](https://support.google.com/workspace-studio/answer/17307546?hl=en) | The decisive question. It must be shown on the actual Ask Gemini with skills step, then proven in a boundary test |
| 7 | Actual Gemini step input is inspectable | **Unverified; not documented.** Activity shows runs, start time, status and steps; custom starters can add a user-facing `log` text. Admin audit events record step name, app, type, run length, run ID and flow ID, with no content | [Navigate the interface](https://support.google.com/workspace-studio/answer/16447677); [Activity logs](https://developers.google.com/workspace/add-ons/studio/activity-logs); [Admin log events](https://knowledge.workspace.google.com/admin/reports/workspace-studio-log-events) (updated 16 Nov 2026) | Without it, the Phase 4.4 boundary test cannot pass; it would be inconclusive |
| 8 | Approved Drive knowledge files used without mailbox access | **Partly documented.** Skills hold reusable instructions; reference files cannot be attached, only Drive links pasted. Skill source settings list Drive and Web (checked by default) and Gmail, Chat, Calendar. Excluding Gmail while keeping Drive: **Unverified**. File formats and size limits: not stated | [How skills work](https://support.google.com/workspace-studio/answer/17307546?hl=en); [Gems → skills](https://support.google.com/workspace-studio/answer/18336943?hl=en) (skills rolling out from 5 Oct 2026; "Ask a Gem" flows stop in March 2027) | The package would be Drive files linked from a skill; ingestion and refresh behaviour remain step-5 questions |
| 9 | Structured JSON output | **Unsupported as documented.** Ask Gemini response format "Text" or "List"; the Extract step pulls details but defines no schema | [Tips to use AI steps](https://support.google.com/workspace-studio/answer/16431105?hl=en) | `OUTPUT_SCHEMA.json` could only be requested in the prompt, then validated by MailFlow afterwards |
| 10 | Execution limits (two different limits) | **Documented, as two separate limits.** (a) **Studio execution limits**: 25 flows per user; at most 25 active Gmail-started flows; up to 100 steps per flow (a secondary source says 20); a daily run limit with **no published number** that "resets every 24 hours". (b) **Workspace AI usage limits**: Studio usage counts toward plan-based AI limits ("Promotional access" for Studio); these daily limits reset at **12 AM PT**. They are not established to be the same counter | [Studio limits](https://support.google.com/workspace-studio/answer/16765942?hl=en); [AI usage limits](https://knowledge.workspace.google.com/admin/generative-ai/workspace-with-gemini/about-ai-usage-limits) (updated 10 Nov 2026) | An unpublished run cap plus a separate AI quota are a reliability risk for a mailbox-wide triage service |
| 11 | Admin controls and licensing | **Documented**: Studio service status per OU or group. Custom steps, integration and webhook settings are off by default under Apps > Google Workspace > Workspace Studio. Approvals are under the same path; Marketplace allowlist for connectors and custom steps. Data retention for Studio logs: **Unverified** | [Admin set-up guide](https://knowledge.workspace.google.com/admin/studio/get-started-workspace-studio-set-up-guide-for-admins) (updated 10 Nov 2026); [Sept 2026 update](https://workspaceupdates.googleblog.com/2026/09/automate-workflows-with-custom-starters-and-steps-third-party-integrations-and-webhooks-in-Workspace-Studio.html) | Enabling custom starters is an admin decision with security review |
| 12 | Gmail starter → Gemini → Sheets | **Observed** (30/11/2026 PoC, 4/5 classified, 1/5 blocked by Studio's protection) | `benchmarks/reports/workspace-studio-20261130/` | Confirms the raw-mail path; this is the path that cannot be used for real mail |
| 13 | Outbound webhook delivery | **Unverified** (not exercised on 30/11; admin setting pending, Q-40) | Studio PoC report | Only relevant for returning results |

## Manual checklist (view-only, in the agency tenant)

**Rules for this checklist.**
- Do not create, save, turn on or change any flow, skill or setting. If an editor opens, use **Cancel / close without saving**.
- Do not run a test. Do not upload files.
- In screenshots, hide e-mail addresses and any personal data; the 30/11 test runs used fictional content only.
- Name each screenshot `S1-…`, `S2-…` and keep them **outside** the repository until reviewed.

**Order (per the Codex closure review).**

1. **First**, steps 6 and 8: the actual **Ask Gemini with skills** step and its skill sources. Can approved Drive sources stay available while Gmail is excluded? Do not infer this from a different Ask Gemini step.
2. **Then**, step 7: the fully expanded actual Gemini-bound input of an existing fictional run. A prompt template or a step status alone is not enough.
3. **Only if both are promising**, steps 2–5: custom-starter availability, admin settings and the available authentication route, without changing anything.

Steps 1, 9 and 10 can be done at any time.

| Step | Where | What to check | Evidence to collect |
|---|---|---|---|
| 1 | Admin console → Billing → Subscriptions | Edition, and any Gemini or AI add-on | Screenshot of the subscription name (hide payment details) — `S1-edition` |
| 2 | Admin console → Apps → Google Workspace → Workspace Studio | Service status per organizational unit or group | Screenshot of the service-status page — `S2-service-status` |
| 3 | Same page: **Custom steps settings**, **Integration settings**, **Webhook settings**, **Approvals** | Whether custom starters/steps are allowed (expected OFF), whether webhooks are allowed, the approval rules for sensitive steps, and whether a webhook URL allowlist is offered | One screenshot per setting page — `S3a`…`S3d`. **Do not change anything** |
| 4 | Admin console → Apps → Google Workspace Marketplace allowlist | Whether any Studio add-on (custom starter or step) is installed or allowed | Screenshot of the list — `S4-marketplace` |
| 5 | Studio (studio.workspace.google.com) → open the existing 30/11 test flow (W2) **in view mode** → click the starter | Which starters are listed: Gmail, schedule, manual, forms/sheets/chat events, any "custom" or third-party starter, any incoming-webhook starter. Close without saving | Screenshot of the starter picker — `S5-starters`. Note whether **any** starter can receive data from an external system without an add-on |
| 6 | Same flow → click the **Ask Gemini with skills** step (the step MailFlow would use; if only plain "Ask Gemini" exists, record that) | The **sources** options ("Specific sources", "Entire Workspace content", "Web only", combinations) and the current selection; whether **specific Drive files can be selected while Gmail stays excluded**; the **response format** options (Text / List). Close without saving | Screenshot of the source picker and of the response-format picker — `S6a-sources`, `S6b-format`. Write down the exact option labels and the step's exact name |
| 7 | Studio → **Activity** tab → a 30/11 run → **Expand details** → click the Gemini step | Whether the **actual text sent to Gemini** (prompt plus variable values) is shown, or only the step name and status | Screenshot of the expanded run and of the Gemini step detail — `S7-run-detail`. Record: input shown fully / partly / not at all |
| 8 | Studio → **Skills** (or the Ask Gemini step's skills box) | Whether skills are available; the skill **source settings** (Drive, Gmail, Chat, Calendar, Web) and whether Gmail can be unchecked while Drive stays checked; whether Drive links can be referenced. Open in view mode only | Screenshot of the skill settings page — `S8-skill-sources` |
| 9 | Admin console → Reporting → Audit and investigation → **Workspace Studio log events** | What a past run's log entries contain (step name, run ID, duration…) and whether any field shows content | Screenshot of one 30/11 run's events — `S9-audit` |
| 10 | Studio → limits / usage messages; Admin console → Generative AI → usage limits | Any displayed daily run count or AI usage figure | Screenshot if available — `S10-limits` |

## How to record the result

Fill in one line per question in `docs/PHASE_4_4_STEP1_RESULTS.md` (to be created after the check). Each answer is **Observed yes / Observed no / Not visible**, with the screenshot name.

| Question | Decisive? |
|---|---|
| Q1 — A way for MailFlow to start a flow with its own payload exists in the tenant without building an add-on (expected: no) | Yes |
| Q2 — Custom starters can be enabled by the admin (setting present) | Yes |
| Q3 — The Ask Gemini with skills step can keep **approved Drive knowledge** available while **raw mailbox content (Gmail)** is unavailable ("Web only" does not satisfy this: it also removes Drive knowledge) | Yes |
| Q4 — The exact Gemini step input is visible in run details | Yes |
| Q5 — Skills can reference the approved package files through Drive links (formats, size) | No (affects packaging only) |
| Q6 — JSON or schema output available | No (MailFlow validates afterwards either way) |

**Decision rule** (from [PHASE_4_4_INTEGRATION_PLAN.md](PHASE_4_4_INTEGRATION_PLAN.md)):

- **Q3 or Q4 is "no" or "not visible":** step 1 fails or is inconclusive. Recommend not using the current Studio architecture for real mail and prioritizing **direct Gemini integration**.
- **Q2, Q3 and Q4 are all "yes":** step 2 (a fictional input-boundary test) becomes possible. It needs separate authorization, and it would first require building a custom-starter add-on. That cost should be weighed against direct integration before any work starts.

## Sources (accessed 1 December 2026)

| Source | Update date shown |
|---|---|
| [Google Workspace Updates — custom starters and steps, third-party integrations and webhooks](https://workspaceupdates.googleblog.com/2026/09/automate-workflows-with-custom-starters-and-steps-third-party-integrations-and-webhooks-in-Workspace-Studio.html) | Post dated 17 Sept 2026 |
| [Build a starter](https://developers.google.com/workspace/add-ons/studio/build-a-starter) | None shown |
| [triggers.fire reference](https://developers.google.com/workspace/add-ons/studio/reference/rest/v1/triggers/fire) | None shown |
| [Extend Google Workspace Studio](https://developers.google.com/workspace/add-ons/studio) | None shown |
| [Output variables](https://developers.google.com/workspace/add-ons/studio/output-variables) | None shown |
| [Activity logs for custom steps](https://developers.google.com/workspace/add-ons/studio/activity-logs) | None shown |
| [Navigate the Workspace Studio interface](https://support.google.com/workspace-studio/answer/16447677) | None shown |
| [Learn about Workspace Studio limits](https://support.google.com/workspace-studio/answer/16765942?hl=en) | None shown |
| [Tips to use AI steps in flows](https://support.google.com/workspace-studio/answer/16431105?hl=en) | None shown |
| [How skills work](https://support.google.com/workspace-studio/answer/17307546?hl=en) | None shown |
| [Gems transition to skills](https://support.google.com/workspace-studio/answer/18336943?hl=en) | None shown |
| [Admin set-up guide](https://knowledge.workspace.google.com/admin/studio/get-started-workspace-studio-set-up-guide-for-admins) | 10 Nov 2026 |
| [Workspace Studio log events](https://knowledge.workspace.google.com/admin/reports/workspace-studio-log-events) | 16 Nov 2026 |
| [About AI usage limits](https://knowledge.workspace.google.com/admin/generative-ai/workspace-with-gemini/about-ai-usage-limits) | 10 Nov 2026 |

**Not read:**
- the custom starters/steps help article ([16433731](https://support.google.com/workspace-studio/answer/16433731?hl=en));
- the webhooks help article ([16521900](https://support.google.com/workspace-studio/answer/16521900?hl=en));
- the data-retention page.

They are worth reading during the manual check.
