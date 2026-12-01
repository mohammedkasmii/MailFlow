# 03 — Signaux d'urgence et faits à extraire

> Paquet MailFlow Studio 0.1.0-draft.1 · référentiel 1.1.3-draft.1 · fichier généré par `tools/build_studio_package.py`, ne pas modifier à la main. Sources : `knowledge-base/priority_rules.json` (e41a834c7662); `knowledge-base/taxonomy.json` (19420f71afab). Statut : propositions en attente de validation humaine, non activées en production.

**Le modèle ne fixe aucun niveau de priorité.** Il extrait des faits avec preuves. L'architecture « faits d'abord » a le statut `PROPOSED_DESIGN_PRINCIPLE` (validation `PENDING_VALIDATION`) : principe **proposé, non démontré**. Non validé. Aucun benchmark n'a testé l'architecture complète (modèle → signaux seuls → politique Python → priorité). Phase 2–3 a mesuré un garde-fou de priorité ajouté par-dessus une priorité choisie par le modèle, sur des cas synthétiques de développement, règle écrite après inspection de DEV-009 (évaluation in-sample). Phase 3.1 : 2/4 manipulations de priorité réussies (2 courriels sources). Essai Studio W2 : schéma sans champ priorité, 4 cas classés, aucune politique appliquée. Ces éléments motivent la proposition sans la démontrer. La politique qui utiliserait ces faits est décrite hors de ce paquet (`BACKEND_PRIORITY_POLICY_PROPOSED.md`, non destiné au modèle).

## Faits à extraire

| Fait | Valeurs | Preuve exigée |
|---|---|---|
| `action_required` | true/false/null | non |
| `deadline_today_or_past` | true/false/null | oui |
| `vehicle_immobilised` | true/false/null | oui |
| `reminder_count_stated` | integer/null | oui |
| `escalation_or_complaint` | true/false/null | oui |
| `legal_or_judicial` | true/false/null | oui |
| `only_in_quoted_history` | boolean | non |
| `document_analysis_required` | true/false/null | non |

Sémantique à trois valeurs : true = preuve présente; false = preuve explicite du contraire ou absence vérifiée; null = inconnu. Observation Studio : null et false utilisés de façon non homogène (ex. complaint null vs false) — à normaliser par schéma.

## Invariants

- Un signal présent seulement dans l'historique cité ne lève pas la priorité.
- Une preuve doit apparaître dans le texte actuel; normalisation typographique contrôlée autorisée (apostrophes, espaces, guillemets), aucune preuve inventée acceptée.
- La correction humaine prévaut et n'est pas écrasée par une ré-analyse.
- Un message plus récent et informatif ne masque pas une demande plus ancienne non triée de priorité supérieure.

## Importance métier et urgence

Quatre notions distinctes : importance métier de la catégorie (déclarée), urgence temporelle actuelle, action encore requise (oui/non/inconnue), état de tri humain. (EMPLOYEE_CONFIRMED (besoin) / PROPOSED (règle))

Importance déclarée par la référente : Devis, Arrêts de valeur, Accords irrévocables (EMPLOYEE_CONFIRMED). Planchers de priorité par vue : désactivés, non validés (Q-26, Q-27).

## Relances

Regroupement des relances : **désactivé** (enabled = false), sans effet sur les compteurs ni la priorité.

- Le même fil Gmail ne suffit pas : un fil peut changer de demande (devis → facture), porter plusieurs dossiers ou garder un objet périmé.
- Même fil, même référence de dossier et même type de demande ne suffisent pas non plus : un devis modifié ou complémentaire sur le même dossier est une autre demande.
- Regroupement candidat seulement si l'identité de l'instance de demande est établie et validée (request_instance_identity) ET marqueur de relance dans le texte actuel ET aucun indice de nouvelle version.
- Objet périmé (ex. 'RE: Devis') : ignoré comme preuve; seul le texte actuel compte.
- Plusieurs dossiers ou plusieurs instances dans un message, identifiant d'instance absent, ambigu ou contradictoire, demande différente : aucun regroupement, messages séparés.
- Fils différents : mêmes exigences d'identité d'instance, plus organisation émettrice cohérente; jamais sur la seule plaque.
- En cas de doute : messages séparés, éventuellement indicateur 'relance possible' sans fusion ni effet sur les compteurs.
- Chaque e-mail original reste accessible avec sa propre classification.
- Plusieurs relances en quelques minutes ne rendent pas la demande urgente par défaut.
- Un nouveau message informatif ne masque pas une demande non triée plus ancienne (règle d'affichage, indépendante du regroupement).

Identité d'instance de demande requise avant tout regroupement (PENDING_VALIDATION) : Deux messages relèvent de la même instance de demande seulement si le texte actuel de chacun porte le même identifiant d'instance, normalisé, et qu'aucun indice ne signale une nouvelle version ou une autre demande. Preuves insuffisantes, seules ou combinées :

- Même fil Gmail.
- Même objet, y compris 'RE:'/'TR:'.
- Même référence de dossier ou de sinistre.
- Même type de demande (ex. accord sur devis).
- Même plaque d'immatriculation.
- Combinaison de ces seuls éléments (règle 1.1.1 remplacée).

Identifiants de demande dans la sortie (`request_identifiers`) : `current` (demande visée par le texte actuel), `superseded` (déclarée remplacée ou annulée par le texte actuel), `related_historical` (présente seulement dans l'historique cité). Ils ne suffisent jamais à regrouper des demandes.

## Drapeaux canoniques

`ESCALADE_DIRECTION`, `MULTI_RELANCE`, `DEADLINE_EXPLICIT`, `PORTAL_ANOMALY`, `SECURITY_INCIDENT`, `SENSITIVE_CONTENT`, `MULTI_DOSSIER`, `POSSIBLE_OUT_OF_ZONE`, `DELIVERY_INCIDENT`.

## Champs de référence

Types de référence du contrat de sortie : `BROKER_REFERENCE`, `CLAIM_REFERENCE`, `JUDICIAL_REFERENCE`, `POLICY_REFERENCE`, `REGISTRATION`, `VIN`, `DOSSIER_REFERENCE`, `QUOTE_NUMBER`, `INVOICE_NUMBER`, `OTHER`. Issus de `extraction_patterns.json` : `BROKER_REFERENCE`, `CLAIM_REFERENCE`, `JUDICIAL_REFERENCE`, `POLICY_REFERENCE`, `REGISTRATION`, `VIN` ; ajoutés en Phase 4.3 (proposés) : `DOSSIER_REFERENCE`, `QUOTE_NUMBER`, `INVOICE_NUMBER`, `OTHER`. Les numéros de téléphone ne sont jamais extraits. L'extraction déterministe par expressions régulières reste dans MailFlow, hors du modèle.
