# Politique de priorité MailFlow proposée — non destinée au modèle

> Paquet MailFlow Studio 0.1.0-draft.1 · référentiel 1.1.3-draft.1 · fichier généré par `tools/build_studio_package.py`, ne pas modifier à la main. Sources : `knowledge-base/priority_rules.json` (e41a834c7662); `knowledge-base/classification_rules.json` (2f95f1595669); `knowledge-base/edge_cases.json` (ba6763a929e7). Statut : propositions en attente de validation humaine, non activées en production.

**Ne pas téléverser ; ne pas fournir au modèle.** Ce fichier sépare la politique de priorité proposée (ADR-006, Proposed, non validée) des consignes d'extraction de faits destinées à Gemini. Il rassemble les consignes de priorité retirées des fichiers destinés au modèle, pour traçabilité ; le référentiel canonique les conserve inchangées.

## Principe proposé

Le modèle extrait des faits et signaux avec preuve; une politique Python déterministe et versionnée calcule la priorité finale. Le modèle ne décide jamais seul d'un P1 ni d'une rétrogradation.

Statut : PROPOSED_DESIGN_PRINCIPLE · PENDING_VALIDATION

## Correspondance provisoire faits → niveau

- P1 : échéance aujourd'hui/dépassée + action; véhicule immobilisé + action; escalade/réclamation formelle; judiciaire actif; relances ≥ seuil validé; DSN critique sur envoi récent à assureur (seuils null).
- P2 : action requise sans signal P1; planchers de vues validés; relances sous le seuil.
- P3 : transmission documentaire ou information à classer; action inconnue.
- P4 : notification vérifiée non actionnable, OTP, accusé sans demande.

## Niveaux (définitions historiques du référentiel)

- **P1 — Urgent** : Risque critique explicite, demande judiciaire active, réclamation formelle, escalade, blocage majeur, rejet critique ou échéance imminente confirmée.
- **P2 — Important** : Action significative avec contrainte de délai ou risque opérationnel non critique.
- **P3 — Normal** : Flux métier ordinaire ou document non qualifié sans signal critique identifié.
- **P4 — Information** : Aucune nouvelle action métier identifiée; OTP et notification confirmée non actionnable.

## Invariants de la politique

- Un plancher ou un P1 levé par règle n'est jamais abaissé par le modèle.
- Un signal présent seulement dans l'historique cité ne lève pas la priorité.
- Une valeur inconnue ne tombe jamais en P4.
- Une preuve doit apparaître dans le texte actuel; normalisation typographique contrôlée autorisée (apostrophes, espaces, guillemets), aucune preuve inventée acceptée.
- La correction humaine prévaut et n'est pas écrasée par une ré-analyse.
- Un message plus récent et informatif ne masque pas une demande plus ancienne non triée de priorité supérieure.

## Consignes de priorité retirées des fichiers destinés au modèle (45)

| Emplacement dans le référentiel | Consigne retirée |
|---|---|
| `attachment_types.json.policy.progressive_processing_candidate.safety_requirements[5]` | Documents non supportés/illisibles → état explicite + revue, jamais P4 par défaut. |
| `classification_rules.json.rules[RULE_001].exceptions[0]` | Mention de réclamation uniquement dans signature, citation ancienne ou rôle expéditeur sans demande : ne pas promouvoir en P1. |
| `classification_rules.json.rules[RULE_002].exceptions[0]` | P1 candidat si transmission critique réellement bloquée. |
| `classification_rules.json.rules[RULE_003].exceptions[0]` | Demande initiale standard sans blocage : P3 ou P2 selon délai; |
| `classification_rules.json.rules[RULE_003].exceptions[0]` | une contradiction avec confirmation antérieure justifie revue et P1 candidat. |
| `classification_rules.json.rules[RULE_006].exceptions[0]` | Détail périodique informatif : P4 possible; |
| `classification_rules.json.rules[RULE_006].exceptions[0]` | régularisation demandée : P2/P3 selon impact et échéance. |
| `classification_rules.json.rules[RULE_008].exceptions[1]` | Réclamation ou relance explicite : ajouter catégories pertinentes et réévaluer P1/P2 sur preuve, sans seuil automatique non validé. |
| `classification_rules.json.rules[RULE_009].exceptions[2]` | FFT urgente ou relance : évaluer P1/P2 selon criticité actuelle, pas sur mot-clé seul. |
| `classification_rules.json.rules[RULE_010].exceptions[0]` | HIFAD avec délai explicite ou rappels répétés : évaluer P1/P2 selon échéance et contexte; |
| `classification_rules.json.rules[RULE_011].exceptions[0]` | Délai CID, désaccord ou arbitrage : évaluer P1/P2 sur blocage réel signalé; |
| `classification_rules.json.rules[DET_DSN].exceptions[0]` | Si rejet critique confirmé P1; |
| `classification_rules.json.rules[HEUR_PORTAL_AUTO].exceptions[0]` | Ne jamais assimiler toutes notifications à P4. |
| `classification_rules.json.rules[HEUR_REMINDER_GROUPING].default_priority_candidate_status` | parenthèse de niveau de priorité retirée |
| `classification_rules.json.rules[HEUR_REMINDER_GROUPING].revision_notes[0]` | P2 par défaut retiré; |
| `edge_cases.json.cases[EDGE-OPS-02].expected_behavior` | P1 candidat + ESCALADE_DIRECTION; |
| `edge_cases.json.cases[EDGE-OPS-07].expected_behavior` | pas de P4 par domaine. |
| `edge_cases.json.cases[EDGE-OPS-12].expected_behavior` | Risque P1 selon blocage; |
| `edge_cases.json.cases[EDGE-17].expected_behavior` | priorité provisoire P3 sauf signal critique. |
| `edge_cases.json.cases[EDGE-19].expected_behavior` | aucune règle globale P4. |
| `edge_cases.json.cases[EDGE-30].superseded_expected_behavior_1_1_0` | ne pas promouvoir P1 sur le seul nombre; |
| `edge_cases.json.cases[EDGE-30].superseded_expected_behavior_1_1_2` | Aucune promotion P1 sur le seul nombre. |
| `open_questions.json.questions[1].question` | Confirmer P1–P4 et critères; |
| `open_questions.json.questions[1].answer` | Planchers et critères P1/P2 exacts non validés (FLOOR_*). |
| `open_questions.json.questions[19].question` | Temps tri/recherche, P1 recall, macro-F1, charge de revue; |
| `open_questions.json.questions[25].question` | Un devis actif à traiter reçoit-il P2 minimum (FLOOR_DEVIS_ACTIF)? |
| `open_questions.json.questions[25].question` | Quels signaux exacts le font passer P1 (échéance, immobilisation, nombre de relances)? |
| `priority_rules.json.levels[P1].gmail_label` | MailFlow/Priorite/P1-Urgent |
| `priority_rules.json.levels[P2].gmail_label` | MailFlow/Priorite/P2-Important |
| `priority_rules.json.levels[P3].exceptions[0]` | Incertitude élevée : revue indépendante, pas de faux P4 |
| `priority_rules.json.levels[P3].gmail_label` | MailFlow/Priorite/P3-Normal |
| `priority_rules.json.levels[P3].revision_notes[0]` | parenthèse de niveau de priorité retirée |
| `priority_rules.json.levels[P4].gmail_label` | MailFlow/Priorite/P4-Information |
| `priority_rules.json.migration.old_P0` | P1 + ESCALADE_DIRECTION si pertinent |
| `priority_rules.json.migration.old_P1` | P1 ou P2 selon preuve |
| `priority_rules.json.migration.old_P2` | P2 ou P3 selon preuve |
| `priority_rules.json.migration.old_P3` | P3 ou P4 selon action; |
| `priority_rules.json.policy.notes[2]` | P1 doit rester visible même avec revue humaine. |
| `priority_rules.json.policy.business_importance_vs_urgency.statement` | Une catégorie importante n'est pas automatiquement P1. |
| `priority_rules.json.policy.category_priority_floors[FOCUS_DEVIS].applies_when[1]` | parenthèse de niveau de priorité retirée |
| `priority_rules.json.policy.facts_then_policy.principle` | Le modèle ne décide jamais seul d'un P1 ni d'une rétrogradation. |
| `priority_rules.json.policy.facts_then_policy.invariants[0]` | Un plancher ou un P1 levé par règle n'est jamais abaissé par le modèle. |
| `priority_rules.json.policy.facts_then_policy.invariants[2]` | Une valeur inconnue ne tombe jamais en P4. |
| `priority_rules.json.policy.facts_then_policy.draft_mapping.P2` | action requise sans signal P1; |
| `taxonomy.json.dimensions.business_importance.note` | Importance métier d'une catégorie/vue (déclarée par la référente), distincte de la priorité P1–P4 calculée sur l'urgence actuelle. |
