# Exigences de sécurité restantes avant tout traitement de données réelles

**Statut :** liste ouverte, rédigée à la clôture de la Phase 4.2.2 (30/11/2026). Elle sépare ce qui reste à construire de ce qui a été corrigé dans l'outillage de benchmark.

**Ce qui existe aujourd'hui.** L'écran pré-inférence (`benchmarks/src/mailflow_benchmark/security_candidate.py`, `request_gate.py`) et la frontière « synthétique seulement » (`synthetic_boundary.py`) sont de l'**outillage de benchmark**, pas une couche de sécurité de production. Ils réduisent des fuites connues sur des données fictives. Ils ne démontrent pas qu'un secret inconnu est détecté.

Revue Codex 4.2.2 : **NO GO** pour de vrais e-mails ou de vraies pièces jointes.

## Avant tout e-mail réel (porte A, lecture seule)

| ID | Exigence | Source |
|---|---|---|
| PSR-01 | Autorisation écrite de la direction pour le traitement IA de données réelles | NF-13, Q-32 |
| PSR-02 | Filtrage pré-inférence intégré à l'application de production, appliqué à **tous** les chemins vers un fournisseur IA, avec tests de régression et mesure des faux positifs sur un échantillon réel autorisé | D46, revues Codex 4.2 à 4.2.2 |
| PSR-03 | Aucun chemin où un fournisseur IA lit l'e-mail brut avant le filtrage. Le workflow Studio déclenché par Gmail est exclu tant que l'expérience E1 de la Phase 4.4 n'a pas démontré un chemin filtré | ADR-003, PHASE_4_4_INTEGRATION_PLAN.md |
| PSR-04 | Message retenu = visible dans MailFlow, en revue humaine. Aucune requête au fournisseur et aucun réacheminement automatique vers un autre fournisseur | D34, ADR-005, MF-035 |
| PSR-05 | Validation de la sortie du modèle (schéma, identifiants canoniques, citations présentes dans le texte) avant tout affichage ; contrôle des secrets dans les sorties et les résumés | ADR-006, OUTPUT_SCHEMA.json |
| PSR-06 | Journaux, files, sauvegardes et exports sans contenu d'e-mail ni secret ; durée de conservation définie ; chiffrement au repos | MF-022, NF |
| PSR-07 | Gmail en lecture seule (`gmail.readonly`) ; jetons OAuth stockés hors dépôt, avec rotation ; comptes nominatifs | ADR-007, MF-020 |
| PSR-08 | Webhook éventuel : authentifié, protégé contre le rejeu, point d'entrée isolé, sans secret dans l'URL | PHASE_4_4_INTEGRATION_PLAN.md (E3) |
| PSR-09 | Rapprochement Gmail API ↔ résultats IA (manquants, doublons) visible par l'utilisatrice | ADR-010, D37 |
| PSR-10 | Données pseudonymisées ou réelles jamais inscrites au registre de jeux de données synthétiques ; inférence de benchmark limitée aux jeux revus | D48 |

## Avant tout traitement de pièce jointe (Phase 4.6)

| ID | Exigence |
|---|---|
| PSR-11 | Détection sûre du type (contenu, pas extension) et limites de taille, de pages et de cellules |
| PSR-12 | Analyseurs isolés (sandbox), sans contenu actif, sans macro ni récupération distante |
| PSR-13 | Filtrage des secrets sur le texte extrait et l'OCR, et sur les sorties du modèle |
| PSR-14 | Provenance fichier et page pour chaque fait extrait ; rétention minimale des binaires |
| PSR-15 | Autorisation explicite et périmètre défini (Q-41, Q-12) |

## Limites connues de l'écran candidat

Ces limites restent à traiter en production :

- **Formes non décodées :** encodage pourcentage hors paramètres d'URL, base64 court, quoted-printable, homoglyphes, clés coupées par un saut de ligne.
- **Faux positifs conservateurs non mesurés sur données réelles :** prose après « mot de passe : », numéros proches d'un code, noms de fichiers générés.
- **Identifiants de cas** écrits dans les fichiers de progression ; ils sont limités par un motif.
- **Modes de benchmark historiques :** ils envoient le texte non filtré des jeux synthétiques inscrits au registre.
- **Registre :** contrôle de revue, pas protection contre une falsification. L'API Python accepte `registry=`.
