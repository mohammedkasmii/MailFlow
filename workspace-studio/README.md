# Paquet de connaissances Workspace Studio — MailFlow 0.1.0-draft.1

> Fichier généré par `tools/build_studio_package.py` depuis Git (référentiel 1.1.3-draft.1, PRD 0.2.3). Ne pas modifier à la main.

**Statut : artefact dérivé, hors ligne, non téléversé, non activé.** Git reste la source canonique (D42). Aucun fichier n'a été envoyé sur Drive ni dans Workspace Studio. Toutes les règles, définitions et exemples sont des propositions `PENDING_HUMAN_VALIDATION`.

## Fichiers

| Fichier | Rôle | Candidat au téléversement |
|---|---|---|
| `SKILL_INSTRUCTIONS.md` | Instructions réutilisables de la compétence (Compétences) | oui (format à vérifier) |
| `01_CLASSIFICATION_TAXONOMY.md` | 19 catégories, 83 sous-catégories, vues de la référente | oui (format à vérifier) |
| `02_BUSINESS_RULES.md` | Règles candidates, cas limites, pièces jointes (métadonnées) | oui (format à vérifier) |
| `03_PRIORITY_SIGNALS.md` | Faits à extraire ; importance vs urgence ; relances | oui (format à vérifier) |
| `04_BUSINESS_GLOSSARY.md` | Glossaire métier | oui (format à vérifier) |
| `05_SENDER_PATTERNS.md` | Familles d'expéditeurs (sans domaines ni organisations) | oui (format à vérifier) |
| `06_CLASSIFICATION_EXAMPLES.md` | 17 exemples fictifs avec sortie attendue | oui (format à vérifier) |
| `07_SECURITY_INSTRUCTIONS.md` | Consignes de sécurité et leurs limites | oui (format à vérifier) |
| `WORKFLOW_PROMPT.md` | Prompt de la tâche par e-mail (variables d'entrée, sortie JSON) | oui (format à vérifier) |
| `OUTPUT_SCHEMA.json` | Contrat de sortie JSON mailflow-studio-output/0.1.0 (faits d'abord, sans priorité) | oui (format à vérifier) |
| `BACKEND_PRIORITY_POLICY_PROPOSED.md` | Politique de priorité MailFlow proposée et consignes de priorité retirées des fichiers destinés au modèle (non destiné au modèle) | non |
| `MANIFEST.json` | Sources, versions, SHA-256, tailles et estimation des jetons | non |
| `README.md` | Ce fichier | non |

## Régénérer et vérifier

```bash
python -X utf8 tools/build_studio_package.py
python -X utf8 tools/build_studio_package.py --check
python -X utf8 tools/validate_studio_package.py
```

## Besoins de la référente (PRD §0.1, recopiés tels quels)

| ID | Besoin rapporté | Nature |
|---|---|---|
| EC-01 | Ne pas manquer d'e-mail important ; réduire la surcharge causée par l'arrivée simultanée de nombreux e-mails | Exigence rapportée |
| EC-02 | Les catégories Devis, Arrêt de valeur et Accord irrévocable doivent être facilement accessibles | Exigence rapportée |
| EC-03 | Le matin, voir combien de demandes sont à traiter dans chacune de ces catégories | Exigence rapportée |
| EC-04 | Distinguer une nouvelle demande d'une relance ; identifier les relances répétées | Exigence rapportée |
| EC-05 | Comprendre vite chaque e-mail : **résumé court en français de chaque e-mail** | Exigence rapportée ; format, longueur, moment de génération et mise en œuvre proposés |
| EC-06 | Savoir si un e-mail a des pièces jointes | Exigence rapportée |
| EC-07 | Comprendre le contenu des documents joints : **résumé des documents** | Capacité demandée, sous réserve de faisabilité technique (Phase 4.6), d'autorisation (Q-32) et de limites de sécurité |
| EC-08 | Les devis doivent toujours recevoir une attention prioritaire | Exigence rapportée |
| EC-09 | Classement automatique, organisation par catégorie, priorisation | Exigence rapportée |
| EC-10 | L'attribution du travail se fait dans l'application métier existante, pas dans MailFlow | Exigence rapportée |

## Décisions d'architecture (recopiées du registre)

| ADR | Titre | Statut |
|---|---|---|
| ADR-001 | Aucune inférence sur le GPU partagé en V1 | Accepted (contrainte indépendante) |
| ADR-002 | Orientation IA cloud-primaire | Proposed / Pending Validation (révisé 4.2 ; était Accepted) |
| ADR-003 | Workspace Studio comme candidat (option A) | Proposed / Pending Validation |
| ADR-004 | Intégration directe Vertex AI (option B) | Proposed / Pending Validation |
| ADR-005 | Hybride Studio + Vertex AI (option C) | Pending Validation (bloqué par Q-39) |
| ADR-006 | Faits puis politique : la priorité est calculée par Python | Proposed (principe de conception, non validé ; révisé 4.2 ; était Accepted) |
| ADR-007 | Intégration Gmail en lecture seule d'abord | Accepted ; écritures de libellés reportées (Proposed) |
| ADR-008 | Analyse documentaire progressive | Proposed (politique de traitement ; révisé 4.2.1, était « Accepted (orientation) ») ; « aucune décision financière » Accepted |
| ADR-009 | Aucune attribution de travail dans MailFlow | Accepted |

| D42 | Git reste la source canonique ; Drive/Compétences = copies générées et versionnées | 30/11 | PROPOSED | Proposed | Éviter une politique métier non versionnée | D32 | Phase 4.3 | — |

## Décisions du propriétaire en attente

- Autoriser ou non le nom des systèmes et portails (actuellement [PORTAIL_A], [PORTAIL_B]…), y compris ceux inclus dans des identifiants canoniques (`SUB_OMEGAFLOW`, `SUB_ARDEX_AUTO`, `DET_OMEGA_INFO`, `SUB_QUITTANCE_HIFAD_SIGNEE`), qui restent inchangés.
- Autoriser ou non les codes propres à une organisation (termes de glossaire exclus).
- Classer la confidentialité des noms de procédures et d'organismes du secteur conservés (HIFAD, CID, FMSAR).
- Valider les libellés anonymes d'organisations : ils conservent le sens des exceptions propres à un expéditeur sans le nommer.

## Non vérifié

- Limites de taille des instructions de compétence, des fichiers de connaissance et des prompts de workflow.
- Formats réellement interprétés à l'exécution (Markdown, JSON, Google Docs) : un format visible dans le sélecteur Drive ne prouve pas qu'il est lu par la compétence.
- Prise en charge d'un schéma JSON de sortie par Studio ; conversion éventuelle vers le sous-ensemble de schéma accepté par Gemini.
- Comportement quand un fichier Drive change (relecture ou version figée).
- Les estimations de jetons de `MANIFEST.json` sont heuristiques (voir `token_estimation`).

## Bloquant d'architecture

Le workflow Studio déclenché par Gmail reçoit l'e-mail brut avant tout filtrage MailFlow. Les consignes de sécurité de ce paquet ne remplacent pas ce filtrage. Aucun vrai e-mail ne doit être traité par ce flux tant qu'un filtrage préalable n'est pas démontré (Phase 4.4).
