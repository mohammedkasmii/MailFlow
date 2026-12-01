# Phase 4.3 closure — final narrow corrections and Phase 4.4 step-1 preparation

**Date:** 1 December 2026 · **Status:** submitted for independent Codex review; not self-approved. The package is still **not approved for upload or activation**. Phase 4.2 was not reopened, canonical IDs are unchanged, and organisation-specific codes and the remaining confidentiality decisions stay pending owner approval.

## Part A — corrections

| # | Requested correction | Done | Where |
|---|---|---|---|
| 1 | Phase 4.4 plan: forbid raw **mailbox** content, not approved knowledge files; observed input for **every sent** case; **zero** invocations for **every held** case; incoming-trigger authentication in the discovery inventory | Yes. Boundary proof now has three parts; step 2 sends 3 cases and holds 2 (3/3 observed, 2/2 not invoked); step 1 lists incoming-trigger authentication, full-payload supply, input transformation/logging and licensing. A corrupted escape-sequence mention (written as `_`) was also fixed | [PHASE_4_4_INTEGRATION_PLAN.md](PHASE_4_4_INTEGRATION_PLAN.md) |
| 2 | Automatic notifications: `false` only for verified informational notifications, `true` for a current request, `null` when unclear; never infer "no action" from automatic origin | Yes. Skill rule rewritten. New fictional examples: **STUDIO-EX-16** (automatic portal rejection asking for a document → `true`) and **STUDIO-EX-17** (automatic status update of unclear scope → `null`). STUDIO-EX-15 stays `false` because its content (a personal login code, no request) is informational, not because it is automatic | `workspace-studio/authoring/skill_instructions.fr.md`, `authoring/examples.json` |
| 3 | Restore the fact-only instruction for unreadable or unsupported documents | Yes. The rule states the uncertainty explicitly and uses `DOC_INCONNU`. When the request depends on the document, it requires `document_analysis_needed: true` with `ATTACHMENT_CONTENT_NEEDED`; otherwise `null` plus a review reason when the classification remains uncertain. No invented content and no priority. The wording is consistent with the cross-field validator | Skill instructions |
| 4 | Manifest source count 18 → 17 | Yes, corrected in place in the Phase 4.3.1 report, with a note | [PHASE_4_3_1_COMPLETION_REPORT.md](PHASE_4_3_1_COMPLETION_REPORT.md) |
| 5 | Omit GLOS_027 instead of assuming the two application names are equivalent | Yes. GLOS_027 was added to the internal exclusion list with a reason. The two names now have **separate** internal labels, so no generated file can imply they are the same; one label remains in edge case EDGE-27 for one name only. The glossary exclusion note was also moved above the table, where it had broken the Markdown table | `tools/confidential/studio_redaction_map.json`, `tools/build_studio_package.py` |

## Regenerated package

| Item | Value |
|---|---|
| Examples | 17 (was 15) |
| Sources in the manifest | 17 |
| Excluded glossary terms | `GLOS_016`, `GLOS_021`, `GLOS_027` |
| Estimated upload size | ~39,300 tokens (heuristic; was ~38,100) |
| Package validator | 58/58 PASS |
| Rebuild | Byte-identical under several hash seeds |

## Validation

| Check | Result |
|---|---|
| Offline suite, Windows default encoding | **228 passed** (223 + 5 new in `test_phase43_closure.py`) |
| Offline suite, UTF-8 mode | **228 passed** |
| KB validator | PASS, 1,386 checks (KB unchanged in this step) |
| Docs consistency | PASS |
| Studio package validator / `--check` | 58/58 PASS / REPRODUCIBLE |
| Historical artifacts, frozen datasets, `.git` | 161/161 match; unchanged; unchanged |

**New tests.**
- GLOS_027 is omitted and the two application names are never merged.
- An automatic message is never treated as "no action"; EX-16 and EX-17 are valid.
- The unreadable-document rule is fact-only.
- The Phase 4.4 plan contains the corrected boundary criteria.
- The manifest has 17 sources.

**Safety snapshot** before editing: `C:\Users\hp\MailFlow-safety-snapshots\MailFlow-pre-phase-4.3-closure-20261201T0018Z.tar.gz` (SHA-256 `b19d9cb6…f8a3e`, sidecar `OK`).

## Part B — Phase 4.4 step 1

The guide is [PHASE_4_4_STEP1_DISCOVERY_GUIDE.md](PHASE_4_4_STEP1_DISCOVERY_GUIDE.md). It contains a capability matrix with official sources and dates, classified Documented / Observed / Unverified / Unsupported, and a 10-step view-only checklist with the evidence to collect.

**What the official documentation shows.**

| Point | Finding |
|---|---|
| Backend invocation | Possible only through a developer-built **custom starter** add-on fired with a **user OAuth refresh token**. No built-in incoming webhook trigger |
| Ask Gemini data access | By default it may read all of the user's Workspace content, including Gmail. Restricting it to supplied content is not documented |
| Actual Gemini input | Not documented as observable |
| Output format | Text or list only |

**Provisional recommendation.** If the manual check confirms that the Gemini step cannot be restricted away from Gmail, or that its input is not visible, **prioritize direct Gemini integration** and stop investing in the current Studio path for real mail.

## Unchanged restrictions and owner decisions

- No upload, activation, live inference, Gmail access or real mail.
- Owner decisions from Phase 4.3.1 remain open:
  - named systems, canonical IDs with system names, and the industry procedure names;
  - restoring the organisation-code glossary terms;
  - the anonymous labels;
  - a human content review of the package before any distribution.
