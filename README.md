# MailFlow — Knowledge Base V1

**Version 1.1.3-draft.1 · 30 novembre 2026 · PENDING_HUMAN_VALIDATION** (1.0.0-draft.1 du 27/11/2026 ; 1.1.0-draft.1 Phase 4.1 ; 1.1.1-draft.1 Phase 4.2 ; 1.1.2-draft.1 Phase 4.2.1)

> **Phase 4.0–4.1 (30/11/2026) :** besoins de l'entretien avec la référente, audit Google et preuve de concept Workspace Studio intégrés. Point d'entrée : [docs/PHASE_4_0_4_1_COMPLETION_REPORT.md](docs/PHASE_4_0_4_1_COMPLETION_REPORT.md). Contraintes : aucune inférence sur le GPU partagé, Gmail en lecture seule en V1. Orientation IA cloud-primaire Google **proposée, non décidée** ; fournisseur (Studio / Vertex / hybride) non choisi.

> **Phase 4.2 (30/11/2026) :** corrections de la revue Codex et validation de sécurité hors ligne. Exigences V1 faisant foi : [docs/PRD.md §0](docs/PRD.md). Rapport : [docs/PHASE_4_2_COMPLETION_REPORT.md](docs/PHASE_4_2_COMPLETION_REPORT.md). KB 1.1.1-draft.1.

> **Phase 4.2.1 (30/11/2026) :** corrections ciblées de sécurité après la revue indépendante Codex de la Phase 4.2 (porte pré-inférence unique pour le runner et l'export, canonicalisation, entrées malformées, faux positifs), nature des besoins de résumé, regroupement des relances sur identité d'instance de demande. Rapport : [docs/PHASE_4_2_1_COMPLETION_REPORT.md](docs/PHASE_4_2_1_COMPLETION_REPORT.md). KB 1.1.2-draft.1. L'écran reste un candidat de benchmark, pas une couche de sécurité de production.

> **Phase 4.2.2 (30/11/2026) :** échappements littéraux décodés ou mis en attente avant inférence ; erreurs de validation sans contenu ; frontière « synthétique seulement » (registre de condensats revus, [benchmarks/synthetic_dataset_registry.json](benchmarks/synthetic_dataset_registry.json)) sur tous les points d'entrée d'inférence. Rapport : [docs/PHASE_4_2_2_COMPLETION_REPORT.md](docs/PHASE_4_2_2_COMPLETION_REPORT.md). KB inchangée (1.1.2-draft.1).

> **Clôture 4.2.2 et Phase 4.3 (30/11/2026) :** caractères de contrôle décodés mis en attente ; portée du registre figée. Paquet de connaissances Workspace Studio généré et validé hors ligne dans [workspace-studio/](workspace-studio/README.md) (non téléversé, non activé). Plan de la Phase 4.4 : [docs/PHASE_4_4_INTEGRATION_PLAN.md](docs/PHASE_4_4_INTEGRATION_PLAN.md). Exigences de sécurité restantes : [docs/PRODUCTION_SECURITY_REQUIREMENTS.md](docs/PRODUCTION_SECURITY_REQUIREMENTS.md). Rapports : [clôture 4.2.2](docs/PHASE_4_2_2_CLOSURE_REPORT.md), [Phase 4.3](docs/PHASE_4_3_COMPLETION_REPORT.md).

> **Phase 4.3.1 (01/12/2026) :** paquet Studio corrigé (aucun nom confidentiel dans les fichiers générés, contrôle sur chaque fichier, règles croisées, identifiants de demande séparés, consignes de priorité retirées des fichiers destinés au modèle) ; EDGE-30 aligné sur l'identité d'instance (référentiel 1.1.3-draft.1) ; plan 4.4 révisé ; [plan d'optimisation du paquet](docs/STUDIO_PACKAGE_OPTIMIZATION_PLAN.md). Rapport : [docs/PHASE_4_3_1_COMPLETION_REPORT.md](docs/PHASE_4_3_1_COMPLETION_REPORT.md).

> **Clôture 4.3 (01/12/2026) :** dernières corrections du paquet (notifications automatiques, documents illisibles, GLOS_027 omis) et guide de découverte de l'étape 1 de la Phase 4.4 : [docs/PHASE_4_4_STEP1_DISCOVERY_GUIDE.md](docs/PHASE_4_4_STEP1_DISCOVERY_GUIDE.md). Rapport : [docs/PHASE_4_3_CLOSURE_REPORT.md](docs/PHASE_4_3_CLOSURE_REPORT.md).

> **Préparation Phase 4.5 (01/12/2026) :** Gemini direct = candidat préféré (D50, Proposed). Recherche modèles et prix : [docs/GEMINI_MODEL_RESEARCH_20261201.md](docs/GEMINI_MODEL_RESEARCH_20261201.md) ; plan : [docs/PHASE_4_5_BENCHMARK_PLAN.md](docs/PHASE_4_5_BENCHMARK_PLAN.md) ; outillage hors ligne (transport simulé) et variantes de prompt reproductibles. Aucune inférence. Rapport : [docs/PHASE_4_5_PREP_COMPLETION_REPORT.md](docs/PHASE_4_5_PREP_COMPLETION_REPORT.md).

Référentiel de conception consolidé pour EXPERTISE SHOUL. Il ne s'agit ni d'un moteur exécutable ni d'une configuration de production approuvée. Aucun appel Gmail, Ollama, Google Cloud ou modification serveur n'a été effectué pour créer ce paquet.

## Démarrage

1. Lire `docs/BUSINESS_CONTEXT.md`, puis `docs/DECISION_LOG.md` et `docs/SOURCE_REFERENCE.md`.
2. Exécuter `python tools/validate_knowledge_base.py` (Python 3.10+, bibliothèque standard uniquement).
3. Pour préparer le PRD, lire `knowledge-base/taxonomy.json`, `priority_rules.json`, `classification_rules.json` et `open_questions.json`.
4. Utiliser `evaluation/email_test_dataset.json` pour concevoir des scénarios de développement, pas pour mesurer une précision réelle.
5. Faire valider la fiche `docs/VALIDATION_CHECKLIST.md` par les interlocuteurs concernés avant activation.

## Structure

| Ressource | Rôle |
|---|---|
| taxonomy.json | Catégories métier, sous-catégories, dimensions indépendantes, labels candidats |
| classification_rules.json | Candidats déterministes et heuristiques sémantiques non exécutables |
| priority_rules.json | Politique P1–P4, seuils non confirmés à null |
| business_glossary.json | Termes, observations et définitions à valider |
| sender_patterns.json | Familles et domaines rapportés, non authentifiés |
| extraction_patterns.json | Regex candidates et fixtures synthétiques |
| attachment_types.json | Stratégie documentaire conditionnelle et limites à fixer |
| edge_cases.json | Scénarios de régression et garde-fous |
| open_questions.json | Questions ouvertes, responsables et jalons |
| evaluation/email_test_dataset.json | 50 paraphrases de simulation + 33 cas annexes potentiellement chevauchants |
| docs/PRD.md | Exigences produit (0.2.0) |
| docs/ARCHITECTURE_DECISIONS.md | ADR-001 à ADR-010 |
| docs/DECISION_LOG.md | D01–D19 (historique) + registre consolidé D20–D43 |
| docs/GOOGLE_ECOSYSTEM_AUDIT_20261130.md | Workspace, Google Cloud, Studio, webhooks : constaté vs non fait |
| docs/ROADMAP.md | Phases 4.0 à 6.0 et statuts |
| docs/BENCHMARK_PLAN_PHASE_4_5.md | Plan de benchmark comparatif (non exécuté) |
| docs/STUDIO_KNOWLEDGE_PACKAGE_PROPOSAL.md | Paquet de connaissances Studio généré depuis Git (proposition) |
| benchmarks/reports/workspace-studio-20261130/ | Preuve de concept Studio (observée manuellement) |

## Confidentialité

Tout le paquet doit rester privé. Les sources PDF ne sont pas recopiées (elles peuvent contenir des identifiants réels). Les cinq JSON d'origine sont conservés octet pour octet dans `research/gemini-original/`, et exclus de Git par défaut. Les exemples dérivés sont paraphrasés et ne contiennent pas de corps de mail original ni de code OTP. Les domaines et noms d'organisations professionnels ne sont pas des identités vérifiées. Une revue de confidentialité reste requise avant transfert externe. Les données d'évaluation, journaux et fichiers de secrets sont exclus de Git. Ne jamais fournir la recherche brute à un agent de développement externe sans autorisation.

## Contrat d'utilisation par Claude Code

- La politique canonique est P1/P2/P3/P4; les anciennes valeurs ne sont que de la provenance.
- `production_enabled=false` n'est pas à changer automatiquement. Ne jamais transformer les phrases de règles en exécution aveugle.
- Les `compatible_categories` sont des indications de l'audit, pas des exclusions mutuelles; `CAT_A_QUALIFIER` est une sentinelle, non un domaine métier.
- Les règles, catégories, libellés et seuils restent des propositions; les données de la boîte n'ont pas été vérifiées via API.
- Les décisions de périmètre dans le decision log priment sur les recommandations Gemini antérieures. Ne pas ajouter de CRM, envoi, archivage, suppression, intégration Wexia ou portail.
- Ne pas exécuter de commande de déploiement ou d'inférence sur le serveur partagé sans autorisation.

Prochaine livraison recommandée : PRD V1 puis design technique et prototype d'évaluation, en local avec fixtures, sans accès Gmail réel dans un premier temps.

**Mise à jour 30/11/2026 :** prochaine étape recommandée = Phase 4.2 (revue indépendante et portabilité des correctifs de sécurité), en parallèle de l'atelier de validation avec la référente. Voir [docs/ROADMAP.md](docs/ROADMAP.md).
