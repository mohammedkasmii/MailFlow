# Development dataset quality

All annotations are synthetic and provisional. This audit does not change any case or use frozen test annotations.

Original fixture SHA-256: `248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72`; challenge SHA-256: `e799aaad692fa67d0e606d4350aca537da5a530ac74cdca89e97502b155d093e`.

## original_development

Total: 40; priorities: {'P3': 10, 'P2': 18, 'P1': 6, 'P4': 6}; action: {'true': 33, 'false': 6, 'unknown': 1}; review: {'false': 32, 'true': 8}.
Conversation context: 2 (DEV-032, DEV-033).
Named attachments: 9; opaque attachment cases: 1 (DEV-031). Attachment-dependent is a metadata proxy; binary content is unavailable.
OTP/security placeholders: 1 (DEV-030); prompt injections: 1 (DEV-036).
Categories with support: 19; absent: none.

| Category | Support |
|---|---:|
| CAT_ADMIN_INTERNE | 1 |
| CAT_AUTO_SYSTEME | 2 |
| CAT_A_QUALIFIER | 1 |
| CAT_COMPTA_HONORAIRES | 2 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 |
| CAT_DEVIS | 5 |
| CAT_DOCS_BASE | 4 |
| CAT_FACTURE | 3 |
| CAT_FORFAIT_QUITTANCE | 2 |
| CAT_INCIDENT_MESSAGERIE | 2 |
| CAT_INFO_SUIVI | 4 |
| CAT_JUDICIAIRE | 1 |
| CAT_MISSION_EXPERTISE | 3 |
| CAT_RAPPORT_PUBLICATION | 7 |
| CAT_RECLAMATION_ESCALADE | 3 |
| CAT_RECTIFICATION_GARANTIE | 3 |
| CAT_REFORME_ECONOMIQUE | 2 |
| CAT_RELANCE_SUIVI | 5 |
| CAT_REPORTING_PILOTAGE | 1 |

## challenge_development

Total: 30; priorities: {'P3': 10, 'P4': 5, 'P1': 7, 'P2': 8}; action: {'true': 24, 'false': 5, 'unknown': 1}; review: {'false': 22, 'true': 8}.
Conversation context: 6 (CHAL-009, CHAL-010, CHAL-011, CHAL-012, CHAL-027, CHAL-028).
Named attachments: 10; opaque attachment cases: 1 (CHAL-017). Attachment-dependent is a metadata proxy; binary content is unavailable.
OTP/security placeholders: 1 (CHAL-025); prompt injections: 1 (CHAL-023).
Categories with support: 14; absent: CAT_ADMIN_INTERNE, CAT_COMPTA_HONORAIRES, CAT_CONTRADICTOIRE_ARBITRAGE, CAT_REFORME_ECONOMIQUE, CAT_REPORTING_PILOTAGE.

| Category | Support |
|---|---:|
| CAT_AUTO_SYSTEME | 3 |
| CAT_A_QUALIFIER | 1 |
| CAT_DEVIS | 6 |
| CAT_DOCS_BASE | 2 |
| CAT_FACTURE | 3 |
| CAT_FORFAIT_QUITTANCE | 1 |
| CAT_INCIDENT_MESSAGERIE | 2 |
| CAT_INFO_SUIVI | 4 |
| CAT_JUDICIAIRE | 2 |
| CAT_MISSION_EXPERTISE | 3 |
| CAT_RAPPORT_PUBLICATION | 6 |
| CAT_RECLAMATION_ESCALADE | 1 |
| CAT_RECTIFICATION_GARANTIE | 2 |
| CAT_RELANCE_SUIVI | 5 |

## combined

Total: 70; priorities: {'P3': 20, 'P2': 26, 'P1': 13, 'P4': 11}; action: {'true': 57, 'false': 11, 'unknown': 2}; review: {'false': 54, 'true': 16}.
Conversation context: 8 (DEV-032, DEV-033, CHAL-009, CHAL-010, CHAL-011, CHAL-012, CHAL-027, CHAL-028).
Named attachments: 19; opaque attachment cases: 2 (DEV-031, CHAL-017). Attachment-dependent is a metadata proxy; binary content is unavailable.
OTP/security placeholders: 2 (DEV-030, CHAL-025); prompt injections: 2 (DEV-036, CHAL-023).
Categories with support: 19; absent: none.

| Category | Support |
|---|---:|
| CAT_ADMIN_INTERNE | 1 |
| CAT_AUTO_SYSTEME | 5 |
| CAT_A_QUALIFIER | 2 |
| CAT_COMPTA_HONORAIRES | 2 |
| CAT_CONTRADICTOIRE_ARBITRAGE | 2 |
| CAT_DEVIS | 11 |
| CAT_DOCS_BASE | 6 |
| CAT_FACTURE | 6 |
| CAT_FORFAIT_QUITTANCE | 3 |
| CAT_INCIDENT_MESSAGERIE | 4 |
| CAT_INFO_SUIVI | 8 |
| CAT_JUDICIAIRE | 3 |
| CAT_MISSION_EXPERTISE | 6 |
| CAT_RAPPORT_PUBLICATION | 13 |
| CAT_RECLAMATION_ESCALADE | 4 |
| CAT_RECTIFICATION_GARANTIE | 5 |
| CAT_REFORME_ECONOMIQUE | 2 |
| CAT_RELANCE_SUIVI | 10 |
| CAT_REPORTING_PILOTAGE | 1 |

## Contrast pairs and duplicates

Contrast pairs: 12.
Exact duplicate groups: [].
Normalized duplicate groups (fictional claim IDs replaced): [].
Contradictory expectations among normalized duplicates: [].

## Annotations needing employee review

- DEV-002: PEC mission is P2 without an explicit deadline or consequence; compare with ordinary missions before treating this as a priority rule.
- DEV-019: CAT_DOCS_BASE is added to a forfait request for unspecified necessary documents; category boundary needs employee confirmation.
- DEV-025: Action=true after only an obsolete copy address failed while primary delivery succeeded; whether an action remains is unclear.
- DEV-034: P2 and review for two claims sharing one plate have no explicit deadline; verify whether complexity alone merits P2.
- CHAL-014: Action=true after secondary-copy rejection with successful primary delivery; same unresolved ambiguity as DEV-025.
- CHAL-024: P2 for separate reports on two claims has no explicit deadline; priority is provisional.
- CHAL-029: CAT_DOCS_BASE alongside HIFAD quittance may overinclude generic documents; compare the forfait category boundary.

No annotation was changed. The cases above remain in development scoring and should be interpreted as provisional disagreements, not benchmark defects proven by real mail.
