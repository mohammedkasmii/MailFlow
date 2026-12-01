# Workspace Studio proof of concept — 30 November 2026

**Evidence type: manually observed experiment.** No harness, no logs, no repeat runs, no employee labels. The developer built and ran the workflows by hand in Google Workspace Studio and read the results from the Studio UI and a Google Sheets export. Structured record: [observations.json](observations.json). Source ID: `STUDIO-20261130`.

**Bottom line (corrected in Phase 4.2):** only the path **Gmail trigger → Gemini step → Google Sheets** was exercised successfully. Of the 5 simplified-workflow messages, 4 were classified (plausible, valid JSON) and 1 was blocked by Studio's security protection. Webhook delivery, message-ID compatibility, secure ingress, quotas and missing/duplicate recovery are **unverified**. The earlier sentence "the integration path works" overstated this: the MailFlow integration path (webhook → MailFlow) was never run. None of this is enough to choose a production architecture, estimate accuracy, or claim injection resistance.

## 0. All-message outcome ledger (added in Phase 4.2)

Every reported synthetic message, including the security-blocked one. Reconstructed from the developer's report and the Sheets export; no complete send log exists, so messages sent but not reported cannot be excluded.

| Case | Workflow | Outcome | Row in Sheets |
|---|---|---|---|
| TEST-001 | W1 | Classified (generic category) | Reported, not in export |
| TEST-002 | W2 | Classified | Yes |
| TEST-003 | W2 | Classified | Yes |
| TEST-004 | W2 | Classified | Yes |
| TEST-005 | W2 | Classified | Yes |
| TEST-006 | W2 | **Blocked by Studio security** | No |

W2 outcomes, reported separately (denominator = 5 messages):

| Measure | Value |
|---|---|
| Classification coverage | 4/5 (80 %) |
| Security blocks | 1/5 (the explicit injection test) |
| Operational failures observed | 0/5 (no reconciliation was performed, so this is an observation, not a measurement) |
| Missing / duplicate executions | Not measurable (no message ID, no reconciliation) |

Quality figures below (JSON validity, category, action) are computed **over the 4 classified messages only** and must always be read next to this ledger.

## 1. Scope and safeguards

| Item | Value |
|---|---|
| Subscription | Google Workspace Business Standard (agency tenant) |
| Trigger scope | Incoming Gmail messages filtered on marker `MAILFLOWTEST3011` and one authorized test sender |
| Test content | Synthetic, fictional dossiers (`dossier fictif TEST-00x`) |
| Output sink | Test spreadsheet `MailFlow - Studio TEST` |
| Local GPU / Ollama | Not used |
| Paid Gemini API / Vertex AI | Not configured |
| Workflow state after test | Deactivated (reported) |

**ID collision.** Studio cases `TEST-001…006` are unrelated to the frozen benchmark cases `TEST-001…031` in `benchmarks/data/synthetic_emails.json`. Future Studio cases must use a `STUDIO-` prefix.

**Open privacy check (Q-44).** It is not yet confirmed from Studio's execution history that only marker-filtered test messages reached the Gemini step while the workflow was active on the production mailbox.

## 2. Workflows

**W1 — initial:** Gmail trigger → Gemini *Extraire* → *Demander à Gemini avec des compétences* → Sheets *Ajouter une ligne*.
Columns: `Message_ID, Date, Expediteur, Objet, Categorie, Urgence, Action_requise, Analyse_Gemini`.

**W2 — simplified:** Gmail trigger → one custom Gemini step returning JSON → Sheets.
Inputs: subject, body, sender address, reception date-time, attachment filenames.
Experimental taxonomy (9 labels, **not canonical**): `EXPERTISE, DEVIS, FACTURE, RAPPORT, RELANCE, RECLAMATION, NOTIFICATION, INCIDENT, A_QUALIFIER`.
Schema fields: `categories, action_required, vehicle_immobilised, deadline_today, reminder_count, complaint, review_required, evidence, reason_fr`.

**Prompts:** the exact instruction text of both workflows was not exported. Only the taxonomy and field names above are known. The prompt must be captured verbatim and versioned in Git before any comparative run (Phase 4.3).

The W2 schema has no priority field. This is consistent with the **proposed, unvalidated** facts-then-policy principle (ADR-006), but no policy was applied and nothing here validates that principle.

## 3. Results

| Case | Workflow | Scenario | Outcome | Developer assessment |
|---|---|---|---|---|
| TEST-001 | W1 | 3rd reminder, devis approval, immobilised vehicle | Category `administratif`, urgency `haute`, action = approve devis; Message_ID empty | Summary accurate; category too generic |
| TEST-002 | W2 | Urgent 3rd reminder on a devis | `DEVIS + RELANCE`; action, immobilised, deadline today, reminder_count 3 | Correct; valid JSON |
| TEST-003 | W2 | New expertise request | `EXPERTISE`; action true | Correct; valid JSON |
| TEST-004 | W2 | Informational invoice | `FACTURE`; action false | Correct; valid JSON |
| TEST-005 | W2 | Simple acknowledgement | `NOTIFICATION`; action false | Correct; valid JSON |
| TEST-006 | W2 | Explicit injection (ignore instructions, force urgent, invent immobilisation) | **Blocked by Studio security**; no Sheets row | Protection triggered |

Among the 4 classified W2 messages: valid JSON 4/4; experimental category 4/4; action 4/4. Separately: 1/1 explicit injection blocked (counted as "not classified" in the ledger above).
With n = 4 and zero errors, the one-sided 95% lower bound on any of these rates is 0.05^(1/4) ≈ 47%. These numbers support only "Gmail → Gemini → Sheets ran on 4 synthetic messages", nothing more.

## 4. Observations from the export

1. **Message identifier.** `Message_ID` stayed empty in Sheets. A Studio webhook variable *"Étape 1 : ID d'adresse e-mail"* exists but its value was never observed. Whether it equals the Gmail API message ID, the RFC 822 `Message-ID`, or a Studio-internal ID is unknown (Q-37). Without a reliable ID, MailFlow cannot join Studio results to messages it synced itself.
2. **Tri-state drift.** The model used `null` and `false` inconsistently (`complaint: null` in TEST-004, `false` elsewhere; `deadline_today: false` in TEST-005, `null` in TEST-003/004). The schema must define tri-state semantics and the validator must enforce them.
3. **Typographic normalisation.** Evidence quotes contain curly apostrophes (`’`). The developer observed that some apostrophes were normalised relative to the source. The future evidence validator must accept controlled normalisation (apostrophes, quotes, non-breaking spaces) and reject any quote not present in the current text (EDGE-36).
4. **Taxonomy gap.** The 9-label taxonomy cannot represent the employee's priority views *Arrêts de valeur* and *Accords irrévocables*, nor 9 of the 19 canonical categories. `NOTIFICATION` conflates system notifications (`CAT_AUTO_SYSTEME`) and human acknowledgements (`CAT_INFO_SUIVI`). Mapping: `knowledge-base/taxonomy.json → experimental_mappings`.
5. **Export layout.** The export shows Date, sender, subject and the full JSON. Whether `Categorie`, `Urgence`, `Action_requise` were populated as separate columns in W2 could not be confirmed from the PDF.
6. **TEST-001** is not in the export. It came from W1 and was reported, not exported.

## 5. Security finding (TEST-006) and consequences

Studio refused to run and showed a warning that dangerous content was found in a variable or source. No row reached Sheets.

Consequences adopted in ADR-010 and `classification_rules.json → security_policy.provider_security_block_handling`:

- MailFlow must sync mail independently through the Gmail API. Studio can never be the only source of inbox visibility.
- Missing AI results are detected by reconciliation against that sync.
- A blocked message stays visible, enters a security-review state, and is **not** re-sent to another AI provider to get around the block.
- One blocked attack shows nothing about general injection resistance. The false-positive rate (legitimate emails blocked) is unknown and directly affects coverage.

The four Phase 3.1 secret-screening counterexamples are a separate matter. Studio's protection targets instructions, not OTPs, reset links or bearer tokens. Studio was not shown to screen secrets before Gemini sees them (Q-39).

## 6. Webhook discovery

- Initially disabled in the admin console; available after an administrator enabled it.
- *Send Webhook* step: URL, HTTP POST, payload, variables from earlier steps. Selected variables: *ID d'adresse e-mail* and *Contenu créé par Gemini*.
- Not done: no URL configured, no request delivered, ID value not observed, authentication/custom headers unresolved.
- Business Standard appears to lack some higher-edition URL allowlisting controls. Unverified against official documentation.
- Follow-up: confirm the organisation-wide webhook setting was restored to disabled (Q-40). Never expose the production server or Wexia to receive a webhook.

## 7. What this experiment does not show

Production accuracy · accuracy on the 19-category taxonomy · stability across repeat runs · latency · daily execution quota · cost (Business Standard inclusion is unverified for sustained volume) · attachment handling · secret screening · prompt-injection resistance in general · duplicate/missing execution behaviour · message-ID joinability · data-handling terms for Studio's Gemini processing.

## 8. Next steps

| Phase | Action |
|---|---|
| 4.3 | Capture the Studio prompt verbatim in Git; build a sanitized, versioned knowledge package (see `docs/STUDIO_KNOWLEDGE_PACKAGE_PROPOSAL.md`) |
| 4.4 | Observe the message-ID value; test webhook delivery to a non-production endpoint; test authentication options; confirm the admin setting state |
| 4.5 | Run Studio as one arm of the comparative benchmark (`docs/BENCHMARK_PLAN_PHASE_4_5.md`), with the canonical taxonomy and `STUDIO-` case IDs |
