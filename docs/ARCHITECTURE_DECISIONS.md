# Architecture Decision Records — MailFlow

**Créé :** 30 novembre 2026 (Phase 4.0–4.1). **Statuts :** *Accepted* = direction retenue pour la conception ; *Proposed* = recommandation à valider ; *Pending Validation* = dépend d'un test ou d'une approbation ; *Superseded* = remplacé, conservé pour l'historique.

Aucun ADR n'autorise un accès à des données réelles, un appel IA payant ou un déploiement. Les décisions antérieures D01–D19 et PRD-D01–D11 restent dans [DECISION_LOG.md](DECISION_LOG.md) ; ce fichier les remplace explicitement là où indiqué.

> **Révision Phase 4.2 (30/11/2026)** — corrections issues de la revue indépendante Codex : ADR-002 passe de *Accepted* à *Proposed / Pending Validation* (constat 1) ; ADR-006 passe de *Accepted (principe)* à *Proposed* (constat 2) ; ADR-003 précise que seul Gmail → Gemini → Sheets a été testé (constat 6). La contrainte ADR-001 (aucun GPU partagé) reste *Accepted* et ne dépend pas d'ADR-002.
>
> **Révision Phase 4.2.1 (30/11/2026)** — ADR-008 passe de *Accepted (orientation)* à *Proposed* : le résumé des documents est une capacité demandée sous réserve de faisabilité, et l'approche progressive est une politique de traitement non validée (alignement sur PRD §0.1 et MF-032).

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
| ADR-010 | Synchronisation Gmail indépendante ; aucun fournisseur IA comme seule source de visibilité | Accepted |

---

## ADR-001 — Aucune inférence sur le GPU partagé en V1

- **Statut :** Accepted · 30/11/2026
- **Remplace :** D13 (« local-first à benchmarker ») et la recommandation de routage adaptatif Gemini–Ollama R0–R5 du rapport maître (§20).
- **Contexte :** RTX 4060 Ti partagée avec Wexia. Mesure appareil complet du 27/11 : pic 9 348 MiB, utilisation 100 % (G1 ; non isolée à MailFlow). Wexia a une priorité absolue. Une vérification `/api/ps` ne réserve rien ; un Ollama partagé peut évincer les modèles Wexia. Les deux revues indépendantes chiffrent l'économie du local à quelques dollars par mois.
- **Décision :** aucun appel MailFlow à l'Ollama partagé ni au GPU en V1. Aucun périphérique GPU monté dans les conteneurs MailFlow. Refus côté code de l'URL Ollama partagée. L'abstraction fournisseur (`AIProvider`) et l'adaptateur Ollama sont conservés, désactivés.
- **Conséquences :** les résultats Phase 1–3.1 restent des références historiques (Qwen 2.5 14B = meilleur candidat local testé, non qualifié pour la production). Un classifieur CPU local (TF-IDF/LR ou embeddings) ou un Ollama dédié CPU-only pourra être étudié en V1.1+ si un bénéfice mesuré le justifie.
- **Validation :** aucune pour la décision ; IT doit confirmer l'absence d'impact Wexia pendant le pilote.

## ADR-002 — Orientation IA cloud-primaire

- **Statut :** Proposed / Pending Validation (révisé 4.2 ; était « Accepted (orientation) »)
- **Remplacerait :** la proposition de routage Gemini–Ollama du rapport maître, si acceptée. L'abandon de l'inférence GPU partagée est déjà décidé par ADR-001, indépendamment de cet ADR.
- **Contexte :** REV-A et REV-B recommandent toutes deux un moteur cloud simple (Gemini Flash-Lite + escalade sélective). Écosystème Google confirmé (Workspace Business Standard, projet Cloud dédié). Aucune mesure de qualité, de coût ou de couverture d'un fournisseur cloud sur la taxonomie MailFlow n'existe : seuls 5 cas synthétiques Studio ont été exécutés à la main.
- **Proposition :** un chemin IA de production V1 cloud, chez Google. Variantes : Workspace Studio (ADR-003), Vertex AI direct (ADR-004), hybride (ADR-005). Une alternative sans GPU partagé reste possible (ex. classifieur CPU dédié) et n'est pas exclue par ADR-001.
- **Ce qui manque pour accepter :** benchmark Phase 4.5, autorisation écrite de traitement cloud (Q-32), facturation et plafond (Q-33), résolution des points Studio (Q-36 à Q-41).
- **Conséquences si accepté :** pas de second runtime local ; coût API à mesurer ; autorisation écrite obligatoire avant toute donnée réelle.
- **Validation :** benchmark comparatif Phase 4.5, autorisation direction, facturation (Q-33).

## ADR-003 — Workspace Studio comme candidat (option A)

- **Statut :** Proposed / Pending Validation · 30/11/2026
- **Flux envisagé :** Gmail → Workspace Studio → Gemini → webhook → MailFlow (validation + politique).
- **Réellement testé (30/11, manuel) :** Gmail → Gemini → Google Sheets uniquement, sur 5 messages synthétiques W2 (4 classés, 1 bloqué par la sécurité Studio). **Non testé :** livraison webhook, compatibilité de l'identifiant de message, entrée sécurisée, quotas, reprise des exécutions manquantes ou dupliquées.
- **Pour (non mesuré sauf mention) :** abonnement existant ; pas de runtime local ; coût additionnel potentiellement faible (non vérifié) ; compétences réutilisables (interface vue, non testée) ; historique d'exécution intégré (non examiné) ; une injection explicite bloquée (1 cas).
- **Points non résolus :** quotas d'exécution quotidiens (Q-36) ; identifiant de message compatible (Q-37) ; authentification du webhook et entrée sécurisée (Q-38) ; récupération des exécutions manquantes ou dupliquées ; **écran de secrets pré-inférence impossible dans la configuration constatée** (Q-39) ; traitement des PJ (Q-41) ; versionnement et déploiement automatisé des prompts/compétences ; précision sur la taxonomie complète ; configuration et fiabilité du modèle (pas de contrôle de version, température, réflexion) ; conditions de traitement des données Gemini dans Workspace.
- **Garde-fous si retenu :** MailFlow synchronise Gmail lui-même (ADR-010) ; Studio n'écrit jamais dans Gmail ; Git reste la source canonique des instructions ; tout résultat Studio est revalidé (schéma, énumérations, preuves) et la priorité recalculée (ADR-006).
- **Validation :** Phases 4.3–4.5.

## ADR-004 — Intégration directe Vertex AI (option B)

- **Statut :** Proposed / Pending Validation
- **Flux :** Gmail API → écran de sécurité MailFlow → Gemini (Vertex AI) → validation → politique Python.
- **Pour :** contrôle programmatique ; association fiable au message ; écran pré-inférence explicite ; paramètres d'inférence (modèle épinglé, sortie JSON schema, niveau de réflexion) ; reprises et escalade contrôlées ; supervision applicative.
- **Contre :** coût API à l'usage ; facturation Cloud à activer ; approbation du traitement des données.
- **Ordres de grandeur (non mesurés, divergents) :** REV-A ≈ 4 / 8 / 17 USD/mois à 50 / 100 / 200 e-mails/jour (Flash-Lite 3.5 + 10 % d'escalade Flash) ; REV-B ≈ 6,5 USD/mois (Lite seul) et 13 USD/mois (25 % d'escalade) à 200/jour ; rapport maître ≈ 8 USD/mois (Lite, 100 % cloud). Les hypothèses de jetons diffèrent. Le tarif « Flash 1,50/9,00 USD » est confirmé par REV-A et jugé absent de la grille par REV-B : **contradiction non résolue**.
- **Validation :** Q-32, Q-33, benchmark Phase 4.5.

## ADR-005 — Hybride Studio + Vertex AI (option C)

- **Statut :** Pending Validation — non finalisable aujourd'hui
- **Idée :** Studio traite les e-mails courants éligibles ; MailFlow réconcilie et valide ; Vertex AI est réservé, sur autorisation, aux cas complexes, à l'analyse de PJ ou aux échecs éligibles.
- **Interdit :** réacheminer automatiquement vers Vertex un message **bloqué par la sécurité Studio** pour contourner la protection.
- **Bloquant :** démontrer que Studio ne traite que du contenu éligible. Sans écran pré-inférence côté MailFlow (ADR-003, Q-39), l'éligibilité ne peut pas être contrôlée en amont. Ce point doit être résolu avant toute finalisation.
- **Conséquence :** deux intégrations à maintenir ; à ne retenir que si le benchmark montre un gain net.

## ADR-006 — Faits puis politique : priorité calculée par Python

- **Statut :** Proposed — principe de conception non validé (révisé 4.2 ; était « Accepted (principe) ») · seuils et planchers Pending Validation
- **Remplacerait :** la sortie « priorité choisie par le modèle » des schémas Phase 1–3.1, si validé.
- **Contexte et limites de la preuve :** aucun benchmark n'a testé cette architecture complète. Phase 2–3 a mesuré autre chose : un garde-fou déterministe **ajouté par-dessus une priorité choisie par le modèle**, sur des cas synthétiques de développement, règle écrite après inspection de DEV-009 (évaluation in-sample, relevé par REV-B). Phase 3.1 : 2/4 manipulations de priorité réussies sur 2 courriels sources. Studio W2 : schéma sans champ priorité, 4 cas classés, aucune politique appliquée. Ces éléments motivent la proposition ; ils ne la valident pas.
- **Proposition :** le modèle renvoie catégories, action requise, signaux d'urgence avec preuve, résumé. Une politique Python versionnée calcule P1–P4 (`priority_rules.json → policy.facts_then_policy`). Invariants : une règle relève sans jamais abaisser ; un signal présent uniquement dans l'historique cité ne relève pas ; l'inconnu ne tombe jamais en P4 ; la correction humaine prévaut.
- **Importance vs urgence :** la référente juge les devis toujours prioritaires. Cela devient un **plancher candidat** (`FLOOR_DEVIS_ACTIF` → P2, désactivé), avec passage en P1 sur signaux réels. Les planchers Arrêt de valeur / Accord irrévocable restent à null.
- **Validation :** Q-02, Q-26, Q-27.

## ADR-007 — Intégration Gmail en lecture seule d'abord

- **Statut :** Accepted (lecture seule) · écritures de libellés reportées : Proposed
- **Remplace :** MF-018 « M/C » du PRD 0.1.0 pour V1 (libellés en écriture après approbation) → reporté après le pilote (V1.1), conformément aux deux revues.
- **Contexte :** scope `gmail.readonly` configuré le 30/11 (persistance à revérifier) ; `gmail.modify` ne peut pas être restreint aux seuls libellés.
- **Décision :** V1 = lecture seule, synchronisation par polling `history.list` avec curseur durable et réconciliation ; aucune mutation Gmail. Les libellés `MailFlow/` restent une conception conditionnelle à une approbation d'écriture distincte, après la porte B.
- **Validation :** Q-35 ; porte B (voir [BENCHMARK_PLAN_PHASE_4_5.md](BENCHMARK_PLAN_PHASE_4_5.md)).

## ADR-008 — Analyse documentaire progressive

- **Statut :** Proposed (révisé 4.2.1 ; était « Accepted (orientation) ») · la contrainte « jamais d'approbation de devis, de validation de montant ni d'opération financière » reste Accepted (MF-026) · limites et fournisseur Pending Validation
- **Contexte :** la référente veut comprendre le contenu des PJ et recevoir un résumé (EMPLOYEE_CONFIRMED, rapporté par le développeur). C'est une **capacité demandée, sous réserve de faisabilité** (PRD EC-07) ; l'approche progressive ci-dessous est une politique de traitement proposée, pas un besoin confirmé. Étude A2 : 39/50 e-mails avec PJ compréhensibles sans lire le binaire (échantillon non représentatif).
- **Décision :** métadonnées → décision de besoin → extraction texte locale isolée → IA documentaire sélective et autorisée → analyse à la demande dans l'UI → résumé avec provenance. Jamais d'approbation de devis, de validation de montant ni d'opération financière. Aucun traitement de PJ n'est implémenté en Phase 4.
- **Détails :** `attachment_types.json → policy.progressive_processing_candidate`.
- **Validation :** Phase 4.6 ; Q-12, Q-29, Q-41.

## ADR-009 — Aucune attribution de travail dans MailFlow

- **Statut :** Accepted · 30/11/2026 (EMPLOYEE_CONFIRMED ; aligné sur D02 et PRD-D02)
- **Décision :** MailFlow identifie, classe et compte les demandes. L'attribution, le cycle de vie des missions et les opérations métier restent dans l'application métier existante (Wexia ; « Workday » mentionné en entretien, Q-30). Pas de tableau d'affectation, de file personnelle, de CRM, ni d'intégration directe en V1.

## ADR-010 — Synchronisation Gmail indépendante

- **Statut :** Accepted · 30/11/2026
- **Contexte :** TEST-006 : Studio a bloqué une exécution, aucune ligne n'a été produite. Un fournisseur IA peut donc silencieusement ne rien renvoyer.
- **Décision :** MailFlow synchronise lui-même chaque message via Gmail API. Tout message est visible dès sa synchronisation (« En cours d'analyse »), quel que soit le sort de l'analyse IA. Les résultats manquants sont détectés par réconciliation ; les doublons sont absorbés par idempotence sur l'identifiant de message. Un message bloqué par sécurité passe en revue humaine sans réacheminement.
- **Conséquences :** l'option A ne peut pas être « Studio seul » ; elle nécessite la synchronisation Gmail API et une clé de jointure fiable (Q-37).
