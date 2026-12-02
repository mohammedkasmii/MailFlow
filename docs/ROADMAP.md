# Feuille de route — MailFlow (révision du 30/11/2026)

Statuts : **Terminé** · **Partiel** · **À faire** · **Bloqué**. Une phase n'est « Terminée » que si sa sortie existe dans le dépôt ; la validation humaine des contenus reste en attente sauf mention contraire. Aucune date n'est un engagement contractuel.

## Historique (préservé)

| Phase | Contenu | Statut | Trace |
|---|---|---|---|
| 0 | Audits Gemini, KB 1.0.0-draft.1, PRD 0.1.0 | Terminé (non validé métier) | `knowledge-base/`, `docs/PRD.md` |
| 1 | Benchmark smoke Ollama (5 modèles × 3 cas) | Terminé | `benchmarks/reports/smoke-20261127T205210Z`, `SMOKE_FAILURE_ANALYSIS.md` |
| 2 | Prompt, schéma simplifié, garde-fous hybrides | Terminé | `benchmarks/reports/phase2-*` |
| 3 | Comparaison large (70 cas dev, 3 modèles, 408 appels) | Terminé | `benchmarks/reports/phase3/` |
| 3.1 | Sécurité pré-inférence, politique de revue indépendante (Qwen 14B) | Terminé ; correctif des 4 contre-exemples présent localement, revue indépendante en attente | `benchmarks/reports/phase3_1/` |

## Phase 4 à 6

| Phase | Objectif | Livrables | Sortie | Statut |
|---|---|---|---|---|
| **4.0** | Consolidation documentaire | Inventaire, sources, registre de décisions, ADR, audit Google, rapport Studio | Documentation cohérente et traçable | **Terminé** — [PHASE_4_0_4_1_COMPLETION_REPORT.md](PHASE_4_0_4_1_COMPLETION_REPORT.md) |
| **4.1** | Référentiel et exigences | KB 1.1.0-draft.1, PRD 0.2.0, questions Q-26–Q-45 | Validateur PASS ; besoins de l'entretien intégrés | **Terminé** (contenu en attente de validation par la référente) |
| 4.2 | Corrections Codex et validation de sécurité hors ligne | 7 corrections de la revue Codex ; tests portables sous Windows ; suite de régression étendue ; écran candidat renforcé | 77/77 tests dans les deux encodages ; validateur KB PASS | **Réalisé, en attente de revue indépendante Codex** — [PHASE_4_2_COMPLETION_REPORT.md](PHASE_4_2_COMPLETION_REPORT.md). Reporté : validateur de preuves avec normalisation typographique (non demandé en 4.2) |
| 4.2.1 | Corrections ciblées après la revue Codex de la Phase 4.2 | Porte pré-inférence unique (runner + export), canonicalisation, entrées malformées, faux positifs ; besoins de résumé typés ; regroupement sur identité d'instance de demande ; contrôles de version | Suite hors ligne complète dans les deux encodages ; validateurs PASS ; exports historiques reproduits | **Réalisé, en attente de revue indépendante Codex** — [PHASE_4_2_1_COMPLETION_REPORT.md](PHASE_4_2_1_COMPLETION_REPORT.md) |
| 4.2.2 | Corrections ciblées après la revue Codex de la Phase 4.2.1 | Échappements littéraux décodés ou mis en attente ; erreurs de validation sans contenu ; frontière « synthétique seulement » par registre de condensats sur tous les points d'entrée d'inférence | Suite hors ligne complète dans les deux encodages ; validateurs PASS ; exports historiques reproduits | **Réalisé ; revue Codex : NO GO de clôture (caractères de contrôle) → corrigé, en attente de revue** — [PHASE_4_2_2_COMPLETION_REPORT.md](PHASE_4_2_2_COMPLETION_REPORT.md), [PHASE_4_2_2_CLOSURE_REPORT.md](PHASE_4_2_2_CLOSURE_REPORT.md) |
| 4.3 | Paquet de connaissances compatible Studio | Prompt Studio capturé et versionné ; paquet assaini généré depuis Git (taxonomie, règles, signaux, glossaire, exemples fictifs, consignes de sécurité) | Paquet reproductible avec hachage ; aucune politique maintenue hors Git | **Réalisé hors ligne ; revue Codex : NO GO « assaini » → corrigé en 4.3.1, en attente de revue** — `workspace-studio/`, [PHASE_4_3_COMPLETION_REPORT.md](PHASE_4_3_COMPLETION_REPORT.md), [PHASE_4_3_1_COMPLETION_REPORT.md](PHASE_4_3_1_COMPLETION_REPORT.md) ; rien n'est téléversé |
| 4.4 | Prototype d'intégration sécurisée et identifiant de message | Valeur de « ID d'adresse e-mail » observée et comparée aux IDs Gmail API ; livraison webhook vers un point d'entrée non productif ; options d'authentification ; état du paramètre admin | Clé de jointure fiable ou limitation documentée ; option d'entrée sécurisée choisie | Planifié (révisé 4.3.1 et à la clôture 4.3), non exécuté — [PHASE_4_4_INTEGRATION_PLAN.md](PHASE_4_4_INTEGRATION_PLAN.md) ; étape 1 préparée : [PHASE_4_4_STEP1_DISCOVERY_GUIDE.md](PHASE_4_4_STEP1_DISCOVERY_GUIDE.md) (vérification manuelle en lecture seule) ; bloqué par Q-32 (traitement réel), Q-38, Q-40 |
| 4.5 | Benchmark IA comparatif (préparation hors ligne terminée le 01/12/2026 : [PHASE_4_5_BENCHMARK_PLAN.md](PHASE_4_5_BENCHMARK_PLAN.md) ; aucune inférence) | Studio vs Flash-Lite direct vs Flash-Lite + escalade vs prédictions Qwen 14B historiques | Rapport selon [BENCHMARK_PLAN_PHASE_4_5.md](BENCHMARK_PLAN_PHASE_4_5.md) | **Clos le 01/12/2026** : Gemini Flash-Lite direct retenu ; régression V1 40 cas = 5 indicateurs sur 6 (passage incomplet) ; décision : GO pour le développement du MVP, NO-GO pour une classification de production sans surveillance (non inscrite au registre D, source épinglée du paquet Studio) — [STAGE2_EVAL2_READINESS.md §10](STAGE2_EVAL2_READINESS.md). Bras Studio et Vertex non exécutés |
| 4.6 | Évaluation de l'analyse documentaire | Corpus fictif de PJ (PDF texte, scan, tableur, image) ; extraction locale isolée ; comparaison IA documentaire sur autorisation | Faisabilité, limites, coût, risques | À faire ; dépend de Q-41, Q-12 |
| 5.0 | Choix de l'architecture IA | Décision A/B/C avec preuves 4.4–4.6 ; mise à jour ADR-002 à ADR-005 | ADR Accepted signés | À faire |
| 5.1 | Technical Design Document final | Modèle de données, API, jobs (bibliothèque de file PostgreSQL à évaluer), synchronisation, sécurité, déploiement isolé, observabilité | TDD revu | À faire |
| 6.0 | Implémentation | FastAPI, PostgreSQL, worker, React/Vite, Google Identity, Gmail API readonly ; puis pilote shadow et porte A | Application en pilote lecture seule | À faire |

## Préalables transverses (hors code)

1. Autorisation écrite de la direction pour le traitement IA des e-mails et documents réels (Q-32).
2. Paiement Workspace régularisé (Q-34) ; paramètre webhook restauré (Q-40) ; vérification des exécutions Studio (Q-44).
3. Atelier avec la référente : planchers (Q-26), vues (Q-27), relances (Q-28), résumés (Q-29), vocabulaire (Q-31), ~30 exemples.
4. Revue IT : hébergement, limites de ressources, accès Tailscale, sauvegarde, déclencheur de pause (Q-45).

## Contraintes permanentes

Aucune inférence GPU ni appel à l'Ollama partagé ; aucune connexion au serveur de production sans autorisation IT ; aucune écriture Gmail en V1 ; jeu figé `TEST-001…031` utilisé une seule fois, à la fin ; aucun ajustement de prompt sur ce jeu.
