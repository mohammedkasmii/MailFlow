# Plan d'intégration — Phase 4.4 (révisé en Phase 4.3.1 ; documenté, non exécuté)

**Statut :** plan révisé le 01/12/2026 après la revue Codex de la Phase 4.3. Il remplace le plan E1–E8 du 30/11/2026, qui comportait une dépendance circulaire (E1 exigeait E2, E2 exigeait E1) et une preuve insuffisante (absence de secret dans la sortie). **Rien n'est exécuté** : aucun téléversement Drive ou Studio, aucune activation de workflow, aucun webhook, aucun appel Gmail ou Vertex, aucune inférence. Chaque étape exige une autorisation explicite distincte.

**Bloquant d'architecture (inchangé).** Le workflow Workspace Studio déclenché par Gmail, observé le 30/11/2026, transmet l'e-mail **brut** à Gemini avant tout filtrage MailFlow (ADR-003). Un libellé Gmail posé par MailFlow après filtrage **ne suffit pas** si Studio lit ensuite le message d'origine brut.

## Principe de preuve

L'absence d'un secret dans la sortie de Gemini **ne prouve pas** que Gemini ne l'a pas reçu. Une étape sur la frontière d'entrée n'est réussie que si deux preuves indépendantes existent.

1. **Chemin de données contrôlé (preuve structurelle).** La configuration exportée ou capturée du workflow montre qu'il n'existe **aucun chemin vers le contenu brut de la boîte aux lettres** : ni déclencheur Gmail, ni étape ou outil qui lit des messages, des fils ou des pièces jointes Gmail, ni lecture de fichiers où ce contenu serait déposé. Le **seul** contenu issu d'un e-mail est la charge transmise par le backend MailFlow après filtrage. L'accès en lecture seule aux **fichiers de connaissance approuvés** (les fichiers du paquet `workspace-studio/` validé, identifiés par leur SHA-256, sans aucun contenu d'e-mail) est autorisé et doit être listé. Les droits du compte d'exécution sont relevés.
2. **Entrée réellement transmise observable (preuve d'observation).** Pour **chaque cas transmis**, un enregistrement fourni par la plateforme (historique d'exécution, entrée d'étape, journal d'appel) montre le texte **effectivement transmis** à l'étape Gemini. Ce texte est comparé à la charge filtrée envoyée par MailFlow : égalité exacte ou SHA-256 identique, après prise en compte documentée de tout gabarit ajouté par Studio. Aucun marqueur témoin n'y figure.
3. **Aucune invocation pour les cas retenus.** Pour **chaque cas retenu** par la porte MailFlow, aucune requête du backend et aucune exécution n'apparaissent dans l'historique de la plateforme.

Résultat **Non concluant** si l'une des preuves 1 ou 2 manque pour un cas transmis. Résultat **Échec** si un chemin vers le contenu brut existe ou si un marqueur témoin apparaît dans une entrée observée. Un résultat non concluant n'est jamais compté comme une réussite.

**Marqueurs témoins.** Valeurs fictives uniques, par exemple `CANARY-<aléa>`, placées **seulement** dans le message brut, à des endroits que le filtrage retire ou bloque : code d'authentification dans le corps et dans l'objet, clé dans l'historique cité, séquence d'échappement littérale (barre oblique inverse, lettre « u », code hexadécimal), nom de pièce jointe. Ils ne doivent jamais apparaître dans une entrée observée.

## Conditions communes

- Données fictives uniquement, préfixe `STUDIO-`. Boîte et compte de test dédiés, jamais `contact@`. Paquet `workspace-studio/` régénéré et validé juste avant l'essai, SHA-256 du `MANIFEST.json` consigné. Prompts et paramètres capturés verbatim dans Git.
- Aucune donnée réelle, aucun accès au serveur de production, aucun GPU. Aucune facturation nouvelle sans accord (Q-33, Q-34).
- **Arrêt immédiat pour toutes les étapes** si : une donnée réelle apparaît ; un marqueur témoin apparaît dans une entrée ou une sortie observée ; un message est traité sans enregistrement ; le plafond de coût ou d'exécutions est atteint ; un réglage d'administration doit être changé sans autorisation.

## Séquence

### Étape 1 — Découverte : invocation contrôlée par le backend avec entrée filtrée

- **Question.** Le locataire permet-il à MailFlow d'invoquer un workflow ou un agent Studio avec une charge qu'il fournit, sans déclencheur Gmail, et la plateforme expose-t-elle l'entrée de chaque étape ?
- **Méthode.** Lecture de la documentation et de la console d'administration, sans exécution. Guide pas à pas : [PHASE_4_4_STEP1_DISCOVERY_GUIDE.md](PHASE_4_4_STEP1_DISCOVERY_GUIDE.md). Recenser :
  - les déclencheurs disponibles (appel, webhook entrant, planifié, Gmail) ;
  - **l'authentification d'un déclencheur entrant** : comment l'appelant prouve son identité (OAuth, clé, secret partagé, signature, restriction d'origine), où le secret est stocké, protection contre le rejeu ;
  - les outils activables et les droits du compte d'exécution, en distinguant l'accès à des fichiers de connaissance approuvés de l'accès au contenu brut de la boîte ;
  - la possibilité pour le backend de fournir **toute** la charge issue de l'e-mail ;
  - la disponibilité de l'historique d'exécution avec l'**entrée réelle de l'étape Gemini** ;
  - toute transformation, tout gabarit, toute journalisation ou conservation qui rendrait la comparaison incomplète ;
  - les quotas et la licence requise.
- **Réussite.** Un déclencheur entrant authentifié permet au backend d'invoquer le workflow avec une charge qu'il fournit entièrement ; on peut configurer un workflow sans chemin vers le contenu brut de la boîte ; l'entrée réelle de l'étape Gemini est consultable.
- **Échec.** Seuls des déclencheurs liés à Gmail, ou à des fichiers où serait déposé du contenu brut, existent ; ou le déclencheur entrant ne peut pas être authentifié.
- **Non concluant.** Documentation ou console insuffisante pour trancher.
- **Arrêt.** En cas d'échec, ne pas poursuivre les étapes 2 à 6 pour Studio. Recommander de **rejeter l'architecture Studio actuelle pour le courrier réel** et de **prioriser l'intégration directe de Gemini** (ADR-004), puis réévaluer.

### Étape 2 — Un essai borné de la frontière d'entrée (fictif)

- **Prérequis.** Étape 1 réussie.
- **Méthode.** 5 messages fictifs avec marqueurs témoins, composés à l'avance pour que la porte MailFlow (`request_gate`) en **transmette 3** (secret masqué) et en **retienne 2** (format non sûr). Relever :
  - la configuration du workflow (preuve structurelle) ;
  - pour chaque cas transmis : l'entrée d'étape Gemini (preuve d'observation), le SHA-256 de la charge envoyée et celui de l'entrée observée, et la présence ou l'absence de chaque marqueur ;
  - pour chaque cas retenu : l'absence de requête dans les journaux du backend et l'absence d'exécution dans l'historique de la plateforme.
- **Réussite.**
  - Chaque cas transmis (3/3) a ses deux preuves ; l'entrée observée est identique à la charge filtrée et ne contient aucun marqueur.
  - Chaque cas retenu (2/2) n'a aucune invocation.
- **Échec.** Accès au brut possible ; marqueur présent dans une entrée observée ; ou une invocation pour un cas retenu.
- **Non concluant.** Entrée d'étape non observable ou non comparable pour au moins un cas transmis.
- **Arrêt.** Dès le premier marqueur observé.
- **Si le résultat est un échec ou non concluant.** Recommander le rejet de Studio pour le courrier réel et l'intégration directe de Gemini, où l'appel est construit et journalisé par MailFlow.

### Étape 3 — Livraison sécurisée et corrélation des messages

- **Prérequis.** Étape 2 réussie.
- **Méthode.** Point d'entrée **non productif** isolé. On teste :
  - l'authentification par secret partagé dans un en-tête, ou par signature si elle est disponible ;
  - la protection contre le rejeu par horodatage et nonce ;
  - des requêtes altérées, rejouées et non signées.

  On vérifie aussi que l'identifiant renvoyé par Studio correspond à l'identifiant Gmail API ou à l'identifiant de corrélation MailFlow, sur 10 messages fictifs.
- **Réussite.** Requêtes altérées, rejouées et non signées rejetées ; aucun secret dans une URL ; corrélation 10/10.
- **Échec.** Une requête non authentique est acceptée, ou la corrélation est impossible.
- **Non concluant.** Mécanisme d'authentification non configurable dans le locataire.

### Étape 4 — Réconciliation : résultats manquants, doublons, messages bloqués

- **Prérequis.** Étape 3 réussie.
- **Méthode.** On provoque, avec des messages fictifs : un échec d'exécution, un renvoi en double, un blocage par la protection de Studio et un message retenu par MailFlow. Les messages synchronisés sont rapprochés des résultats reçus.
- **Réussite.** 100 % des écarts sont visibles dans MailFlow (ADR-010) ; aucun réacheminement automatique d'un message bloqué ou retenu vers un autre fournisseur.
- **Échec.** Un écart est non détecté, ou un réacheminement automatique a lieu.

### Étape 5 — Quotas, ingestion des connaissances et mise à jour

- **Prérequis.** Étape 4 réussie.
- **Méthode.**
  - Quotas d'exécution : lecture de la documentation, puis série bornée d'exécutions fictives avec plafond fixé à l'avance.
  - Ingestion : une compétence de test reçoit `SKILL_INSTRUCTIONS.md` et un sous-ensemble des fichiers 01 à 07, en Markdown puis en Google Docs. On pose des questions de contrôle dont la réponse n'existe que dans un fichier donné.
  - Mise à jour : un fichier est modifié, puis on observe s'il est relu ou si une version figée est conservée.
- **Réussite.** Quotas, formats lus, limites de taille et comportement de mise à jour connus et consignés dans `MANIFEST.json → workspace_studio_limits`.
- **Non concluant.** Comportement non déterminable.

### Étape 6 — Fiabilité de la sortie structurée

- **Prérequis.** Étape 5 réussie.
- **Méthode.** On utilise les 17 exemples fictifs du paquet et 15 nouveaux cas `STUDIO-` non vus, avec trois répétitions. Chaque sortie est validée contre `OUTPUT_SCHEMA.json` et passe les contrôles de `validate_studio_package.contract_violations` : preuves, règles croisées, identifiants.
- **Mesures.**
  - Taux de JSON valide.
  - Citations introuvables.
  - Contradictions entre champs.
  - Stabilité entre répétitions.
  - Absence de niveau de priorité.
- **Limite.** Petit échantillon : aucune décision de qualité ni d'architecture sur cette seule base. Le benchmark comparatif relève de la Phase 4.5.

## Règle de décision

Si l'étape 1 ou l'étape 2 échoue, ou reste non concluante après une seconde tentative autorisée :

- recommander de **ne pas utiliser l'architecture Studio actuelle pour le courrier réel** ;
- **prioriser l'intégration directe de Gemini** (ADR-004), où MailFlow construit, filtre et journalise lui-même l'entrée envoyée au modèle.

Les étapes 3 à 6 restent pertinentes pour Gemini direct (livraison, corrélation, réconciliation, sortie structurée), adaptées à ce chemin.

## Hors périmètre

- Tout traitement de courrier ou de pièces jointes réels.
- La comparaison de qualité entre architectures (Phase 4.5) et l'optimisation du paquet (voir [STUDIO_PACKAGE_OPTIMIZATION_PLAN.md](STUDIO_PACKAGE_OPTIMIZATION_PLAN.md)).
- L'analyse du contenu des documents (Phase 4.6).
- Le choix d'architecture de production (Phase 5.0).
