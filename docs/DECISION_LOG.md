# Journal des décisions — 1.0.0-draft.1

Statuts : **CONFIRMED_SCOPE** = décision exprimée dans le projet; **PROPOSED** = choix de conception à approuver; **OPEN** = non résolu. Aucun statut n'autorise de déploiement.

| ID | Statut | Décision / justification |
|---|---|---|
| D01 | CONFIRMED_SCOPE | Une application autonome, une boîte Gmail, 2–5 employés; coexistence Gmail. |
| D02 | CONFIRMED_SCOPE | V1 classification/priorisation, labels seulement; aucun envoi, archive, suppression, validation métier ou Wexia. |
| D03 | CONFIRMED_SCOPE | Serveur agence existant, aucun impact sur services; agence propriétaire de facturation Google si utilisée. |
| D04 | PROPOSED | Conserver les 14 IDs Gemini, ajouter cinq catégories manquantes (judiciaire, réforme, automatique/sécurité, information, admin interne), enrichir sous-catégories; CAT_A_QUALIFIER fallback. |
| D05 | PROPOSED | Canon P1 urgent, P2 important, P3 normal, P4 information; ancien P0 devient P1 + flag direction si pertinent; les autres codes se réévaluent sémantiquement. |
| D06 | OPEN | Seuils relances 2/3, âge 48h, HIFAD 48h, CID 3 jours, seuil contradictoire : pas de valeurs exécutables sans validation. |
| D07 | PROPOSED | Classification message avec contexte de thread; conserver direction, priorités réception/actuelle, références multiples; aucun statut de traitement inféré du seul lu/envoyé. |
| D08 | PROPOSED | Compatibilités de catégories non exclusives; intention/document/action/revue indépendants. |
| D09 | PROPOSED | Règles déterministes candidates OTP/DSN/OmegaFlow informatif/réponse DSN; autres règles heuristiques. Aucun candidat déclaré validé. |
| D10 | PROPOSED | Label namespaced `MailFlow/`; label de revue `MailFlow/A-Verifier`; P1 visible indépendamment de la revue. |
| D11 | PROPOSED | Lecture seule d'abord; 30 jours + non lus pertinents, historique ciblé, curseur et jobs durables; ne pas ingérer brouillons/spam/corbeille par défaut. |
| D12 | PROPOSED | PJ metadata → contexte → extraction locale PDF/Excel si besoin → OCR conditionnel/revue. Pas d'upload binaire externe, pas d'expertise visuelle automatique. |
| D13 | PROPOSED | Local-first à benchmarker, adaptateurs AI Mock/Ollama/Gemini, cloud désactivé tant qu'aucune approbation. |
| D14 | PROPOSED | FastAPI, React TS, PostgreSQL, worker, Compose isolé; pas de dépendance Wexia. |
| D15 | OPEN | Autorisation GPU, fenêtre de tests, monitoring en pointe, sauvegardes, accès, authentification et politique réseau. |
| D16 | PROPOSED | 50 paraphrases + 33 annexes séparées, aucune note de vérité terrain; collecter jeu humain indépendant 300–500 messages proposé. |
| D17 | PROPOSED | Les corrections manuelles sont prioritaires et versionnées; gestion explicite des conflits de labels à valider. |
| D18 | OPEN | Accès Workspace, traitement données personnelles, rétention, conditions Cloud, commercial et critères QA. |
| D19 | PROPOSED | Conserver sources originales hors Git; pas de PDF brut dans ZIP; manifest SHA-256, sources citées. |

## Divergences résolues / encore ouvertes

- A3 propose 9 catégories, J1 en propose 14; le canon draft en contient 19 (dont une sentinelle). Pas une décision agence.
- A3 et simulation A2 utilisent P1–P4, J3 P0–P3. Les champs `legacy_priority_text` et `migration` servent uniquement à tracer l'ancienne sémantique. Les priorités candidates ont été réévaluées, pas décalées mécaniquement.
- A3 ne rapporte aucune ouverture de PJ; A2 ultérieur rapporte un test ciblé sur 10 pièces et 50 mails avec PJ. Les résultats sont des observations déclarées, non des logs. Le test 7/10 présente une incohérence de détail.
- A3 qualifie certains motifs « prêts »; aucun test machine/humain reproductible n'est fourni. Les candidats restent désactivés.
- Le draft initial mentionne suppression de brouillon; ce n'est pas autorisé par MailFlow. Remédiation IT séparée.
- Les audits ne confirment pas que toutes les notifications OmegaFlow sont informatives; l'origine système n'est pas la priorité.

---

# Registre consolidé des décisions et preuves — Phase 4.0–4.1 (30/11/2026)

Les lignes D01–D19 ci-dessus sont conservées telles quelles (historique). Les décisions ci-dessous les complètent ou les remplacent explicitement (colonne « Remplace »). Détails d'architecture : [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md). Sources : [SOURCE_REFERENCE.md](SOURCE_REFERENCE.md).

Statuts : **Accepted** · **Proposed** · **Pending Validation** · **Superseded**. Provenance : EMPLOYEE_CONFIRMED, OWNER_CONFIRMED, OBSERVED_IN_MAILBOX_AUDIT, MEASURED_EXPERIMENT, MANUALLY_OBSERVED_EXPERIMENT, DEVELOPER_OBSERVED_CONFIGURATION, EXTERNAL_REVIEW, PROPOSED.

| ID | Décision | Date | Source | Statut | Raison | Dépendances | Validation requise | Remplace |
|---|---|---|---|---|---|---|---|---|
| D20 | Une référente principale, 1–2 intervenants rares | 27/11 | PRD-D01 (C1) | Accepted | Cadrage demandeur, reconfirmé le 30/11 | — | — | D01 (2–5 employés) |
| D21 | Besoin : voir le nombre de demandes à traiter dans Devis, Arrêts de valeur, Accords irrévocables, facilement accessibles. Solution (vues dans la navigation, compteurs) : proposée | 30/11 | INT-20261130 (EMPLOYEE_CONFIRMED pour le besoin) ; PROPOSED pour la solution | Besoin : Accepted ; solution : Proposed (révisé 4.2) | Demande explicite de la référente | D22 | Maquette | — |
| D22 | Vues rattachées aux IDs existants (CAT_DEVIS ; CAT_REFORME_ECONOMIQUE/SUB_ARRET_VALEURS ; CAT_FORFAIT_QUITTANCE/SUB_LETTRE_IRREVOCABLE_EPAVE), aucun nouvel ID | 30/11 | PROPOSED | Pending Validation | Éviter de dupliquer la taxonomie canonique | — | Q-27 | — |
| D23 | Importance métier séparée de l'urgence, de l'action requise et du tri | 30/11 | INT (besoin) + PROPOSED | Besoin EC-08 : Accepted ; séparation importance/priorité : Proposed (révisé 4.2.1 ; était « Accepted (principe) », incohérent avec MF-029 V1-P) | « Devis toujours prioritaire » ≠ « tout devis P1 » | ADR-006 | — | — |
| D24 | Plancher candidat devis actif à traiter = P2, P1 sur signaux réels ; désactivé | 30/11 | PROPOSED | Pending Validation | Traduire l'importance sans faux P1 | D23 | Q-26 | Signal P3 « Devis initial » (priority_rules) : en tension, conservé |
| D25 | Planchers Arrêt de valeur / Accord irrévocable = null (proposition atelier P2) | 30/11 | PROPOSED | Pending Validation | Non validés par la référente | D22 | Q-27 | — |
| D26 | Besoin : identifier les relances répétées. Solution : regroupement **désactivé**, seulement sur identité d'instance de demande validée (ni le même fil, ni la paire référence + type ne suffisent ; un devis modifié est une autre demande), sans effet sur compteurs ni priorité ; rafale ≠ urgence ; chaque e-mail original accessible | 30/11 | INT (besoin, EMPLOYEE_CONFIRMED) + PROPOSED (solution) | Besoin : Accepted ; solution : Proposed (durcie 4.2, révisé 4.2.1) | Difficulté n°1 de la référente : relances à quelques minutes | ADR-010 | Q-28 | Précise D06 |
| D27 | Besoins : résumé court en français de chaque e-mail (exigence rapportée, EC-05) ; résumé des documents joints (capacité demandée sous réserve de faisabilité, EC-07). Solution (résumés distincts, preuves, format, moment de génération) : proposée | 30/11 | INT (EMPLOYEE_CONFIRMED pour le besoin, rapporté par le développeur) | Résumé e-mail : besoin Accepted ; résumé documentaire : besoin Accepted, faisabilité Pending Validation (Phase 4.6) ; solution et format : Proposed (révisé 4.2.1) | Comprendre vite les demandes | ADR-008 | Q-29 | — |
| D28 | Analyse documentaire progressive, sélective, à la demande ; jamais de décision financière | 30/11 | INT + EXTERNAL_REVIEW | Approche progressive : Proposed (politique de traitement, faisabilité non démontrée ; révisé 4.2.1, était « Accepted (orientation) ») ; aucune décision financière : Accepted (MF-026) | Besoin + coût/risque maîtrisés | ADR-008 | Phase 4.6, Q-41 | Étend D12 |
| D29 | Pas d'attribution de travail dans MailFlow | 30/11 | INT (EMPLOYEE_CONFIRMED) | Accepted | Attribution faite dans l'application métier | — | Q-30 (nom de l'outil) | Confirme D02 |
| D30 | Aucune inférence GPU/Ollama partagé en V1 ; abstraction conservée | 30/11 | G1 (MEASURED) + EXTERNAL_REVIEW + contrainte Wexia | Accepted | Risque Wexia ; gain financier minime | — | — | D13 (local-first) |
| D31 | IA cloud-primaire Google | 30/11 | EXTERNAL_REVIEW + GWS | Proposed / Pending Validation (révisé 4.2 ; était Accepted) | Simplicité, écosystème confirmé | D30 | Q-32, Q-33 | Routage R0–R5 du rapport maître |
| D32 | Workspace Studio = candidat A | 30/11 | STUDIO (MANUALLY_OBSERVED) | Proposed / Pending Validation | Seul Gmail → Gemini → Sheets testé ; registre W2 : 5 messages = 4 classés, 1 bloqué sécurité, 0 échec opérationnel observé ; webhook, ID, entrée sécurisée, quotas non vérifiés (révisé 4.2) | ADR-010 | Q-36 à Q-41 | — |
| D33 | Vertex AI direct = candidat B | 30/11 | EXTERNAL_REVIEW | Proposed / Pending Validation | Contrôle programmatique | D31 | Q-32, Q-33 | — |
| D34 | Hybride Studio + Vertex = candidat C ; aucun contournement d'un blocage sécurité | 30/11 | PROPOSED | Pending Validation | Bloqué par l'écran pré-inférence | D32, D33 | Q-39 | — |
| D35 | Faits puis politique : le modèle extrait, Python décide la priorité | 30/11 | EXTERNAL_REVIEW + PROPOSED ; preuve partielle seulement (garde-fou synthétique in-sample Phase 2–3, 2/4 manipulations Phase 3.1) | Proposed — principe non validé (révisé 4.2 ; était Accepted) | Architecture complète jamais benchmarkée | — | Seuils : Q-02, Q-26 | Priorité décidée par le modèle (schémas Phase 1–3.1) |
| D36 | Gmail lecture seule en V1 ; libellés reportés après pilote | 30/11 | GWS + EXTERNAL_REVIEW | Accepted (lecture seule) ; libellés Proposed | Surface de risque réduite | ADR-007 | Q-35 ; porte B | D10/D11 partiel ; MF-018 « M/C » |
| D37 | Synchronisation Gmail API indépendante ; un fournisseur IA n'est jamais la seule source de visibilité | 30/11 | STUDIO TEST-006 (MANUALLY_OBSERVED) | Accepted | Blocage silencieux possible | — | — | — |
| D38 | Interface centrée conversation, classification au niveau message ; un message informatif récent ne masque pas une demande urgente non triée | 30/11 | EXTERNAL_REVIEW + INT | Proposed | Travail réel par conversation | D26 | Prototype UI | Liste centrée message (PRD 0.1.0 §7) |
| D39 | Aperçu texte brut par défaut ; HTML riche reste dans Gmail | 30/11 | EXTERNAL_REVIEW | Proposed | Supprime la classe XSS principale | — | — | Aperçu HTML assaini (rapport maître §26) |
| D40 | Portes de validation en deux temps (A : lecture seule ; B : écritures) | 30/11 | EXTERNAL_REVIEW | Proposed | P1 ≥ 98 % non démontrable avec 300–500 labels | — | Direction | Porte unique P1 ≥ 98 % / macro-F1 ≥ 85 % (PRD §13.2) |
| D41 | Contre-exemples de sécurité Phase 3.1 : corrigés dans la source locale ; bloquants jusqu'à revue indépendante | 30/11 | MEASURED (37/37 en UTF-8 ; 35/37 en encodage Windows par défaut ; Phase 4.2 : 77/77 dans les deux modes) | Pending Validation (Codex : 4 contre-exemples passent ses tests indépendants ; nouvelles fuites relevées par la revue 4.2, corrigées en 4.2.1, à revoir — D46) | Correctif postérieur à l'archive ZIP ; tests non portables | — | Q-43 | Rapport maître « completion not confirmed » |
| D42 | Git reste la source canonique ; Drive/Compétences = copies générées et versionnées | 30/11 | PROPOSED | Proposed | Éviter une politique métier non versionnée | D32 | Phase 4.3 | — |
| D43 | Terminologie « Trié / Reporté » proposée à la place de « Traité / En attente » | 30/11 | EXTERNAL_REVIEW | Pending Validation | « Traité » évoque un dossier résolu | — | Q-31 | Libellés PRD 0.1.0 §6.4 |

## Divergences relevées le 30/11/2026

- **Rapport maître vs dépôt local :** le rapport (28/11) indique que la correction des quatre contre-exemples n'est pas confirmée. Le dépôt contient `security_candidate.py` et `SECURITY_ANALYSIS.md` modifiés à 15:06–15:07 le 28/11, après l'archive `MailFlow-Phase3.1-Review.zip` (14:54). Les 37 tests passent en mode UTF-8 ; 2 échouent en encodage Windows par défaut (`read_text()` sans `encoding=` dans le test, pas dans le code de sécurité). Les deux observations sont conservées.
- **Coûts cloud :** trois estimations non mesurées et non comparables (rapport maître, REV-A, REV-B). Tarif Flash 1,50/9,00 USD confirmé par REV-A, absent selon REV-B.
- **Durée du pilote shadow :** 5–10 jours (rapport maître) ; 15 jours ouvrés min. / 3–4 semaines (REV-A) ; 15–20 jours ouvrés ou ≥ 150 P1 arbitrés (REV-B).
- **Page Statistiques :** à retirer en V1 (REV-A) ; réservée à la direction (REV-B).
- **Couche locale future :** TF-IDF/régression logistique (REV-A) ; EmbeddingGemma + classifieur (REV-B).
- **Wexia / Workday :** nom de l'application métier à confirmer (Q-30).
- **Identifiants de test :** les cas Studio TEST-001…006 n'ont aucun lien avec le jeu figé TEST-001…031 ; préfixe `STUDIO-` imposé à l'avenir.

## Révisions Phase 4.2 (30/11/2026) — revue Codex « GO WITH CONDITIONS »

La revue Codex elle-même n'a pas été fournie dans le dépôt ; ses sept constats ont été transmis par le demandeur. Les cellules ci-dessus portent la mention « révisé 4.2 » et conservent l'ancien statut.

| Constat | Correction | Lignes / fichiers |
|---|---|---|
| 1 | Cloud-primaire : Accepted → Proposed / Pending Validation ; contrainte « aucun GPU partagé » maintenue seule | D31, ADR-002 |
| 2 | Faits → priorité Python : principe proposé ; les benchmarks antérieurs ne valident pas l'architecture complète | D35, ADR-006, `priority_rules.json → facts_then_policy.evidence_status` |
| 3 | Besoin confirmé séparé de la solution proposée (vues, compteurs, regroupement, résumés) | D21, D26, D27, PRD §0, `need_vs_solution` |
| 4 | HEUR_REMINDER_GROUPING durci, désactivé, sans P2 par défaut, sans effet sur compteurs | D26, `classification_rules.json`, `priority_rules.json`, EDGE-30, EDGE-38–40 |
| 5 | Contrat d'exigences V1 unique faisant foi | PRD §0 |
| 6 | Studio : seul Gmail → Gemini → Sheets testé ; registre de tous les messages | D32, ADR-003, rapport Studio, observations.json |
| 7 | Lectures de fichiers sans encodage explicite dans les tests | `test_phase31_security_review.py` |

| ID | Décision | Date | Source | Statut | Raison | Dépendances | Validation requise | Remplace |
|---|---|---|---|---|---|---|---|---|
| D44 | Écran de sécurité candidat étendu (indices FR/EN, jetons d'accès, clés API, Basic, JWT, PEM, blocs opaques, jetons coupés) ; entrées non prises en charge ou obfusquées → revue sans inférence | 30/11 | MEASURED (suite de régression 4.2, données fictives) | Superseded by D46 (la revue Codex 4.2 a reproduit 6 nouvelles fuites et 2 faux positifs) | 14 fuites vers le modèle mises en évidence sur l'ancien écran | D41 | Revue Codex | — |
| D45 | Aucun mécanisme non validé (regroupement, planchers) ne modifie compteurs ou priorité ; contrôlé par le validateur | 30/11 | PROPOSED | Accepted (garde-fou de conception) | Constat Codex 4 | — | — | — |

## Révisions Phase 4.2.1 (30/11/2026) — revue indépendante Codex de la Phase 4.2

Revue lue dans la transcription locale de la session Codex (non jointe au message ; non copiée dans le dépôt). Détail et preuves : [PHASE_4_2_1_COMPLETION_REPORT.md](PHASE_4_2_1_COMPLETION_REPORT.md).

| Constat Codex | Correction | Lignes / fichiers |
|---|---|---|
| High — fuites de l'écran (clé API courte, Basic/Bearer courts, indice français encodé HTML, accents décomposés, second identifiant court) | Canonicalisation (HTML, NFKC, invisibles) ; indicateurs explicites sans longueur minimale ; contrôle de la requête sérialisée finale | D46, `security_candidate.py`, `request_gate.py` |
| High — export des prompts | L'export passe par la même porte que le runner ; enregistrements retenus sans contenu | D46, `payload_export.py` |
| Medium — faux positifs (référence de dossier, nom de PJ) | Plus de suppression silencieuse : référence étiquetée conservée, contenu opaque non vérifié → revue humaine sans modification | D46 |
| Medium — entrées malformées | Mise en attente sans contenu ; erreurs de validation sans valeurs | D46, `dataset.py`, `runner_v2.py` |
| Low — libellés de version | Référentiel 1.1.2-draft.1 partout ; contrôle étendu | `check_docs_consistency.py` |
| Partiel 3 — besoins vs solutions | Résumé e-mail = exigence rapportée ; résumé documentaire = capacité sous réserve de faisabilité ; statuts D23, D27, D28, ADR-008 alignés sur le PRD | PRD §0.1, §6.6 ; D23, D27, D28 |
| Partiel 4 — relances | Identité d'instance de demande validée requise ; devis modifié = autre demande | D47, D26, `classification_rules.json`, `priority_rules.json`, EDGE-41–43 |

| ID | Décision | Date | Source | Statut | Raison | Dépendances | Validation requise | Remplace |
|---|---|---|---|---|---|---|---|---|
| D46 | Une seule porte pré-inférence pour le runner et l'export : frontière (types), canonicalisation (dont échappements littéraux, 4.2.2), indicateurs explicites sans longueur minimale, contrôle de la requête finale, mise en attente sans contenu ; contenu opaque non vérifié → revue humaine, jamais supprimé en silence | 30/11 | MEASURED (suite 4.2.1, données fictives) | Pending Validation | Constats Codex High/Medium reproduits avant correction | D41, D44 | Revue Codex | D44 |
| D47 | Regroupement des relances seulement sur identité d'instance de demande validée ; même fil, même référence et même type ne suffisent pas ; nouvelle version → séparé ; reste désactivé et sans effet sur compteurs ni priorité | 30/11 | EXTERNAL_REVIEW + PROPOSED | Proposed (désactivé) | Contre-exemple Codex : devis modifié sur le même dossier | D26, D45 | Q-28, atelier référente | Règle 4.2 de D26 |

## Révisions Phase 4.2.2 (30/11/2026) — revue indépendante Codex de la Phase 4.2.1

Constats transmis par le demandeur (résumé dans la demande Phase 4.2.2). Détail et preuves : [PHASE_4_2_2_COMPLETION_REPORT.md](PHASE_4_2_2_COMPLETION_REPORT.md).

| Constat Codex | Correction | Fichiers |
|---|---|---|
| High — séquences d'échappement littérales (`api_key`, `vérification`) envoyées au modèle et exportées | Décodage borné des échappements `\uXXXX`, `\UXXXXXXXX`, `\xXX` (avec barres obliques multiples et imbrication HTML) dans la canonicalisation et dans le contrôle de la requête finale ; formes non décodées, invalides ou trop imbriquées → mise en attente | D46, `security_candidate.py` |
| Medium — identifiant de cas dans une exception de validation | Erreurs par position (`case[n]`) uniquement ; identifiants restreints à un code court ; JSON illisible sans citation ; erreurs d'export et de rejeu par position | `dataset.py`, `runner_v2.py`, `payload_export.py`, `replay.py`, `cli.py` |
| High (architecture) — modes historiques et `--dataset-path` acceptent n'importe quel fichier | Frontière « synthétique seulement » : registre de condensats SHA-256 revus, vérifié sur les octets analysés, avant toute requête, pour chaque point d'entrée | D48, `synthetic_boundary.py`, `synthetic_dataset_registry.json`, `runner.py`, `runner_v2.py`, `cli.py` |

| ID | Décision | Date | Source | Statut | Raison | Dépendances | Validation requise | Remplace |
|---|---|---|---|---|---|---|---|---|
| D48 | Inférence de benchmark seulement sur un jeu de données dont le condensat SHA-256 des octets analysés est inscrit au registre revu pour ce point d'entrée et ce type ; refus avant toute requête ; ni nom de fichier ni champ auto-déclaré ne valent preuve ; inscription = modification revue du registre et de la liste figée des tests | 30/11 | EXTERNAL_REVIEW + MEASURED (suite 4.2.2, données fictives) | Pending Validation | Constat Codex : modes historiques capables d'envoyer des entrées non filtrées | D46, NF-13 | Revue Codex | — |

## Clôture Phase 4.2.2 et Phase 4.3 (30/11/2026) — revue Codex de la Phase 4.2.2

Revue fournie par le demandeur. Détail : [PHASE_4_2_2_CLOSURE_REPORT.md](PHASE_4_2_2_CLOSURE_REPORT.md), [PHASE_4_3_COMPLETION_REPORT.md](PHASE_4_3_COMPLETION_REPORT.md).

| Constat Codex | Correction | Fichiers |
|---|---|---|
| High — caractères de contrôle décodés (`api_key\u0000=…`, `api_key\u0008=…`) envoyés au fournisseur et exportés | Tout caractère de contrôle C0/C1 ou DEL (hors tabulation, saut de ligne, retour chariot), brut ou décodé, et tout U+FFFD produit par le décodage → mise en attente ; contrôle répété sur la requête sérialisée | D46, `security_candidate.py` |
| Low — portée du registre non figée | Chaque combinaison (condensat, type, point d'entrée) est figée dans `REVIEWED_SCOPES` et dans le test ; condensats en double et portée non revue refusés au chargement | D48, `synthetic_boundary.py`, `synthetic_dataset_registry.json` |
| Comptes erronés du rapport 4.2.2 | 7 appels (et non 8) ; 9 fichiers ajoutés (et non 8) | `PHASE_4_2_2_COMPLETION_REPORT.md`, `phase4_2_2/TEST_RESULTS.md` |

| ID | Décision | Date | Source | Statut | Raison | Dépendances | Validation requise | Remplace |
|---|---|---|---|---|---|---|---|---|
| D49 | Paquet de connaissances Workspace Studio = artefact **généré** depuis Git par `tools/build_studio_package.py` (déterministe, haché, validé hors ligne) ; contrat de sortie « faits d'abord » sans priorité ; domaines et noms d'organisations expurgés ; non téléversé, non activé | 30/11 | PROPOSED + EXTERNAL_REVIEW (revue 4.2.2 : GO pour 4.3 hors ligne) | Proposed | D42 mis en œuvre hors ligne ; Studio reste un candidat (ADR-003) | D42, ADR-003, ADR-006 | Revue Codex ; expériences Phase 4.4 (E7, E8) | — |

## Phase 4.3.1 (01/12/2026) — revue Codex de la Phase 4.3

Revue fournie par le demandeur. Détail : [PHASE_4_3_1_COMPLETION_REPORT.md](PHASE_4_3_1_COMPLETION_REPORT.md).

| Constat Codex | Correction | Fichiers |
|---|---|---|
| High — noms d'organisations bruts dans `MANIFEST.json` ; manifeste exclu du contrôle | Liste interne `tools/confidential/studio_redaction_map.json` (jamais copiée) ; libellés anonymes stables ; contrôle de confidentialité sur **chaque** fichier généré ; systèmes nommés et codes d'organisation exclus en attente d'autorisation | D49, `build_studio_package.py`, `validate_studio_package.py` |
| High — plan 4.4 circulaire, preuve par absence dans la sortie | Séquence en 6 étapes ; preuve structurelle + preuve d'observation de l'entrée réellement transmise ; issues réussite / échec / non concluant / arrêt ; règle de rejet de Studio au profit de Gemini direct | `PHASE_4_4_INTEGRATION_PLAN.md` |
| Medium — EDGE-30 (même dossier + même type) | EDGE-30 et EDGE-40 exigent l'identité d'instance de demande validée ; contrôle ajouté au validateur du référentiel | `edge_cases.json` (1.1.3-draft.1) |
| Medium — EX-01 et EX-09 contraires à la règle de revue | Revue humaine `ATTACHMENT_CONTENT_NEEDED` quand le document doit être lu ; règles croisées vérifiées | `authoring/examples.json`, validateur |
| Medium — identifiants de demande mélangés | `request_identifiers` : `current`, `superseded`, `related_historical` ; jamais suffisants pour regrouper | schéma, compétence, exemples |
| Low — recommandations P1–P4 dans les consignes destinées au modèle | Consignes de priorité déplacées vers `BACKEND_PRIORITY_POLICY_PROPOSED.md` (non destiné au modèle) ; référentiel canonique inchangé | générateur |

## Clôture 4.3 et préparation de la Phase 4.5 (01/12/2026)

Revue Codex de clôture de la Phase 4.3 : GO avec conditions (EX-17, Q3 du guide, nombre d'exemples) → corrigé. Détail : [PHASE_4_5_PREP_COMPLETION_REPORT.md](PHASE_4_5_PREP_COMPLETION_REPORT.md).

| ID | Décision | Date | Source | Statut | Raison | Dépendances | Validation requise | Remplace |
|---|---|---|---|---|---|---|---|---|
| D50 | Gemini direct = **candidat d'architecture préféré** ; Workspace Studio reste provisoire tant que ses frontières de sources et d'entrée ne sont pas démontrées ; architecture de production **non décidée** | 01/12 | EXTERNAL_REVIEW (revue Codex) + PROPOSED + décision du demandeur | Proposed | MailFlow construit, filtre et journalise lui-même la requête ; sortie structurée par schéma documentée | ADR-002 à ADR-005, D32–D34 | Benchmark Phase 4.5, revue Codex, décision Phase 5.0 | — |
