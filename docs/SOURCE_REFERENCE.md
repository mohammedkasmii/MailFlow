# Références et provenance

Les identifiants source des JSON renvoient à `research/source_manifest.json`. Les pages sont les pages physiques PDF (1-indexées). Les observations Gmail sont rapportées par Gemini, non vérifiées sur les messages d'origine; les décisions proposées sont identifiées séparément.

| ID | Source | Sections utiles |
|---|---|---|
| A1 | Audit Messagerie Expertise - Google Gemini.pdf (21 p.) | pp.1–2 couverture; 3–7 catégories; 8–11 acteurs/demandes; 11–13 pièces; 14–15 répétitions; 15–17 références; 20–21 limites |
| A2 | Audit MailFlow V1.pdf (73 p.) | pp.1–5 inspection/arriéré/SMTP/hygiène; 6–30 simulation; 30–32 synthèse; 32–40 échanges sortants; 40–46 PJ; 46–53 risques; 54–73 référentiel partiel |
| A3 | MAILFLOW — Rapport de Diagnostic et Référentiel Métier (EXPERTISE SHOUL).pdf (35 p.) | pp.3–7 compteurs; 8–14 taxonomie/priorités/règles; 15–20 lexique/références/contexte/sécurité; 21–26 besoins/QA/questions; 27–32 cas; 33–35 annexes règles/regex/couverture |
| J1 | taxonomy.json original | 14 catégories, 53 sous-catégories |
| J2 | classification_rules.json original | RULE_001–014, motifs non testés |
| J3 | priority_rules.json original | P0–P3 (obsolète pour canon) |
| J4 | business_glossary.json original | GLOS_001–022 |
| J5 | sender_patterns.json original | Familles et organisations |
| S1 | Sortie commandes serveur | Matériel, OS, Docker, services, ports et RAM |
| S2 | Second relevé dans conversation | GPU, Ollama, Compose, stockage, vmstat, pression et ports candidats |
| DESIGN | Consolidation MailFlow | Propositions architecture, garde-fous, labels, évaluation |

A1 est le diagnostic initial retrouvé parmi les pièces jointes, distinct des deux PDF analysés ensemble par la suite. A3 déclare explicitement ne pas couvrir A1 ni les statistiques exactes 30/90 jours. A2 contient les travaux ultérieurs que A3 n'intègre pas. J1–J5 proviennent des JSON originaux, non du texte tronqué dans le PDF. Ils sont conservés en copies privées, avec hash.

## Utilisation par ressource

- Taxonomy : J1 enrichi par A1/A3 et lacunes A2; IDs ajoutés et critères révisés par consolidation.
- Rules : J2 conservé comme candidat, avec gardes-fous A1/A2/A3 et réévaluation des priorités; DET et HEUR supplémentaires proposés.
- Priority : A3 pp.12–13 et A2 simulation, rapprochement avec J3; pas de délais exécutables.
- Glossary : J4, complément SRV A1; observations contextuelles ne constituent pas normes.
- Sender : J5 + judiciaire A3; domaines non authentifiés; pas d'attribution de gmail.com à AXA.
- Extraction : A1 pp.15–16, A3 pp.16–17,33; regex proposées, exemples synthétiques indépendants de valeurs réelles du PDF. Date et références exigent validation contextuelle.
- Attachment : A2 pp.40–46 et A3 p.17; traitement conditionnel proposé; chiffres rapportés séparés de la politique.
- Dataset : A2 M01–M50 (pp.6–30), A3 EX-001–033 (pp.27–32). Résumés paraphrasés, labels de simulation et annotations canoniques candidates séparés. Overlap indicatif, aucune unicité garantie.
- Edge cases : A2 13 incidents, A3 contexte/risques; scénarios techniques supplémentaires identifiés DESIGN/S1.
- Questions : A3 pp.24–26, limitations des audits, décisions architecture et exploitation.

Aucun chiffre de précision, coût réel, fréquence globale par catégorie ni statut réel de dossier ne peut être déduit de ces sources. Aucun fichier PJ original ni Gmail ID n'est inclus. La validation automatisée du paquet ne valide pas les observations, les domaines, la sémantique ou les règles métier.

## Sources ajoutées le 30/11/2026 (Phase 4.0–4.1)

| ID | Source | Lue ? | Statut de preuve |
|---|---|---|---|
| MPR-20261128 | MailFlow Master Project Report (51 p., 28/11/2026) | Oui, intégralement (fourni en session, non stocké) | Synthèse de projet ; ses chiffres renvoient aux sources A1–A3, B1–B4, G1 |
| REV-A-20261130 | « MailFlow — Independent Architecture Review » (42 p., 30/11/2026) | Oui, intégralement (non stocké) | Recommandations EXTERNAL_REVIEW ; ses affirmations « vérifiées » sur les offres Google ne sont pas revérifiées ici |
| REV-B-20261128 | « Verification of a research report — Claude » (export de conversation, 29 p., 28/11/2026) | Oui ; schémas des pp. 8–9 non lisibles dans l'export | Recommandations EXTERNAL_REVIEW ; idem |
| INT-20261130 | Entretien de la référente messagerie à l'agence | Rapporté par le développeur (aucune transcription) | EMPLOYEE_CONFIRMED pour les besoins énoncés ; pas d'approbation direction |
| GWS-20261130 | Investigation Workspace / Admin Console / Google Cloud | Rapportée par le développeur | DEVELOPER_OBSERVED_CONFIGURATION ; non revérifiée dans cette phase |
| STUDIO-20261130 | Preuve de concept Workspace Studio + export « MailFlow - Studio TEST (1).pdf » (1 p., 4 lignes) | Oui | MANUALLY_OBSERVED_EXPERIMENT ; voir `benchmarks/reports/workspace-studio-20261130/` |

**Attribution des revues :** la demande de phase cite une revue « Sonnet 5.5 » et une revue « Claude Max ». Les documents eux-mêmes n'indiquent pas le modèle. REV-A et REV-B sont donc identifiées par titre et date ; leur correspondance avec ces noms n'est pas établie.

**Copies JSON Gemini (J1–J5) :** les cinq fichiers `gemini-code-*.json` fournis en session correspondent aux copies de `research/gemini-original/` ; le validateur confirme les hachages SHA-256 du manifeste.

## Source ajoutée en Phase 4.2

| ID | Source | Lue ? | Statut |
|---|---|---|---|
| CODEX-REVIEW-20261130 | Revue indépendante Codex des Phases 4.0–4.1 (« GO WITH CONDITIONS », 7 constats) | **Non** : document non fourni ; les 7 constats sont repris du résumé du demandeur | Constats traités dans PHASE_4_2_COMPLETION_REPORT.md |
| CODEX-REVIEW-4.2-20261130 | Revue indépendante Codex de la Phase 4.2 (« GO WITH CONDITIONS » pour la seule Phase 4.3 hors ligne ; 2 constats High, 2 Medium, 1 Low, 2 constats initiaux partiellement résolus) | **Partiel** : non jointe au message ; texte complet lu dans la transcription locale de la session Codex (`~/.codex/sessions/2026/11/30/`, message du 30/11/2026 21:59 UTC), non copié dans le dépôt | Constats traités dans PHASE_4_2_1_COMPLETION_REPORT.md |
| CODEX-REVIEW-4.2.1-20261130 | Revue indépendante Codex de la Phase 4.2.1 (3 constats : échappements littéraux High, exception de validation Medium, frontière synthétique des modes historiques High) | **Partiel** : constats résumés dans la demande Phase 4.2.2 ; texte complet non consulté | Constats traités dans PHASE_4_2_2_COMPLETION_REPORT.md |
| CODEX-REVIEW-4.2.2-20261130 | Revue indépendante Codex de la Phase 4.2.2 (NO GO de clôture : caractères de contrôle décodés ; registre : portée non figée ; GO pour la Phase 4.3 hors ligne) | **Oui** : texte complet joint à la demande ; non copié dans le dépôt | Constats traités dans PHASE_4_2_2_CLOSURE_REPORT.md |
| CODEX-REVIEW-4.3-20261130 | Revue indépendante Codex de la Phase 4.3 (GO clôture 4.2.2 ; NO GO paquet « assaini » ; 6 constats) | **Oui** : texte complet joint à la demande ; non copié dans le dépôt | Constats traités dans PHASE_4_3_1_COMPLETION_REPORT.md |

## Sources indisponibles dans le dépôt

| Source | État | Conséquence |
|---|---|---|
| A1, A2, A3 (PDF d'audit Gemini) | Absents du dépôt (privés, hachages seuls dans le manifeste) ; non relus dans cette phase | Les chiffres d'audit sont repris via le KB et le rapport maître, sans relecture des originaux |
| S1 (journal serveur) | Absent ; hachage seul | Données d'infrastructure reprises du KB et du rapport maître |
| Rapport « Deep Research » | Introuvable (déjà signalé par le rapport maître) | Aucune conclusion ne lui est attribuée |
| Prompts exacts Workspace Studio | Non exportés | Seuls taxonomie et noms de champs sont connus ; à capturer en Phase 4.3 |
| Captures de la console Google | Non fournies | Configuration rapportée, non revérifiée |
