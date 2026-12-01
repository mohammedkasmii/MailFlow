# Rapport de clôture — Phase 4.0 (consolidation) et 4.1 (référentiel et exigences)

> **Errata Phase 4.2 (30/11/2026).** Ce rapport est conservé tel quel ; il est corrigé par [PHASE_4_2_COMPLETION_REPORT.md](PHASE_4_2_COMPLETION_REPORT.md) : ADR-002 (cloud-primaire) et ADR-006 (faits → priorité) sont **Proposed**, pas Accepted ; seul Gmail → Gemini → Sheets a été testé dans Studio (registre : 4 classés, 1 bloqué) ; le regroupement des relances est désactivé et ne modifie pas les compteurs ; les besoins confirmés sont séparés des solutions proposées (PRD §0) ; les tests passent désormais dans l'encodage Windows par défaut. Le KB est en 1.1.1-draft.1.

**Date :** 30 novembre 2026 · **KB :** 1.1.0-draft.1 · **PRD :** 0.2.0
**Résultat :** documentation consolidée, traçable et validée structurellement. Aucune architecture IA de production n'est choisie. Aucune application n'est implémentée.

## 1. Périmètre et contraintes respectées

Travail 100 % local au dépôt. Aucun accès à Gmail, Google Cloud, Workspace Studio ou au serveur de production. Aucune inférence, aucun appel IA payant, aucun identifiant créé, aucune dépendance installée. Aucun artefact de benchmark historique ni jeu figé modifié. **Le dossier n'est pas un dépôt Git** : pas de statut Git, pas de commit. Une copie de sauvegarde des fichiers modifiés a été faite avant édition (hors dépôt, dossier temporaire de session).

## 2. Inventaire inspecté

`docs/` (PRD, contexte, journal, sources, checklist, rapport de validation) · `knowledge-base/` (9 JSON) · `research/` (manifeste, 5 JSON Gemini originaux) · `evaluation/email_test_dataset.json` · `benchmarks/` (sources, 9 fichiers de tests, données : 71 cas dont 31 figés, 30 défis, 14 Phase 3.1 ; rapports smoke, Phase 2, 3, 3.1) · 3 archives ZIP · `mailflow-gpu-benchmark.csv` · `tools/validate_knowledge_base.py`.

## 3. Sources

| Source | Statut |
|---|---|
| Rapport maître (MPR-20261128) | Lu intégralement (fourni en session) |
| Revue « MailFlow — Independent Architecture Review » (REV-A, 30/11) | Lue intégralement |
| Revue « Verification of a research report » (REV-B, 28/11) | Lue ; schémas pp. 8–9 illisibles dans l'export |
| JSON Gemini originaux J1–J5 | Lus ; hachages conformes au manifeste |
| Export Studio « MailFlow - Studio TEST (1).pdf » | Lu (4 lignes) |
| Entretien et investigation Google du 30/11 | Rapportés par le développeur dans la demande de phase |
| PDF d'audit Gemini A1–A3, journal serveur S1, rapport « Deep Research », prompts Studio exacts | **Manquants** — non relus, rien n'est inventé à leur sujet |

L'attribution des deux revues aux noms « Sonnet 5.5 » et « Claude Max » n'est pas établie par les documents.

## 4. Fichiers

**Créés (8) :**
`docs/ARCHITECTURE_DECISIONS.md` · `docs/GOOGLE_ECOSYSTEM_AUDIT_20261130.md` · `docs/ROADMAP.md` · `docs/BENCHMARK_PLAN_PHASE_4_5.md` · `docs/STUDIO_KNOWLEDGE_PACKAGE_PROPOSAL.md` · `docs/PHASE_4_0_4_1_COMPLETION_REPORT.md` · `benchmarks/reports/workspace-studio-20261130/STUDIO_POC_REPORT.md` · `benchmarks/reports/workspace-studio-20261130/observations.json`

**Modifiés (18) :**
`README.md` · `docs/PRD.md` · `docs/BUSINESS_CONTEXT.md` · `docs/DECISION_LOG.md` · `docs/SOURCE_REFERENCE.md` · `docs/VALIDATION_CHECKLIST.md` · `docs/VALIDATION_REPORT.txt` · les 9 JSON de `knowledge-base/` · `research/source_manifest.json` · `tools/validate_knowledge_base.py`

Toutes les modifications du KB sont additives (vérifié par comparaison automatique avec la sauvegarde) : aucun ID ni valeur existante supprimé ou modifié, hors champs de version et réponses partielles aux questions Q-01, Q-02, Q-08, Q-12, Q-14, Q-15.

## 5. Faits confirmés

- Workspace Business Standard, domaine `expertiseshoul.net`, 13 licences, Studio accessible (DEVELOPER_OBSERVED_CONFIGURATION).
- Projet `mailflow-expertise-shoul` : Gmail API activée, audience OAuth Internal, scope `gmail.readonly` sélectionné. Non fait : client OAuth, rappel, autorisation boîte, refresh token, facturation, Vertex AI.
- Correctif des 4 contre-exemples de sécurité Phase 3.1 **présent dans la source locale** (modifié après l'archive ZIP). Les 37 tests passent en mode UTF-8 ; 35/37 dans l'encodage Windows par défaut : 2 tests lisent un fichier sans `encoding="utf-8"`. Défaut du test, pas du code de sécurité.
- Les jeux synthétiques ne contiennent aucun cas explicite « arrêt de valeur » ni « accord irrévocable », ni d'étiquette de sous-catégorie.

## 6. Résultats expérimentaux observés (manuellement)

Studio W2 : JSON valide 4/4, catégorie expérimentale 4/4, action 4/4 ; injection explicite bloquée 1/1 sans ligne produite. n = 4 : borne inférieure 95 % ≈ 47 %. Identifiant de message vide dans Sheets ; usage incohérent de null/false ; taxonomie expérimentale sans les vues prioritaires. Détails : [STUDIO_POC_REPORT.md](../benchmarks/reports/workspace-studio-20261130/STUDIO_POC_REPORT.md).

## 7. Exigences confirmées par la référente (EMPLOYEE_CONFIRMED)

Classement automatique · organisation par catégorie · priorisation · résumés courts en français · détection des PJ · analyse et résumé documentaires si possible · compteurs de travail par catégorie · identification des relances répétées · **Devis toujours prioritaires** · vues Devis, Arrêts de valeur, Accords irrévocables · exclusions : attribution de travail, missions, approbations financières, réponses automatiques, CRM, intégration directe V1.

**Modifications du référentiel :** vues `employee_focus_views` rattachées aux IDs existants (aucun nouvel ID) ; dimensions importance métier, états de tri et d'analyse, résumés, analyse documentaire requise, groupe de relances ; planchers candidats **désactivés** (devis P2 ; deux autres à null) ; politique faits → priorité ; regroupement des relances ; signal « Sans réponse » candidat ; règle `HEUR_REMINDER_GROUPING` ; gestion des blocages de sécurité fournisseur ; traitement documentaire progressif ; EDGE-30 à 37 ; GLOS_024 à 027 ; Q-26 à Q-45 ; correspondance indicative de la taxonomie Studio. Validateur étendu : 1 336 contrôles PASS ; un test par mutation confirme que 4 erreurs injectées sont détectées.

## 8. Recommandations d'architecture

| ADR | Statut |
|---|---|
| ADR-001 Aucune inférence GPU partagée en V1 | Accepted (remplace D13) |
| ADR-002 IA cloud-primaire Google | Accepted (orientation) |
| ADR-003 / 004 / 005 Studio / Vertex direct / hybride | Proposed / Pending Validation |
| ADR-006 Faits puis politique | Accepted (principe) |
| ADR-007 Gmail lecture seule en V1, libellés reportés | Accepted / Proposed |
| ADR-008 Analyse documentaire progressive | Accepted (orientation) |
| ADR-009 Aucune attribution dans MailFlow | Accepted |
| ADR-010 Synchronisation Gmail indépendante | Accepted |

Registre complet D20–D43 : [DECISION_LOG.md](DECISION_LOG.md).

## 9. Historique préservé

D01–D19 et PRD-D01–D11 conservés tels quels, remplacements explicites dans le registre. Texte v0.1.0 du PRD conservé, révisions marquées « 0.2.0 ». Sections 1–8 de BUSINESS_CONTEXT conservées, amendées par §9. Signal P3 « Devis initial » conservé avec note de tension. Benchmarks Phase 1–3.1, archives ZIP, jeux de données, CSV GPU et originaux Gemini non modifiés.

## 10. Hypothèses non vérifiées

Volume 50–200 e-mails/jour · inclusion de Studio dans l'abonnement pour un usage soutenu · existence et comportement d'un plafond de dépenses Vertex AI · tarifs Gemini cités par les revues · exemption de vérification OAuth pour l'audience Internal · persistance du scope · absence d'allowlist d'URL webhook en Business Standard · équivalence « accord irrévocable » = lettre irrévocable, « arrêt de valeur » = arrêt des valeurs · résolution du paiement Workspace.

## 11. Contradictions et divergences

Rapport maître vs dépôt (correctif de sécurité) · trois estimations de coût cloud non comparables · tarif Flash 1,50/9,00 USD (REV-A oui, REV-B non) · durée du pilote (5–10 j / ≥ 15 j / 15–20 j) · page Statistiques · couche locale future · Wexia vs Workday · plancher devis P2 vs signal P3 « Devis initial » · collision d'identifiants Studio TEST-00x / jeu figé TEST-0xx. Détail : DECISION_LOG.

## 12. Bloquants de sécurité et techniques

1. Revue indépendante des 4 correctifs de sécurité + portabilité des tests (Q-43).
2. Écran de secrets pré-inférence impossible avec Studio dans la configuration constatée (Q-39) — limitation matérielle de l'option A.
3. Identifiant de message Studio non vérifié (Q-37) ; webhook non authentifié, entrée sécurisée non définie (Q-38).
4. Autorisation écrite du traitement IA réel (Q-32) ; facturation et plafond (Q-33) ; client OAuth (Q-35).
5. Paiement Workspace (Q-34, échéance possible 7/12) ; paramètre webhook à restaurer (Q-40) ; contrôle des exécutions Studio (Q-44).
6. Revue sécurité du serveur partagé (Q-45) ; jeu étiqueté par la référente (Q-11) ; seuils P1/P2 (Q-26).

## 13. Prochaine tâche recommandée

**Phase 4.2**, hors ligne : rendre les tests de sécurité portables (`encoding="utf-8"`), obtenir la revue indépendante des 4 correctifs, ajouter les contre-exemples manquants (secrets dans noms de PJ, nouveaux formats de jeton) et un validateur de preuves avec normalisation typographique contrôlée. **En parallèle, côté agence (sans code) :** confirmer le paiement Workspace avant le 7/12, restaurer le paramètre webhook, puis tenir l'atelier de validation (Q-26 à Q-31) avec la référente.
