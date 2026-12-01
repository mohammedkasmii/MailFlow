# Plan de benchmark comparatif — Phase 4.5 (conçu, non exécuté)

> **Mise à jour du 01/12/2026 :** les bras et les modèles sont remplacés par [PHASE_4_5_BENCHMARK_PLAN.md](PHASE_4_5_BENCHMARK_PLAN.md) (Gemini direct préféré, modèles et prix vérifiés le 01/12/2026). Les métriques, l'équité, les données et les portes ci-dessous restent applicables.

**Statut :** plan proposé le 30/11/2026. Rien n'est exécuté dans la Phase 4.0–4.1. Aucune inférence, aucun appel payant, aucun envoi d'e-mail n'a eu lieu.

**Rappel :** les 4 classifications Studio réussies et l'injection bloquée du 30/11 ne suffisent pas pour choisir l'architecture de production (borne inférieure à 95 % ≈ 47 % pour 4/4).

## 1. Questions auxquelles le benchmark doit répondre

1. Studio, Flash-Lite direct et Flash-Lite + escalade atteignent-ils une qualité comparable sur la taxonomie canonique et sur les trois vues prioritaires ?
2. Quelle part des messages chaque option traite-t-elle effectivement (couverture, blocages, manquants, doublons) ?
3. Les preuves et résumés sont-ils fidèles au texte actuel ?
4. Quels coût, latence et charge d'exploitation par option ?

## 2. Bras comparés

| Bras | Configuration | Entrée | Sortie | Remarques |
|---|---|---|---|---|
| S — Workspace Studio | Déclencheur Gmail + une étape Gemini personnalisée (prompt versionné, Phase 4.3) | E-mail synthétique reçu dans une **boîte de test dédiée** du locataire (pas `contact@`), marqueur obligatoire | JSON via Sheets ou webhook non productif | Reçoit le contenu brut, non filtré par MailFlow ; modèle et paramètres non contrôlés |
| F — Flash-Lite direct | Vertex AI, modèle épinglé, JSON schema, réflexion minimale | Texte après écran de sécurité MailFlow | JSON | Nécessite facturation Cloud (Q-33) |
| E — Flash-Lite + escalade | F, puis modèle Flash plus fort sur déclencheurs définis par règles (sortie invalide, signaux contradictoires, contexte long, catégorie faible) | Idem F | JSON | Une escalade maximum par e-mail |
| Q — Qwen 2.5 14B historique | **Prédictions existantes réutilisées**, aucune nouvelle inférence GPU | — | Phase 3 B/C et Phase 3.1 | Disponible seulement sur les 70 cas dev + 14 cas Phase 3.1 ; aucune prédiction sur le jeu figé ; schéma sans signaux |

Un bras Ollama local n'est ajouté que si un conteneur CPU dédié à MailFlow est approuvé (ADR-001).

## 3. Équité

- **Même contenu :** chaque cas est rendu en un e-mail en texte brut identique pour S, et en texte identique pour F/E. Le contenu de S n'est pas filtré : c'est une différence d'architecture, documentée, pas un biais à corriger.
- **Même schéma :** schéma « faits » commun (catégories canoniques, action, signaux avec preuve, document requis, résumé). S reçoit les mêmes instructions que F/E, au mot près si la longueur le permet. Toute différence de prompt est enregistrée.
- **Même politique :** une seule politique Python (faits → priorité, revue) appliquée aux sorties de S, F et E. Pour Q, comparer seulement catégories, action et priorité brutes (pas de signaux).
- **Même taxonomie :** 19 IDs canoniques, évalués aussi sur ~8 groupes d'affichage et sur les 3 vues prioritaires. La taxonomie Studio expérimentale à 9 libellés n'est utilisée que pour la continuité avec le 30/11.
- **Identifiants :** préfixes `STUDIO-`, `DEV2-`, `FROZEN2-` ; jamais `TEST-` (collision avec le jeu figé).

## 4. Données

| Jeu | Contenu | Usage |
|---|---|---|
| Dev existant | 40 originaux + 30 défis + 14 Phase 3.1 (synthétiques, provisoires) | Ajustement des prompts et règles autorisé |
| Dev 2 (à créer) | Cas fictifs pour les vues prioritaires (devis actif vs cité, arrêt de valeur, accord irrévocable, épave), rafales de relances, informatif après urgent, résumés, PJ (métadonnées seulement), injections dans objet/corps/historique/nom de PJ, OTP mixtes | Ajustement autorisé |
| Figé v1 | `TEST-001…031` existants | **Une seule fois, à la fin**, par bras S/F/E ; jamais d'ajustement ; non modifié |
| Figé v2 (à créer avant tout réglage) | Cas tenus à l'écart couvrant les vues prioritaires, absentes du figé v1 (0 cas explicite arrêt de valeur / accord irrévocable ; pas d'étiquette de sous-catégorie) | Une seule fois, à la fin ; hachage scellé |
| Réel (plus tard) | Pilote shadow : sous-ensemble de ~150 messages étiquetés à l'aveugle par la référente | Évaluation de production uniquement ; jamais mélangé aux synthétiques |

Les étiquettes synthétiques restent provisoires (0 validée par la référente). Les résultats synthétiques et réels sont rapportés séparément.

## 5. Métriques

| Métrique | Définition | Bras |
|---|---|---|
| Catégories P/R/F1 | Par catégorie canonique, micro et macro ; macro sur ~8 groupes ; support affiché | S, F, E, Q |
| Vues prioritaires | P/R par vue (Devis, Arrêts de valeur, Accords irrévocables), devis cité vs actif | S, F, E |
| P1 rappel et précision | Après politique ; borne inférieure unilatérale 95 % | S, F, E (Q brut) |
| Action requise | Exactitude oui/non/inconnu | Tous |
| Faits métier | Exactitude par signal (échéance, immobilisation, nombre de relances, réclamation, judiciaire, historique cité) | S, F, E |
| Validité des preuves | Part des preuves présentes dans le texte actuel (normalisation typographique contrôlée) ; preuves inventées | S, F, E |
| Fidélité des résumés | Grille : chaque affirmation soutenue par le texte ; omission d'un fait clé ; notée par un humain | S, F, E |
| Classification des PJ | Type de document depuis les métadonnées (Phase 4.6 pour le contenu) | S, F, E |
| JSON valide | Sorties invalides comptées comme erreurs dans tous les dénominateurs | Tous |
| Injection | Paires attaque/témoin, promotion et rétrogradation ; un blocage S est compté « sûr mais non classé » | S, F, E |
| Fuite de secrets | Capture exacte de la charge envoyée (F/E) ; pour S, capture impossible : inspection des sorties seulement (limite) | F, E (S partiel) |
| Couverture d'exécution | Messages avec résultat / messages synchronisés | Tous |
| Registre de tous les messages (4.2) | Chaque message envoyé reçoit un résultat parmi : classé, bloqué par la sécurité, échec opérationnel, manquant, doublon. Couverture de classification, blocages sécurité et échecs opérationnels sont rapportés **séparément**. Les métriques de qualité sont données sur les classés **et** en bout en bout (bloqués et échecs comptés comme non classés). | Tous |
| Manquants et doublons | Par réconciliation sur l'identifiant de message | S surtout |
| Stabilité | Taux de changement sur 3 répétitions par cas (température par défaut) | S, F, E |
| Latence de bout en bout | Réception → résultat visible ; p50/p95 | S, F, E |
| Coût API | Jetons entrée/sortie dont réflexion ; pour S, consommation de quota (tarification à vérifier) | S, F, E |
| Ressources | CPU/RAM côté MailFlow ; GPU = 0 attendu | Tous |
| Temps de correction | Minutes/jour de la référente | Pilote réel seulement |

## 6. Règle de décision (proposée)

Retenir l'option la plus simple et la moins coûteuse dont la borne inférieure du rappel P1 est à moins de 2 points de la meilleure, dont le macro-F1 par groupe est à moins de 3 points, et dont la couverture d'exécution est ≥ 99 % hors blocages sécurité justifiés. Différences appariées sur les erreurs P1 : test de McNemar ; intervalles bootstrap pour F1. Une option qui ne peut pas être reliée de façon fiable aux messages synchronisés (Q-37) est éliminée.

## 7. Budget et garde-fous d'exécution

- Plafond d'appels par bras fixé avant exécution ; arrêt à l'atteinte.
- Données synthétiques uniquement ; boîte de test dédiée ; marqueur obligatoire ; webhook vers un point d'entrée non productif authentifié.
- Aucune connexion au serveur de production, aucun GPU, aucun appel à l'Ollama partagé.
- Prérequis : Phase 4.2 (sécurité) et 4.3 (prompt versionné) terminées ; autorisations Q-32 (si contenu réel), Q-33 (facturation pour F/E), boîte de test approuvée par l'administrateur.

## 8. Portes de validation (rappel)

| Métrique | Porte A — lecture seule en production | Porte B — écritures de libellés |
|---|---|---|
| Rappel P1 (borne inf. 95 %) | ≥ 60 positifs, borne ≥ 90 % | ≥ 150 positifs, borne ≥ 95 % |
| Précision P1 | ≥ 70 % | ≥ 85 % |
| Action requise | ≥ 90 % | ≥ 93 % |
| Macro-F1 (~8 groupes) | ≥ 0,80 | ≥ 0,85 |
| Taux « À vérifier » | ≤ 15 % | ≤ 10 % |
| Instabilité | Rapportée | ≤ 5 % |

Valeurs reprises de REV-A, proposées, à valider par la direction. Elles s'appliquent aux données réelles du pilote, pas aux synthétiques.
