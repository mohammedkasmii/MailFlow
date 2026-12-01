# MailFlow V1 — Product Requirements Document (PRD)

**Client :** EXPERTISE SHOUL — cabinet d'expertise automobile  
**Version :** 0.2.3 — projet soumis à validation (contrat V1 faisant foi en §0)  
**Date :** 30 novembre 2026 (v0.1.0 du 27 novembre 2026)  
**Public :** direction, référente messagerie, développeur et responsable infrastructure  
**Référentiel associé :** MailFlow Knowledge Base `1.1.3-draft.1`  
**Statut :** prêt pour conception et prototypage sur données fictives ; non autorisé pour production.

> **Révision 0.2.0 (30/11/2026).** Intègre l'entretien de la référente, l'audit Google et la preuve de concept Workspace Studio : vues métier prioritaires et compteurs (§6.5), résumés e-mail et documents (§6.6), détection des relances (§6.7), navigation révisée (§7), exigences MF-027 à MF-035 (§8), Gmail en lecture seule en V1 avec libellés reportés (§9), orientation IA cloud-primaire (§10), portes de validation en deux temps (§13.2), questions ouvertes (§18). Les passages de la v0.1.0 remplacés sont signalés « (révisé 0.2.0) » ; le reste est inchangé. Décisions : [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md), [DECISION_LOG.md](DECISION_LOG.md).
>
> **Révision 0.2.2 (Phase 4.2.1, 30/11/2026).** Corrections issues de la revue indépendante Codex de la Phase 4.2 : nature des besoins de résumé précisée (§0.1, MF-030, MF-032, §6.6, PRD-D15) ; regroupement des relances conditionné à une identité d'instance de demande validée (§6.7, MF-033) ; libellé de version du référentiel aligné. Aucun changement de périmètre.
>
> **Révision 0.2.3 (Phase 4.3.1, 30/11/2026).** Libellé du référentiel porté à 1.1.3-draft.1 (cas limites EDGE-30 et EDGE-40 alignés sur l'identité d'instance de demande de §6.7 et MF-033). Aucun changement d'exigence.

## 0. Contrat d'exigences V1 faisant foi (Phase 4.2, révisé 4.2.1)

**Règle de préséance.** Cette section est la seule liste faisant foi des exigences V1. Les sections 1–18, y compris le texte v0.1.0 et les amendements 0.2.0 en ligne, sont du contexte et de l'historique. En cas de conflit, cette section l'emporte ; les conflits connus sont listés en §0.4. Aucune exigence ci-dessous n'autorise l'accès à des données réelles, une écriture Gmail ou un déploiement.

**Statuts V1 :** **V1** = dans le périmètre V1 (périmètre confirmé par le demandeur ; critères d'acceptation encore proposés) · **V1-P** = proposée pour V1, à valider · **V1.1** = reportée après la porte B · **EXCLU** = hors V1 · **OUVERT** = décision non prise.

### 0.1 Besoins rapportés par la référente (INT-20261130)

**Source :** entretien du 30/11/2026 rapporté par le développeur ; aucun enregistrement ni transcription n'est disponible pour une vérification indépendante. Les besoins sont énoncés sans solution.

**Nature :** *exigence rapportée* = besoin que la référente a exprimé comme attendu ; *capacité demandée, sous réserve de faisabilité* = besoin exprimé dont la réalisation dépend d'une évaluation technique et d'une autorisation. Tout ce qui relève de la présentation (vues, compteurs, navigation), de la mise en œuvre (format, longueur, moment de génération, fournisseur) ou des politiques de traitement (regroupement, analyse progressive des PJ, planchers) est une **proposition**, en §0.2.

| ID | Besoin rapporté | Nature |
|---|---|---|
| EC-01 | Ne pas manquer d'e-mail important ; réduire la surcharge causée par l'arrivée simultanée de nombreux e-mails | Exigence rapportée |
| EC-02 | Les catégories Devis, Arrêt de valeur et Accord irrévocable doivent être facilement accessibles | Exigence rapportée |
| EC-03 | Le matin, voir combien de demandes sont à traiter dans chacune de ces catégories | Exigence rapportée |
| EC-04 | Distinguer une nouvelle demande d'une relance ; identifier les relances répétées | Exigence rapportée |
| EC-05 | Comprendre vite chaque e-mail : **résumé court en français de chaque e-mail** | Exigence rapportée ; format, longueur, moment de génération et mise en œuvre proposés |
| EC-06 | Savoir si un e-mail a des pièces jointes | Exigence rapportée |
| EC-07 | Comprendre le contenu des documents joints : **résumé des documents** | Capacité demandée, sous réserve de faisabilité technique (Phase 4.6), d'autorisation (Q-32) et de limites de sécurité |
| EC-08 | Les devis doivent toujours recevoir une attention prioritaire | Exigence rapportée |
| EC-09 | Classement automatique, organisation par catégorie, priorisation | Exigence rapportée |
| EC-10 | L'attribution du travail se fait dans l'application métier existante, pas dans MailFlow | Exigence rapportée |

### 0.2 Exigences

| ID | Exigence (résumé) | Statut V1 | Répond à / note |
|---|---|---|---|
| MF-001 | Une boîte Gmail, synchronisation en lecture seule ; sortants pour contexte | V1 | EC-01 ; `gmail.readonly` seul |
| MF-002 | Import historique borné, resynchronisation, fraîcheur | V1-P | Période à approuver (Q-24) |
| MF-003 | Catégories multiples valides, catégorie principale | V1 | EC-09 |
| MF-004 | Priorité unique P1–P4, escalades distinguées | V1-P | EC-09 ; mode de calcul : principe faits → politique proposé (ADR-006) |
| MF-005 | Action requise et revue séparées | V1-P | |
| MF-006 | Texte actuel vs historique du fil | V1-P | |
| MF-007 | Explication avec preuve | V1-P | |
| MF-008 | Références et métadonnées de recherche | V1-P | |
| MF-009 | Examen conditionnel des PJ | V1-P | Étendu par MF-031/032 |
| MF-010 | Notifications d'authentification sans exposition des secrets | V1 | Bloquant sécurité |
| MF-011 | Relances, réclamations, anomalies portail, DSN | V1-P | Partie relances : voir MF-033 |
| MF-012 | Boîte intelligente, filtres, tri, vue urgences | V1-P | Navigation exacte à valider sur prototype |
| MF-013 | Vue des e-mails incertains et erreurs techniques | V1-P | |
| MF-014 | Correction manuelle | V1-P | |
| MF-015 | États de tri réversibles | V1-P | Libellés « Trié/Reporté » vs « Traité/En attente » : OUVERT (Q-31) |
| MF-016 | Revue des messages reportés | V1-P (S) | |
| MF-017 | Ouvrir le message dans Gmail | V1 | |
| MF-018 | Écriture des libellés gérés | **V1.1** | Remplace « M/C » de la v0.1.0 (ADR-007) |
| MF-019 | Réconciliation des libellés gérés | **V1.1** | Remplace « M/P » de la v0.1.0 |
| MF-020 | Comptes nominatifs et accès autorisés | V1 | Liste des utilisateurs : Q-42 |
| MF-021 | Synthèse / statistiques | OUVERT | Divergence REV-A / REV-B ; hors navigation V1 proposée |
| MF-022 | Journal d'audit sans secrets | V1 | |
| MF-023 | Nouvelle urgence et fraîcheur visibles | V1-P | |
| MF-024 | Taxonomie et règles versionnées | V1 | |
| MF-025 | Arrêt sûr et mode dégradé | V1 | |
| MF-026 | Finance, validation devis, envoi, GED, missions | EXCLU | |
| MF-027 | Vues métier prioritaires dans la navigation | V1-P | EC-02, EC-03 ; rattachement aux IDs : Q-27 |
| MF-028 | Compteurs « à traiter » par vue | V1-P | EC-03 ; un regroupement non validé ne réduit jamais un compteur |
| MF-029 | Importance séparée de la priorité ; planchers désactivés | V1-P | EC-08 (exigence rapportée) ; séparation importance/priorité et planchers = solution proposée (D23) ; Q-26, Q-27 |
| MF-030 | Résumé court de la demande actuelle | V1-P | Répond à EC-05, **exigence rapportée** ; V1-P porte sur la solution : format, longueur, moment de génération, preuves et mise en œuvre proposés (Q-29) |
| MF-031 | Détection et type des PJ | V1-P | EC-06 |
| MF-032 | Analyse documentaire progressive à la demande | V1-P (S) | Répond à EC-07, **capacité demandée sous réserve de faisabilité** ; approche progressive = politique de traitement proposée (ADR-008, Proposed) ; faisabilité Phase 4.6 ; autorisation Q-32 |
| MF-033 | Identification des relances ; regroupement désactivé | V1-P | EC-04 ; regroupement seulement sur identité d'instance de demande validée (révisé 4.2.1) ; Q-28 |
| MF-034 | Un message informatif récent ne masque pas une demande urgente non triée | V1-P | EC-01 |
| MF-035 | Visibilité indépendante du fournisseur IA ; aucun contournement d'un blocage sécurité | V1 | EC-01 ; ADR-010 |
| — | Attribution du travail, missions, CRM, réponses automatiques, intégration directe Wexia/Workday | EXCLU | EC-10 ; ADR-009 |
| NF-01 à NF-11 | Exigences non fonctionnelles du §11 | V1-P | Cibles proposées, non mesurées |
| NF-12 | Aucune inférence MailFlow sur le GPU partagé ni sur l'Ollama de Wexia | V1 (contrainte) | ADR-001 ; indépendante du choix cloud |
| NF-13 | Aucune analyse IA de données réelles sans autorisation écrite de la direction | V1 (contrainte) | Q-32 |

### 0.3 Décisions d'architecture encore ouvertes

Fournisseur IA (Studio / Vertex direct / hybride) et orientation cloud-primaire : Proposed (ADR-002 à ADR-005). Faits → politique : principe proposé (ADR-006). Ce contrat ne présuppose aucun fournisseur.

### 0.4 Conflits historiques remplacés

| Texte historique | Statut | Remplacé par |
|---|---|---|
| §6.3 « un devis n'est pas toujours P3 » et signal P3 « Devis initial » | En tension | MF-029 (plancher proposé, désactivé) |
| §6.4 et §5 étape 5 : libellés « Traité » / « En attente » | OUVERT | MF-015, Q-31 |
| §7 navigation v0.1.0 et navigation 0.2.0 | Aucune n'est contractuelle | MF-012, MF-027 ; prototype |
| MF-018, MF-019, §9.2 libellés, §9.3 réconciliation, §14 étape 5 | Reportés | V1.1 |
| §10 paragraphe v0.1.0 (local-first, cloud désactivé par défaut) | Remplacé | NF-12 ; ADR-002 (Proposed) |
| §10 révisé 0.2.0 « L'IA de production sera cloud » | Atténué (4.2) | ADR-002 Proposed : orientation non décidée |
| §13.2 porte unique (P1 ≥ 98 %, macro-F1 ≥ 85 %) | Aspiration | Portes A/B proposées (D40) |
| §6.7 0.2.0 « regroupement déterministe sur le même fil » et MF-028 « relances groupées comptées une fois » | Remplacés | MF-033, MF-028 révisés 4.2 |
| Statuts « M/C » de MF-027, MF-028, MF-030, MF-031, MF-033 et « S/C » de MF-032 | Remplacés | « M/P » / « S/P » : besoin rapporté (EC), solution proposée |
| §6.6 « C pour le besoin » et PRD-D15 « C », couvrant ensemble résumés e-mail et documents | Précisés (4.2.1) | EC-05 (exigence rapportée) ; EC-07 (capacité sous réserve de faisabilité) |
| §6.7 et MF-033 (4.2) : « même référence + même type + marqueur » suffit pour regrouper | Remplacés (4.2.1) | MF-033 : identité d'instance de demande validée requise |

## 1. Résumé exécutif

MailFlow est une application web autonome qui aide la personne responsable de la messagerie à repérer, organiser et traiter les e-mails professionnels importants. Le problème principal n'est pas l'absence d'un logiciel de gestion des expertises : Wexia remplit déjà ce rôle. Le problème est la difficulté à distinguer, dans un volume élevé de messages, les demandes qui nécessitent une attention prioritaire.

MailFlow analyse les messages reçus, leur attribue une ou plusieurs catégories et une priorité, explique les signaux utiles, et les présente dans une boîte intelligente. Une file de traitement simple, proposée dans cette version du PRD, permet à l'utilisatrice de confirmer qu'elle a pris en charge un message ou qu'elle attend un élément. Gmail reste l'outil de communication ; Wexia reste le référentiel opérationnel des missions. Aucun changement de statut d'e-mail ne vaut validation de devis, clôture d'expertise ou décision métier.

**Promesse produit :** ouvrir une boîte de réception organisée, repérer les demandes importantes et savoir quels messages restent à examiner, sans relire toute la messagerie ni saisir une seconde fois les dossiers de Wexia.

## 2. Sources, statuts et hypothèses

| Référence | Source | Usage |
|---|---|---|
| S-PROD | Échanges de cadrage MailFlow, dont les dernières précisions du demandeur | Périmètre, utilisateurs, fonctionnement actuel |
| S-OWNER | Proposition de l'IA transmise par le propriétaire | Pistes de valeur et évolutions, pas engagement contractuel |
| S-KB | `MailFlow-Knowledge-Base-v1`, notamment `BUSINESS_CONTEXT.md`, `DECISION_LOG.md`, `taxonomy.json`, `priority_rules.json`, `open_questions.json` | Référentiel métier candidat, risques, cas et règles |
| S-INFRA | Relevés du serveur Ubuntu et inventaire GPU/Ollama du 27/11/2026 | Faisabilité préliminaire et contraintes d'isolation |
| S-INT (INT-20261130) | Entretien de la référente à l'agence, 30/11/2026 | Besoins confirmés (EMPLOYEE_CONFIRMED) ; pas d'approbation direction |
| S-GWS (GWS-20261130) | Investigation Workspace / Google Cloud, 30/11/2026 | Configuration constatée, non revérifiée |
| S-STUDIO (STUDIO-20261130) | Preuve de concept Workspace Studio, 30/11/2026 | Expérience observée manuellement (5 cas synthétiques + 1 injection) |
| S-REV (REV-A, REV-B, MPR) | Deux revues d'architecture indépendantes et rapport maître | Recommandations, non vérifiées |

Les observations Gmail du référentiel proviennent des audits Gemini ; elles n'ont pas été reproduites par une extraction indépendante. Le volume de 50–200 e-mails/jour annoncé dans S-OWNER est une estimation ; le volume entrant exact reste à mesurer. Les exemples de ce PRD sont fictifs. Les fichiers de recherche contenant des informations personnelles restent privés.

Convention de statut : **C** = confirmé par le demandeur dans le cadrage (pas nécessairement signé par le propriétaire) ; **P** = proposition de produit ou d'acceptation à valider ; **O** = décision ouverte. Une exigence P peut être implémentée avec des fixtures, mais ne justifie pas à elle seule une mise en production.

## 3. Problème et objectifs

### 3.1 Situation actuelle (C)

Une employée est principalement responsable de la messagerie. Un ou deux autres collaborateurs peuvent intervenir, mais rarement. Elle consulte les e-mails dans Gmail ; certains sont imprimés, d'autres simplement ouverts. Les missions et leur suivi sont gérés dans Wexia. Les e-mails importants peuvent passer inaperçus au milieu du flux. La méthode exacte de clôture d'un e-mail reste à observer ; aucun statut de traitement ne peut être déduit de manière fiable d'une lecture, d'une impression ou d'une réponse.

**Ajout 0.2.0 (S-INT, C) :** la difficulté principale est l'arrivée simultanée de nombreux e-mails. Un agent envoie un devis puis des relances à quelques minutes d'intervalle ; la boîte se remplit et il devient difficile de distinguer une nouvelle demande d'une relance. Le matin, la référente veut voir combien de demandes sont à traiter par catégorie, puis elle répartit le travail dans l'application métier existante (Wexia ; « Workday » mentionné, à confirmer — Q-30).

### 3.2 Objectifs (P)

- Faire ressortir les réclamations, relances, incidents critiques, demandes urgentes et nouvelles demandes d'expertise réellement actionnables.
- Réduire le temps consacré au tri et à la recherche de messages.
- Proposer une organisation quotidienne compréhensible, avec le minimum de clics.
- Donner une vue fiable des messages à examiner et en attente, sans prétendre connaître l'état du dossier Wexia.
- Maintenir le fonctionnement habituel de Gmail et la stabilité des services existants.

Objectifs confirmés par la référente (C, 0.2.0) :

- Ne pas manquer d'e-mail important ; réduire la surcharge de la boîte.
- Classer et prioriser automatiquement ; organiser par catégorie métier.
- Comprendre vite chaque demande grâce à un résumé court en français de l'e-mail et, si possible, de ses documents.
- Voir le volume de travail en attente par catégorie, en particulier Devis, Arrêts de valeur et Accords irrévocables.
- Repérer les relances répétées pour ne pas les traiter comme des demandes nouvelles.

### 3.3 Hors périmètre

| Exclusion V1 | Raison |
|---|---|
| Création, affectation, suivi ou clôture de missions ; synchronisation Wexia et portails assureurs | Wexia gère déjà ces opérations |
| Validation de devis, décision d'expertise, règlement, action financière | Décision métier humaine, hors messagerie |
| Brouillons générés, réponses automatiques ou envoi après autorisation | Aucun envoi par MailFlow V1, même avec validation |
| GED, archivage Google Drive, registre Sheets, extraction systématique HT/TVA/TTC, dédoublonnage documentaire | Extension documentaire non approuvée |
| CRM, tâches attribuées, Kanban d'équipe, suivi de productivité individuelle | Une utilisatrice principale ; éviter un second outil métier |
| Multi-boîte, SaaS multi-client, application mobile native | Complexité inutile pour le premier déploiement |
| Suppression, archivage, déplacement, modification lu/non lu ou étoile dans Gmail | Contrainte de non-altération ; seules écritures de libellés MailFlow autorisées après approbation (reportées après le pilote, révisé 0.2.0) |
| Attribution ou répartition du travail entre employés dans MailFlow ; tableau d'affectation (C, 0.2.0) | La référente répartit le travail dans l'application métier existante |
| Intégration directe avec Wexia/Workday en V1 (C, 0.2.0) | MailFlow identifie et organise ; l'application métier opère |
| Inférence IA sur le GPU partagé ou l'Ollama de Wexia (révisé 0.2.0) | Priorité absolue de Wexia ; ADR-001 |

Les idées du propriétaire transmises par son IA (documents, missions, validation et réponses, Drive/Sheets) sont des évolutions potentielles. Elles ne sont pas considérées comme des exigences approuvées. MailFlow V1 peut identifier des devis ou factures et extraire une référence utile à la recherche, mais ne gère pas leur cycle de validation.

## 4. Utilisateurs et accès

| Profil | Besoin | Droits proposés (P) |
|---|---|---|
| Référente messagerie | Traiter les e-mails chaque jour | Consulter, rechercher, ouvrir Gmail, imprimer via Gmail, corriger catégories/priorité, modifier l'état de traitement |
| Collaborateur occasionnel | Assurer une continuité ponctuelle | Mêmes droits opérationnels si habilité, compte nominatif distinct |
| Administrateur habilité | Configurer et surveiller le service | Gérer les comptes, synchronisation, paramètres approuvés, diagnostics et audit ; pas de droit métier implicite |
| Direction | Suivre la qualité du flux si souhaité | Vue de synthèse en lecture seule, option à confirmer |

Une seule boîte Gmail connectée, plusieurs comptes MailFlow au maximum selon les personnes autorisées. Tous voient le même état de traitement partagé ; pas de file personnelle ni d'attribution de dossier. Le compte Gmail connecté n'est pas le compte de connexion de chaque collaborateur. Le mode d'authentification final relève de la conception technique. L'accès nominatif et la révocation sont requis dans la proposition ; l'accès au contenu est limité aux personnes autorisées par la direction.

## 5. Expérience quotidienne proposée

1. En début de journée, l'utilisatrice ouvre la boîte intelligente : synchronisation visible, urgences non traitées (y compris des jours précédents), éléments en attente à revoir et messages à vérifier.
2. Elle examine les urgences, puis les autres messages importants. Un nouveau P1 apparaît sans attendre la fin du traitement de la liste ; une panne de synchronisation est affichée clairement.
3. Elle filtre les messages courants selon le besoin : missions, devis et accords, factures, rapports, pièces justificatives, etc.
4. Depuis la fiche d'e-mail, elle lit l'extrait utile et l'explication ; elle ouvre le message dans Gmail pour consulter les pièces, imprimer ou répondre. Elle effectue toute opération de mission dans Wexia, séparément.
5. Si elle a fait ce qui était nécessaire pour ce message, elle peut le marquer `Traité`. Si elle attend un élément externe, elle peut le placer `En attente`, éventuellement avec une date de revue. Sinon il reste `À traiter`.
6. En fin de journée, elle contrôle les urgences, messages non analysés et attentes échues. Le lendemain, les messages non traités restent visibles ; aucun effacement automatique du backlog.

L'état de traitement manuel est une **extension proposée** au périmètre initial classification/priorisation. L'employée n'a pas à remplir un formulaire par message. Les corrections de classification sont facultatives, mais une incertitude doit rester visible.

## 6. Modèle fonctionnel d'un e-mail

### 6.1 Dimensions indépendantes (P)

| Dimension | Valeurs / sens | Autorité |
|---|---|---|
| Catégories | Une ou plusieurs catégories du référentiel ; une principale pour l'affichage | Analyse + correction humaine |
| Priorité | P1–P4, distincte de la catégorie | Analyse + correction humaine |
| Action métier requise | Oui / non / inconnue | Estimation explicable ; correction humaine |
| Revue de classification | Requise / non requise | Incertitude, manque de contexte ou erreur ; correction humaine |
| Traitement de l'e-mail | À traiter / En attente / Traité ; information hors file | Décision humaine ; initialisation contrôlée |
| État technique | À analyser / Analysé / Erreur / Exclu par sécurité ; ajout 0.2.0 : En cours d'analyse / Analyse en attente / Bloqué par sécurité | Système |
| État de la mission | Non disponible dans MailFlow | Wexia uniquement |
| Importance métier (0.2.0) | Haute / standard, attachée à une vue ou catégorie ; distincte de la priorité | Référente (déclarée) |
| Analyse documentaire requise (0.2.0) | Oui / non / inconnue ; distincte de la revue de classification | Analyse + correction humaine |
| Groupe de relances (0.2.0) | Messages rattachés à une même demande, nombre de relances | Système ; regroupement inter-fils seulement sur référence fiable |

La revue de classification n'est pas une quatrième priorité. Un P1 peut aussi être à vérifier. Une notification automatique peut demander une action. Un e-mail P4 n'est pas automatiquement « traité ». Le statut de lecture Gmail est distinct. Les messages de sécurité connus (OTP) ne nécessitent pas d'inférence et ne doivent pas exposer les codes dans l'application ou ses logs.

### 6.2 Catégories (P)

Les 19 entrées de `taxonomy.json` sont la base détaillée (18 catégories métier/techniques + une sentinelle à qualifier). Les vues visibles peuvent regrouper les sous-catégories, sans supprimer leurs identifiants internes.

| Vue proposée | ID de référence |
|---|---|
| Missions | CAT_MISSION_EXPERTISE |
| Documents | CAT_DOCS_BASE |
| Devis et accords | CAT_DEVIS |
| Factures et fin de travaux | CAT_FACTURE |
| Forfaits et quittances | CAT_FORFAIT_QUITTANCE |
| Contradictoire et arbitrage | CAT_CONTRADICTOIRE_ARBITRAGE |
| Rapports et publication | CAT_RAPPORT_PUBLICATION |
| Rectifications et garanties | CAT_RECTIFICATION_GARANTIE |
| Réclamations | CAT_RECLAMATION_ESCALADE |
| Relances | CAT_RELANCE_SUIVI |
| Reporting | CAT_REPORTING_PILOTAGE |
| Comptabilité et honoraires | CAT_COMPTA_HONORAIRES |
| Incidents de messagerie | CAT_INCIDENT_MESSAGERIE |
| À qualifier (sentinelle interne) | CAT_A_QUALIFIER |
| Judiciaire | CAT_JUDICIAIRE |
| Réforme économique | CAT_REFORME_ECONOMIQUE |
| Notifications et sécurité | CAT_AUTO_SYSTEME |
| Information | CAT_INFO_SUIVI |
| Administration interne | CAT_ADMIN_INTERNE |

Un rappel de devis peut avoir `CAT_DEVIS` et `CAT_RELANCE_SUIVI`. Les vues sont des filtres, pas des déplacements de messages. Les catégories de navigation principales proposées sont Missions, Devis et accords, Factures, Rapports, Relances, Réclamations et Documents ; les autres restent accessibles via filtres.

### 6.3 Priorités (P)

| Niveau | Sens | Exemple indicatif |
|---|---|---|
| P1 — Urgent | Risque important ou urgence justifiée par le message et son contexte | Escalade direction, incident de livraison critique, réclamation formelle, échéance critique |
| P2 — Important | Attention prioritaire sans preuve suffisante d'urgence immédiate | Demande sensible de validation, relance significative, mission avec contrainte explicite |
| P3 — Normal | Flux courant ou qualification nécessaire sans urgence détectée | Devis initial, facture, mission courante, document demandé |
| P4 — Information | Pas d'action identifiée sur preuve suffisante | Accusé simple, notification informative vérifiée |

Une mission n'est pas toujours P2 ; un devis n'est pas toujours P3 (révisé 0.2.0 : un devis actif à traiter reçoit un plancher candidat P2, voir §6.5). La priorité suit les critères actuels, pas un mappage fixe catégorie→priorité. `ESCALADE_DIRECTION` est un indicateur séparé ; P0 n'existe pas. Les seuils de relances, délais HIFAD/CID, âge et critères d'urgence restent non exécutables tant que non approuvés. Les messages ambigus ne sont jamais relégués en P4 uniquement faute de texte.

### 6.4 État de traitement (P — à approuver avant pilote)

| État | Règle |
|---|---|
| À traiter | Initial pour un entrant récent actionnable ou incertain ; priorité/revue visibles |
| En attente | Choix humain ; raison courte et date de revue facultatives ; visible sans échéance |
| Traité | Confirmation explicite d'une personne autorisée ; signifie que l'e-mail a été pris en charge, pas que la mission est terminée |
| Information | Vue calculée pour un message réellement non actionnable et sans urgence/revue ; ce n'est pas une confirmation humaine de traitement |

**Révisé 0.2.0 — vocabulaire proposé (Q-31) :** « Trié » à la place de « Traité » (ce dernier évoque un dossier résolu) et « Reporté au … » (date de réapparition) à la place de « En attente ». À valider avec la référente ; les deux jeux de libellés restent candidats.

Transitions permises entre les trois états de travail, y compris réouverture. Un clic de traitement doit être annulable ; enregistrer acteur, date, ancien/nouvel état et source. Si deux utilisateurs modifient simultanément, une action sur version périmée est refusée et l'état actualisé est montré. Une reclassification ne supprime jamais silencieusement un état confirmé ; un conflit entre nouvelle urgence et ancien état déclenche une indication de réexamen. Un nouveau message actionnable dans un fil déjà traité reçoit son propre état `À traiter` ; il ne rouvre pas artificiellement tous les anciens messages. Les attentes échues remontent dans une vue dédiée, sans changement automatique de priorité ni envoi de rappel à un tiers.

**Import historique :** les anciens messages ne sont pas déclarés traités ni tous transformés en nouvelles tâches. Proposition : importer 30 jours + non lus pertinents plus anciens ; distinguer `Historique non évalué` comme provenance de traitement, visible dans une vue de tri initial, promouvoir manuellement les demandes encore actives ; P1 et revue restent visibles. Les nouveaux messages reçus après le point de démarrage entrent dans la file selon les règles ci-dessus. Ne pas importer tous les 151 879 messages rapportés par Gemini. La période et la stratégie de tri initial doivent être approuvées.

### 6.5 Vues métier prioritaires et compteurs (C/P, 0.2.0)

| Vue | Rattachement proposé (P, Q-27) | Importance (C) | Plancher candidat (P, désactivé) |
|---|---|---|---|
| Devis | `CAT_DEVIS` (toutes sous-catégories) | Haute — « toujours prioritaire » | P2 si devis actif, action requise, à traiter ; P1 seulement sur signal réel (échéance du jour ou dépassée, véhicule immobilisé, escalade, seuil de relances validé) |
| Arrêts de valeur | `CAT_REFORME_ECONOMIQUE / SUB_ARRET_VALEURS` | Haute | Non validé (proposition atelier P2) |
| Accords irrévocables | `CAT_FORFAIT_QUITTANCE / SUB_LETTRE_IRREVOCABLE_EPAVE` | Haute | Non validé (proposition atelier P2) |

Règles :

- Importance métier, urgence actuelle, action encore requise et état de tri sont quatre notions distinctes. Une catégorie importante n'est pas P1 par défaut.
- Plusieurs relances reçues en quelques minutes ne rendent pas une demande urgente à elles seules.
- Compteur « à traiter » d'une vue = demandes dont la demande actuelle relève de la vue, action oui ou inconnue, état À traiter. Tant que le regroupement des relances n'est pas validé et activé (Q-28), chaque e-mail compte individuellement ; les relances possibles sont signalées à part et ne réduisent jamais un compteur (révisé 4.2).
- Un message multi-catégorie compte dans chaque vue concernée, une seule fois dans le total.
- Les messages en cours d'analyse, bloqués ou en erreur sont comptés à part, jamais omis.
- Un compteur compte des demandes e-mail, pas des missions.

Référentiel : `taxonomy.json → employee_focus_views`, `priority_rules.json → policy.category_priority_floors`.

### 6.6 Résumés e-mail et documents (révisé 4.2.1)

Résumé des e-mails : **exigence rapportée** par la référente (EC-05). Résumé des documents : **capacité demandée, sous réserve de faisabilité** technique, d'autorisation et de sécurité (EC-07). Les deux descriptions ci-dessous sont des **propositions** de présentation et de mise en œuvre.

- **Résumé e-mail :** une à deux phrases en français sur la demande actuelle (hors historique cité), avec les preuves citées depuis le texte actuel. Format exact à valider (Q-29).
- **Résumé documentaire (si faisable) :** par PJ analysée, type de document, faits pertinents, valeurs incertaines signalées, provenance (fichier, page, méthode).
- Les deux résumés sont affichés séparément. Un résumé n'est jamais une décision métier : il n'approuve pas un devis et ne valide pas un montant.
- Traitement progressif et à la demande : §10 et `attachment_types.json → policy.progressive_processing_candidate`.

### 6.7 Relances (besoin : C ; solution : P, désactivée — révisé 4.2)

**Besoin confirmé (EC-04) :** identifier les relances répétées d'une même demande. **Solution proposée, désactivée jusqu'à validation et sans effet sur les compteurs ni la priorité :**

- Le même fil Gmail **ne suffit pas** : un fil peut changer de demande (devis puis facture), porter plusieurs dossiers ou garder un objet périmé.
- Même fil, même référence de dossier et même type de demande **ne suffisent pas non plus** (révisé 4.2.1) : un devis modifié ou complémentaire sur le même dossier est une autre demande.
- Regroupement candidat seulement si l'**identité de l'instance de demande** est établie et validée : un identifiant d'instance présent dans le texte actuel de chaque message (numéro de devis, de facture ou de demande, ou référence explicite au message initial), égal après normalisation, avec un marqueur de relance et sans indice de nouvelle version (« modifié », « nouveau », « complémentaire », « annule et remplace », montant ou version différents). La méthode d'identification reste à valider (Q-28). L'objet seul n'est jamais une preuve.
- Fils différents : mêmes exigences, plus organisation émettrice cohérente ; jamais sur la seule plaque.
- Plusieurs dossiers, plusieurs instances, identifiant absent, ambigu ou contradictoire, demande différente : messages séparés ; au plus un indicateur « relance possible » sans fusion.
- Chaque e-mail original reste accessible avec sa propre classification.
- Un message informatif récent (remerciement, accusé) ne masque jamais une demande plus ancienne non triée de priorité supérieure.
- Seuils (nombre de relances pour P1, fenêtre de regroupement) : null jusqu'à validation (Q-28).

## 7. Écrans et navigation

Interface en français, desktop-first, utilisable sur un poste de bureau avec souris et clavier. Le contenu original des e-mails garde sa langue. Pas de traduction automatique requise. Les composants, couleurs et densité définitifs feront l'objet de maquettes UX. Une couleur n'est jamais le seul signal de priorité.

| Écran / vue | Informations principales | Actions principales |
|---|---|---|
| Boîte intelligente (accueil) | Liste des messages, expéditeur, objet, date, priorité, catégories, état, PJ, revue, synchronisation | Filtrer, rechercher, sélectionner, traiter |
| Urgents | P1 actifs, y compris en attente, historique non évalué et à vérifier | Ouvrir, corriger, traiter, réexaminer |
| À traiter | Messages actionnables ou incertains, non traités | Traitement unitaire, filtres |
| En attente | Motif, date de revue éventuelle, âge du message | Réexaminer, modifier l'attente, traiter |
| À vérifier / non analysés | Incertitude de classification, PJ opaque, erreur technique | Lire, qualifier, corriger, relancer analyse autorisée |
| Information / Traités / Tous | Vues séparées, consultables et filtrables | Retrouver, rouvrir un message, corriger |
| Incidents de messagerie | Échecs/délais DSN, destinataire concerné, lien vers envoi si établi | Examiner dans Gmail ; aucune réexpédition automatique |
| Fiche e-mail | Texte récent, explication, références, pièces jointes, contexte pertinent, état, corrections | Ouvrir Gmail, modifier état et classification |
| Synthèse | Compteurs par période/priorité/catégorie/état, qualité et synchronisation | Filtrer et accéder à la liste correspondant au compteur |
| Paramètres / administration | Connexion boîte, règles approuvées, comptes et diagnostics | Actions d'administration autorisées ; pas d'accès aux secrets en clair |

Les vues ne sont pas des modules indépendants : elles réutilisent la même liste et la même fiche. Navigation principale : Boîte intelligente, Urgents, En attente, À vérifier, Incidents ; catégories accessibles en filtres persistants. Tous et Traités restent accessibles. La synthèse est secondaire, pas l'écran d'accueil obligatoire.

**Navigation révisée 0.2.0 (P, à valider sur prototype) :** À traiter · Urgents · **Devis** · **Arrêts de valeur** · **Accords irrévocables** · Relances · À vérifier · Tous les e-mails · Recherche. Chaque entrée affiche son compteur « à traiter ». Reportés et Incidents restent accessibles (filtre ou entrée secondaire) ; Paramètres réservé à l'administrateur. La page Statistiques n'est pas en V1 (divergence REV-A/REV-B, décision ouverte).

**Liste centrée conversation (P, 0.2.0) :** une ligne par conversation Gmail, affichant la priorité la plus haute **non triée** parmi ses messages entrants (pas seulement celle du dernier message), le nombre de relances et le dernier état d'analyse. La classification reste au niveau message et chaque message original reste accessible.

Chaque ligne montre : objet, expéditeur, heure de réception, priorité (texte + position, la couleur ne fait que renforcer), catégories, résumé court, action requise, présence et type de PJ, nombre de relances liées, état d'analyse et de synchronisation. Exemples d'interface fictifs uniquement. Pas de tableau d'affectation ni d'écran de mission.

### 7.1 Organisation de la liste

- Tri par défaut des urgences actives, puis P2, P3 ; dans un même niveau, ordre chronologique proposé du plus ancien au plus récent pour limiter l'oubli. Tri récent disponible. Le tri initial du backlog historique est une vue distincte.
- Filtres cumulables par priorité, état, revue, catégorie(s), organisme, période, présence PJ ; recherche combinable et réinitialisable.
- Afficher les messages non classés et erreurs séparément, sans les compter comme P4 ; P1 en attente ou à vérifier visible dans Urgents. Les P1 traités restent consultables dans Tous/Traités ; réexamen visible si nouvelle preuve.
- Compteurs indiquant le périmètre (messages, pas fils ni missions), la période et le dernier succès de synchronisation. Un e-mail multicatégorie compte une fois dans le total ; les compteurs par catégorie peuvent se chevaucher.
- Mise à jour sans perdre l'e-mail sélectionné ; navigation clavier et messages d'erreur explicites. Afficher la nouvelle urgence sans interrompre une action en cours.

### 7.2 Fiche d'e-mail

Exemple fictif : `RE: Devis additif — rappel` ; priorité P1 si escalade réellement établie ; catégories Devis + Relances ; action estimée : oui ; état : À traiter ; justification : « Le nouveau message signale plusieurs rappels concernant le même accord. » L'explication pointe vers l'extrait pertinent, sans reproduire inutilement des données personnelles. Les références sont présentées avec leur provenance. Les messages cités sont distingués du texte actuel. Un lien Gmail ouvre le fil ou message correspondant lorsque le compte est autorisé ; ne pas promettre un accès à un document non disponible.

**Ajout 0.2.0 :** la fiche affiche aussi le résumé e-mail (§6.6), les preuves citées depuis le texte actuel, la liste des PJ avec type détecté, le résumé documentaire quand il existe (sinon un bouton « Analyser le document » si autorisé), et le groupe de relances avec accès à chaque message. Aperçu en texte brut par défaut ; le rendu HTML riche reste dans Gmail (D39).

L'impression en V1 se fait via Gmail ouvert par ce lien : pas de déclenchement automatique d'imprimante, pas d'affirmation qu'un mail imprimé a été traité. Un bouton d'impression natif MailFlow est une amélioration optionnelle si l'atelier le justifie.

## 8. Exigences fonctionnelles et critères d'acceptation

Priorisation : **M** = indispensable au périmètre proposé V1 ; **S** = souhaitable, peut être reporté sans dégrader la détection critique ; **L** = ultérieur. Le statut C/P/O reste distinct de M/S/L. Les tests ci-dessous sont des critères cibles, non des résultats exécutés.

| ID | Exigence | Rang / statut | Critère d'acceptation |
|---|---|---|---|
| MF-001 | Connecter une seule boîte Gmail et synchroniser les entrants ; lire les sortants uniquement pour contexte et incidents | M/C | Sur fixture de synchronisation, un identifiant Gmail ne crée qu'un enregistrement ; une reprise n'omet pas de message ; aucune écriture en mode lecture seule |
| MF-002 | Import historique borné, resynchronisation et état de fraîcheur | M/P | Les anciens messages sont identifiés comme historique ; une panne/cursor expiré déclenche reprise contrôlée et avertissement ; aucun traitement fictif |
| MF-003 | Classifier un message en catégories multiples valides et afficher une catégorie principale | M/C | Un rappel de devis peut afficher Devis et Relances ; les IDs inconnus sont rejetés ou dirigés en revue |
| MF-004 | Calculer une priorité unique P1–P4 et distinguer les escalades | M/P | Un ancien P0 est remplacé par P1 + indicateur si justifié ; un ancien mot URGENT cité ne suffit pas ; P1 toujours identifiable |
| MF-005 | Déterminer l'action attendue (oui/non/inconnue) et la revue séparément | M/P | Un scan opaque sans texte reste visible et à vérifier ; aucun P4 sur simple manque d'information |
| MF-006 | Tenir compte de l'historique utile du fil et du nouveau texte | M/P | Une facture dans un ancien fil Devis est classée selon le contenu actuel ; un accusé ne devient pas urgent à cause d'une vieille plainte résolue explicitement |
| MF-007 | Expliquer le résultat avec preuve et indiquer la source | M/P | Chaque analyse affichée expose une raison courte et les signaux pertinents ; toute donnée non établie reste inconnue ; aucune référence inventée |
| MF-008 | Extraire références et métadonnées utiles à la recherche | M/P | Deux sinistres partageant la même plaque restent distincts ; plusieurs références sont conservées avec provenance ; rechercher une plaque ne fusionne aucun dossier |
| MF-009 | Examiner conditionnellement les PJ | M/P | Corps et métadonnées suffisent quand explicites ; un scan non qualifiable est revu ; aucune extraction systématique des montants, ni archive de binaires |
| MF-010 | Détecter notifications informatives et authentification sans exposition des secrets | M/P | OTP reconnu ne déclenche pas IA ; son code est absent des payloads, index, UI et logs ; une notification de mission OmegaFlow reste actionnable si preuve |
| MF-011 | Détecter relances, réclamations, anomalies portail et DSN | M/P | Compter les relances pertinentes, pas tous les entrants ; distinguer retard/échec, destinataire, envoi original si preuve ; aucune correction automatique de destinataire |
| MF-012 | Présenter boîte intelligente, filtres, tri et vue urgences | M/P | Les fixtures P1, même en attente ou à vérifier, remontent ; filtres cumulés donnent les messages attendus ; pas de compteur double dans le total |
| MF-013 | Fournir une vue des e-mails incertains et erreurs techniques | M/P | Une panne modèle n'efface ni ne classe automatiquement P4 un message ; reprise ou revue possible, indicateur explicite |
| MF-014 | Corriger manuellement catégorie/priorité/action/revue | M/P | Correction persistée avec auteur et date ; une nouvelle analyse ne l'écrase pas ; retour à l'analyse auto explicite |
| MF-015 | Proposer trois états de traitement indépendants et réversibles | M/P | Lecture, impression, réponse et Wexia ne changent pas l'état automatiquement ; un nouvel entrant du même fil reçoit son propre état ; modification concurrente détectée |
| MF-016 | Gérer la revue des messages en attente | S/P | Une date de revue échue fait remonter le message ; une attente sans date est consultable ; aucune notification externe automatique |
| MF-017 | Ouvrir le message dans Gmail | M/P | Lien testable avec boîte connectée, permet lecture, impression et réponse manuelles ; MailFlow n'envoie pas le mail |
| MF-018 | Synchroniser les libellés gérés sans autre mutation Gmail | M/C | Après autorisation écriture, seules opérations allowlist MailFlow sont émises ; INBOX, UNREAD, STARRED, labels existants sont préservés ; replay idempotent |
| MF-019 | Réconcilier les modifications humaines de libellés gérés | M/P | Changement valide de priorité/état est pris en compte ; plusieurs priorités ou conflits sont signalés sans écrasement silencieux ; événements d'écriture propres ne bouclent pas |
| MF-020 | Comptes nominatifs et accès autorisés | M/P | Un compte non autorisé ou révoqué ne lit ni corps ni PJ ; actions humaines auditables ; droits admin testés séparément |
| MF-021 | Synthèse de la messagerie et de la santé technique | S/P | Compteurs calculés sur périmètre affiché ; accès à leur liste ; aucune statistique de clôture des missions Wexia |
| MF-022 | Journal d'audit sans secrets ni contenu intégral | M/P | Trace de classification, correction, statut, synchronisation/écriture et erreurs ; pas de token, OTP ni PJ brute dans les logs |
| MF-023 | Mettre en évidence une nouvelle urgence et la fraîcheur de la boîte | M/P | Nouvelle P1 visible au prochain rafraîchissement ; si données périmées, bannière ; aucune notification desktop obligatoire |
| MF-024 | Configuration contrôlée de la taxonomie et des règles | M/P | Version de référentiel identifiable dans chaque analyse ; un candidat non approuvé ne devient pas une règle de production par import JSON |
| MF-025 | Arrêt sûr et mode dégradé | M/P | Si Gmail ou IA indisponible, lecture du cache autorisé et file durable ; arrêt immédiat des écritures sans supprimer les mails ; reprise sans doublon |
| MF-026 | Extraction financière exhaustive, validation devis, envoi, GED, missions | L/C (exclus V1) | Aucun écran, endpoint ni scope de mutation pour ces opérations dans la version livrée |

**Révisions 0.2.0 des exigences existantes :** MF-018 et MF-019 passent de M à **L** (V1.1, après porte B et approbation écriture distincte — ADR-007). MF-009 est étendu par MF-031/MF-032. MF-015 : libellés d'état à valider (Q-31).

**Nouvelles exigences 0.2.0 :**

| ID | Exigence | Rang / statut | Critère d'acceptation |
|---|---|---|---|
| MF-027 | Vues métier prioritaires Devis, Arrêts de valeur, Accords irrévocables, accessibles depuis la navigation principale | M/P (répond à EC-02, EC-03 ; révisé 4.2) | Sur fixtures, chaque demande relevant d'une vue y apparaît ; un devis présent seulement dans l'historique cité n'y apparaît pas |
| MF-028 | Compteurs « à traiter » par vue et au total | M/P (répond à EC-03 ; révisé 4.2) | Compteurs égaux au nombre d'e-mails listés par la vue ; un regroupement non validé ne réduit jamais un compteur ; messages non analysés/bloqués comptés à part ; aucun double compte dans le total |
| MF-029 | Importance métier séparée de la priorité ; planchers configurables, désactivés tant que non validés | M/P | Un devis actif sans signal d'urgence reste P2 si le plancher est activé, jamais P1 sur la seule catégorie ; une rafale de relances seule ne produit pas P1 |
| MF-030 | Résumé court en français de la demande actuelle | M/P (répond à EC-05, exigence rapportée ; solution proposée ; révisé 4.2.1) | Chaque analyse affiche un résumé ; aucun fait absent du texte actuel ; historique cité exclu ou signalé |
| MF-031 | Détection et type des PJ | M/P (répond à EC-06 ; révisé 4.2) | Chaque PJ listée avec nom, type détecté (pas seulement l'extension), taille ; PJ non supportée signalée |
| MF-032 | Analyse et résumé documentaire progressifs, à la demande | S/P (répond à EC-07, capacité sous réserve de faisabilité ; révisé 4.2.1) | Pas d'analyse IA systématique ; analyse déclenchée seulement si nécessaire et autorisée ; résumé avec provenance (fichier, page) ; valeurs illisibles marquées incertaines ; aucune approbation ni validation de montant |
| MF-033 | Identification des relances ; regroupement candidat désactivé | M/P (répond à EC-04 ; révisé 4.2.1) | Relance identifiée par marqueur dans le texte actuel ; aucun regroupement sur le seul même fil, ni sur la seule paire référence + type ; regroupement seulement sur identité d'instance de demande validée ; nouvelle version ou instance différente → séparé ; ambigu → séparé ; aucun effet sur compteurs ni priorité tant que non validé ; chaque e-mail original accessible ; jamais de fusion sur la plaque seule |
| MF-034 | Un message informatif récent ne masque pas une demande non triée plus urgente | M/P | Fixture : P1 non trié puis remerciement dans la même conversation → la ligne reste P1 |
| MF-035 | Visibilité indépendante du fournisseur IA | M/P | Message synchronisé visible avant toute analyse ; résultat IA manquant détecté par réconciliation ; message bloqué par sécurité visible en revue, sans réacheminement vers un autre fournisseur |

## 9. Contrat Gmail et coexistence des interfaces

### 9.1 Limites d'accès (C)

**Révisé 0.2.0 :** V1 = `gmail.readonly` uniquement (scope sélectionné dans le projet `mailflow-expertise-shoul`, audience Internal ; client OAuth non créé). Les écritures de libellés sont reportées en V1.1, après la porte B et une approbation distincte (ADR-007). Le texte ci-dessous reste la conception cible de cette étape ultérieure.

D'abord `gmail.readonly`, après autorisation administrative ; aucune écriture pendant la phase shadow. Le passage à un scope permettant la modification de libellés (`gmail.modify`, à confirmer avec la configuration OAuth) nécessite une approbation distincte. Ce scope est plus large que la politique produit : l'application doit bloquer toute mutation hors allowlist. Pas de scope d'envoi dédié, pas d'endpoint d'envoi, de brouillon, d'archivage, de suppression ou de modification de lecture. Les e-mails restent à leur emplacement d'origine : conserver INBOX pour ceux qui y sont, ne pas déplacer les autres dans INBOX. Les actions manuelles ordinaires faites directement dans Gmail restent libres et ne sont pas annulées par MailFlow.

### 9.2 Libellés candidats (P)

```text
MailFlow/Priorite/P1-Urgent
MailFlow/Priorite/P2-Important
MailFlow/Priorite/P3-Normal
MailFlow/Priorite/P4-Information
MailFlow/Categorie/Missions
MailFlow/Categorie/Devis-et-accords
MailFlow/Categorie/Factures
MailFlow/Categorie/Rapports
MailFlow/Categorie/Relances
MailFlow/Categorie/Reclamations
MailFlow/Categorie/Documents
MailFlow/A-Verifier
MailFlow/Statut/A-traiter
MailFlow/Statut/En-attente
MailFlow/Statut/Traite
```

Les autres familles peuvent obtenir des libellés après validation. Le mapping final catégories → libellés et les noms restent à approuver ; `priority_rules.json` et `taxonomy.json` définissent la base existante. Libellés de statut proposés conditionnels à l'approbation de MF-015. Les sous-catégories internes ne deviennent pas toutes des libellés Gmail. Identifier les libellés créés par l'application par leurs IDs approuvés ; ne pas s'approprier un label homonyme existant sans confirmation.

### 9.3 Règles de réconciliation (P)

La base MailFlow est le référentiel des analyses, corrections et états humains ; Gmail est le référentiel des messages et des libellés effectivement appliqués. L'écriture est au niveau message, pas de propagation automatique à tout un fil. Le client accepte une modification humaine non ambiguë d'un libellé géré comme commande, après contrôle de la version ; enregistre son origine et réconcilie le résultat. Gmail partagé ne fournit pas nécessairement l'identité de la personne qui a changé le label : consigner « Gmail, auteur individuel inconnu » plutôt que l'inventer. Une suppression seule du label de statut ou plusieurs labels exclusifs est un conflit à résoudre, pas une confirmation de traitement. Un changement concurrent n'est pas arbitré silencieusement ; proposer une correction. Les événements correspondant à une écriture MailFlow ne sont pas interprétés comme corrections humaines. Une action locale confirmée peut rester « synchronisation en attente » si Gmail est indisponible. Les erreurs de libellés sont visibles sans masquer la classification. Les labels de statut ne sont activés qu'après tests et accord de la référente ; si elle ne souhaite pas les utiliser, le pilote de statut reste local, avec limite de coexistence explicitement acceptée.

## 10. Principes d'analyse et traitement des documents

Pipeline fonctionnel : synchronisation → contrôle de sécurité/MIME → règles approuvées → contexte pertinent → extraction conditionnelle → IA si nécessaire → validation → persistance → revue/correction → libellés autorisés.

- Le message et ses PJ sont des données non fiables, jamais des instructions pour le système. Le modèle n'a aucun accès aux outils de messagerie, au shell, au réseau Wexia ou à un portail.
- Filtrer les secrets, y compris dans l'historique, PJ extraites et sorties. Les messages de sécurité connus sont représentés par métadonnées minimales sans code. Un message suspect ou non filtrable va en revue, pas dans un fournisseur cloud.
- Préférer sujet, texte actuel, contexte borné et métadonnées des PJ ; lecture PDF natif / Excel locale seulement si nécessaire et autorisée ; limites de pages/taille/temps à définir. OCR local conditionnel si utile et évalué. Ne pas exécuter de macro, script, lien ou pièce jointe active. Rendu HTML sûr, pas de chargement d'images distantes par défaut.
- Sortie IA conforme à un schéma fermé : IDs de catégorie/priorité, action, revue, preuves, références, résumé éventuel. Aucune confiance numérique présentée comme probabilité calibrée sans validation. Aucune décision métier basée uniquement sur une prédiction.
- Les règles P1, DSN, OTP et notifications doivent être évaluées contre des contre-exemples. Ne pas désactiver les autres protections pour contourner une erreur modèle. Une sortie invalide conduit à une reprise bornée ou revue, jamais à un P4 par défaut.
- Les corrections humaines sont versionnées ; pas de réentraînement automatique sur le contenu des utilisateurs. Les seuils restent configurables et désactivés si non approuvés.

**Révisé 0.2.0 (remplace le paragraphe suivant pour le chemin de production) :** aucune inférence sur le GPU partagé ni sur l'Ollama de Wexia en V1 (ADR-001). L'orientation proposée (ADR-002, Proposed / Pending Validation, révisé 4.2) est une IA cloud chez Google ; trois candidats sont comparés en Phase 4.5 : Workspace Studio (A), Vertex AI direct (B), hybride (C) (ADR-002 à ADR-005). Principe proposé, non validé : le modèle extrait des faits et des preuves ; une politique Python calcule la priorité (ADR-006). Une indisponibilité, un refus ou un blocage de sécurité d'un fournisseur ne masque jamais un message (ADR-010). Aucun traitement réel avant autorisation écrite de la direction (Q-32). Le paragraphe suivant (v0.1.0) est conservé pour l'historique.

Le choix Ollama/Gemini/hybride reste ouvert. Le serveur possède des modèles locaux, mais Wexia utilise des services IA/YOLO. Aucun test GPU sans accord du responsable ; exécuter un modèle à la fois, limites et arrêt convenus, aucune modification globale Ollama sans autorisation. Cloud désactivé par défaut, même en cas de panne locale ; aucun transfert automatique avant approbation du fournisseur, des données et de la facturation. Le fournisseur Mock sert aux tests de développement.

## 11. Exigences non fonctionnelles

| ID | Exigence proposée | Cible / preuve attendue |
|---|---|---|
| NF-01 | Confidentialité | Autorisation données réelles, minimisation, contrôle d'accès, transport HTTPS en production, secrets chiffrés et exclus de Git/logs ; tests d'accès négatif |
| NF-02 | Intégrité Gmail | Zéro écriture non autorisée, zéro perte de libellé non géré, zéro suppression/envoi/archivage par MailFlow ; journal de mutations et tests d'idempotence |
| NF-03 | Sécurité modèle | Zéro OTP/token dans payloads et logs de tests ; test injection par corps, HTML, PJ, citations ; aucune capacité d'exécution modèle |
| NF-04 | Latence | Proposition : ≥95% des entrants analysables en moins de 2 min de réception à résultat visible lors de fonctionnement nominal, mesurer P50/P95 et inclure délais sync ; exceptions OCR, pannes, import historique mesurées séparément ; seuil final à valider (audit antérieur proposait <60 s) |
| NF-05 | Interface | Proposition : liste filtrée et fiche depuis cache/base en moins de 2 s au P95 sur poste et LAN habituels avec volume de pilote ; afficher chargement si réseau lent |
| NF-06 | Reprise | Rejouer les événements sans duplication ; jobs durables ; curseur avancé seulement après persistance durable ; reprise après redémarrage ; pas de perte silencieuse |
| NF-07 | Isolation | Compose propre, réseau/DB/volumes/comptes propres, limites CPU/RAM/I/O à définir, pas de changement Wexia ; arrêt du pilote si impact détecté |
| NF-08 | Sauvegarde | Backups chiffrés et restauration testée, copie hors machine ; RPO/RTO et durée de rétention à approuver avant production |
| NF-09 | Observabilité | Dernier sync réussi, backlog, erreurs par type, latence, écritures, usage IA ; pas de corps ou secret en logs ; alerte interne de panne |
| NF-10 | Accessibilité | Interface française, navigation clavier, labels textuels en plus de la couleur, zoom courant ; test sur poste réel |
| NF-11 | Maintenabilité | Configuration et référentiel versionnés, tests automatiques, migrations DB, procédure de déploiement et rollback ; pas de dépendance à une version Wexia |

Les chiffres ci-dessus sont des cibles proposées, non mesurées. Le serveur a été observé avec 32 CPU logiques, 62 GiB utilisables, RTX 4060 Ti 16 Go, Docker et Ollama. Les instantanés du soir ne garantissent pas la capacité en pointe. La conception technique établira les limites et les mesures de protection ; aucun nettoyage Docker, changement de port existant ou arrêt de service tiers n'est autorisé par ce PRD.

## 12. Données et confidentialité

| Donnée | Politique proposée |
|---|---|
| IDs Gmail, dates, expéditeur, catégorie, priorité, états | Stocker le minimum nécessaire au fonctionnement et à l'audit |
| Corps de message et contexte | Cache local borné si approuvé ; sinon chargement ciblé ; durée et index à définir ; rendu sûr |
| PJ | Métadonnées, extraction temporaire locale sur demande du classifieur ; pas de dépôt documentaire permanent |
| Références sinistre, plaques, noms | Recherche locale et accès habilité ; anonymisation/pseudonymisation avant traitement externe selon règles approuvées |
| OTP, tokens, identifiants d'accès | Ne pas indexer ni transmettre à l'IA ; OAuth protégé ; accès technique strictement limité |
| Jeu de test et sources | Fixtures fictives en développement ; véritables données autorisées restent dans l'environnement contrôlé, hors Git |
| Corrections et audit | Historique limité aux besoins de traçabilité ; rétention approuvée, accès restreint |

Le propriétaire/administrateur doit approuver les traitements, durées de conservation, suppression locale après expiration ou révocation, sauvegardes, sous-traitance éventuelle et obligations applicables (notamment loi marocaine 09-08/CNDP à vérifier avec interlocuteur compétent). Ce PRD ne constitue ni avis juridique ni certification de conformité. Les données sources de recherche ne doivent pas être versées dans un assistant cloud ou un dépôt de code sans autorisation spécifique. Aucun stockage de données réelles sur le PC personnel par défaut.

## 13. Mesure de la valeur et validation métier

### 13.1 Mesures avant/après

Proposition : relever sur deux semaines ouvrées le temps de tri (échantillon chronométré), temps de recherche d'un message connu, retards/urgences manqués confirmés par la référente, volume de messages à revoir et irritants. Comparer sur des périodes de volume et mélange de catégories comparables. MailFlow ne mesure pas la productivité individuelle ni les dossiers réellement clôturés. Le nombre de messages marqués Traité n'est pas une preuve de mission terminée. Fixer les objectifs de réduction avec la direction après la baseline ; aucune économie chiffrée annoncée sans mesure.

### 13.2 Critères du classifieur (P)

| Indicateur | Proposition d'acceptation |
|---|---|
| Rappel des P1 | ≥98% sur un jeu humain indépendant ; publier numérateur/dénominateur et intervalle d'incertitude ; assez de P1 pour rendre le test informatif |
| Macro-F1 multicatégorie | ≥85% ; rapport par classe, classes rares et support ; publier précision/rappel, pas seulement accuracy globale |
| Priorité | Matrice de confusion P1–P4, faux négatifs P1 étudiés individuellement |
| OTP/DSN connus | Couverture de 100% sur les fixtures validées ; ne pas généraliser aux cas futurs inconnus |
| Sorties invalides / hallucinations | Toute sortie invalide rejetée ou revue ; mesurer taux de JSON valides et erreurs de références |
| Charge de revue | Proportion de messages à vérifier, temps de correction et faux positifs P1 ; seuils à convenir avec la référente |
| Sécurité / mutation | Zéro mutation hors politique et zéro exposition de secrets dans les tests ; incident critique bloque la mise en service |

**Révisé 0.2.0 — portes en deux temps (P, D40) :** un rappel P1 ≥ 98 % exige ~149 positifs indépendants tous corrects (borne inférieure unilatérale 95 % = 0,05^(1/n)) ; 300–500 labels n'en fournissent pas assez. Proposition : **porte A (lecture seule en production)** — ≥ 60 P1 positifs, borne inférieure ≥ 90 %, précision P1 ≥ 70 %, action ≥ 90 %, macro-F1 sur ~8 groupes ≥ 0,80, À vérifier ≤ 15 % ; **porte B (écritures de libellés)** — ≥ 150 P1 positifs, borne ≥ 95 %, précision ≥ 85 %, action ≥ 93 %, macro-F1 ≥ 0,85, À vérifier ≤ 10 %, taux d'instabilité ≤ 5 %. Valeurs reprises de REV-A, à valider avec la direction. Le tableau ci-dessus reste l'aspiration. Plan : [BENCHMARK_PLAN_PHASE_4_5.md](BENCHMARK_PLAN_PHASE_4_5.md).

Les 50 simulations et 33 cas annexes du référentiel sont des ressources de développement non indépendantes, potentiellement redondantes. Ne pas les présenter comme 83 e-mails distincts annotés par un humain. Atelier initial : ~30 exemples (missions, devis, factures, rappels, urgence, DSN, notifications, ambiguïtés). Ensuite, proposer 300–500 messages distincts annotés par la référente, avec cas critiques suffisamment représentés et arbitrage métier en cas de désaccord. Séparer par fil les ensembles d'ajustement et test final ; ne pas entraîner sur les réponses du test. Comparer local et cloud sur même corpus autorisé, même définition de succès, même politique de contexte ; mesurer temps, VRAM, impact Wexia et coûts observés. L'absence de preuve suffisante sur cas critiques retarde l'activation des écritures même si le score global est bon.

## 14. Plan de livraison et portes de décision

| Étape | Livrables | Condition de passage |
|---|---|---|
| 0. Cadrage | Ce PRD, mise à jour décisions, KB existante | Revue demandeur et propriétaire ; statut de traitement et périmètre approuvés |
| 1. Design & prototype | Architecture, modèle de données, API, UI fictive, adaptateurs Mock, tests contrat | Flux utilisateur compréhensible ; exigences traçables ; aucun accès réel nécessaire |
| 2. Autorisations | OAuth, politique données, sécurité et infrastructure | Accord direction/IT avant tout accès réel ; GPU et cloud chacun soumis à autorisation distincte |
| 3. Expérimentation | Jeu d'exemples validés, test des règles, benchmark IA | Qualité acceptable, modèle sélectionné et limites documentées ; aucun impact Wexia non accepté |
| 4. Pilote shadow | Gmail lecture seule, analyses et UI, statuts locaux seulement si approuvés | Proposition 5–10 jours ouvrés ; données à jour, corrections et résultats validés ; aucune mutation Gmail |
| 5. Pilote libellés | Activation progressive du namespace, échantillon borné, contrôle des conflits | Approbation écriture explicite ; tests sécurité, replay, rollback, récupération, formation |
| 6. Production | Exploitation, support, suivi, sauvegarde/restore | Acceptation signée, responsabilité support, coûts et objectifs convenus |

**Révisé 0.2.0 :** le découpage détaillé Phase 4.0 → 6.0 est dans [ROADMAP.md](ROADMAP.md). Le pilote shadow est en lecture seule et sert aussi de campagne d'étiquetage (sous-ensemble étiqueté à l'aveugle). Durée proposée : au moins 15 jours ouvrés (divergence des sources, voir DECISION_LOG).

Pas de calendrier contractuel fixé. Les trois semaines évoquées dans S-OWNER sont une recommandation de son IA, pas une estimation validée de MailFlow. Développement sur le PC personnel avec données fictives ; déploiement contrôlé via Tailscale/SSH, pas d'agent de code autonome autorisé à modifier le serveur de production.

Rollback : désactiver d'abord les écritures et le worker MailFlow ; préserver DB et audit ; restaurer version MailFlow si nécessaire. Si suppression de libellés MailFlow demandée, inventaire exact des IDs/applications, accord explicite, intervention bornée et testée ; ne pas modifier les autres labels ou messages. Gmail et Wexia restent utilisables indépendamment.

## 15. Validation ciblée — référente, direction, IT

| Qui | Questions / décisions attendues | Gate / références KB |
|---|---|---|
| Référente messagerie | Montrer le tri habituel, tester À traiter/En attente/Traité, expliquer ce qui constitue la prise en charge d'un e-mail | Pilote ; Q-14, MF-015 |
| Référente + direction | Valider catégories visibles, urgences réelles, échéances, relances, vocabulaire FFT/EAD/SAVA, missions/PEC | Pilote ; Q-01 à Q-06 |
| Référente | Cas réels de PJ, BR avec document, notifications actionnables, DSN, recherche plaque/référence ; confirmer ergonomie | Pilote ; Q-05, Q-12, Q-21, Q-25 |
| Référente + développeur | Annoter jeu indépendant, arbitrer les désaccords et valider charge de revue | Pilote ; Q-11, Q-20, Q-22 |
| Direction | Confirmer périmètre V1 et exclusion des workflows financiers, devis approuvés, réponses et Wexia ; valider accès occasionnel et synthèse | Cadrage ; Q-15, Q-19 |
| Direction + IT | Autoriser données, OAuth, rétention, règles de sauvegarde, accès, cloud éventuel, choix du fournisseur | Données réelles ; Q-08 à Q-10, Q-15 |
| IT | GPU partagé, ressources de pointe, stockage, isolation, HTTPS, Tailscale, restauration | Test GPU/déploiement ; Q-16 à Q-18, Q-23 |
| Direction + référente + IT | Périmètre historique et règles de libellés, boîtes secondaires hors V1, volume exact, activation écriture | Pilote ; Q-07, Q-13, Q-21, Q-24 |
| Direction + développeur | Conditions commerciales, propriété du code, facturation IA, maintenance et acceptation | Production ; Q-19 |

**Atelier court proposé (30–45 min) :** 5 min observation du flux ; 10 min validation urgences et catégories sur exemples ; 10 min test du marquage d'état et de la navigation ; 10 min pièces jointes, recherche et cas atypiques ; 5 min décisions et retours. La collecte de 300–500 annotations est une activité distincte, non supposée réalisable dans cet atelier.

## 16. Amendement au référentiel existant / journal de décisions

Le PRD complète le KB `1.0.0-draft.1` sans modifier les dix JSON ni les sources d'audit. Le tableau suivant prévaut pour le cadrage produit après validation ; les choix P restent des propositions. Les identifiants D01–D19 du KB sont conservés.

| ID | Statut | Amendement / justification |
|---|---|---|
| PRD-D01 | C | Remplace l'hypothèse D01 « 2–5 employés » : une référente principale, 1–2 intervenants rares, une boîte partagée. |
| PRD-D02 | C | Complète D02 : Wexia gère déjà tout le workflow mission ; aucune duplication ni intégration V1. |
| PRD-D03 | C | Objectif prioritaire : éviter de manquer les messages importants et organiser le travail ; le tri est le cœur du produit. |
| PRD-D04 | P | Étend D02/D07/D10/D17 avec traitement manuel d'e-mail, non assimilé à une mission, réversible et audité ; approbation explicite requise. |
| PRD-D05 | P | Proposer attentes avec revue facultative, vues distinctes, historique non évalué ; aucun statut inféré de lecture ou impression. |
| PRD-D06 | P | Coexistence Gmail/MailFlow avec réconciliation des labels gérés ; conflit visible, aucune autre mutation ; statut labels à valider. |
| PRD-D07 | P | Simplifier les droits en opérateur habilité et administrateur, direction lecture seule optionnelle ; pas de tâches distribuées. |
| PRD-D08 | P | Conserver KB 19 catégories et P1–P4 ; aucun changement silencieux d'ID ni activation automatique de règles. |
| PRD-D09 | O | Volume annoncé 50–200/jour, Workspace rapporté par S-OWNER : vérification administrative/API nécessaire. |
| PRD-D10 | O | Choix IA et GPU, rétention, OAuth, validation humaine, critères d'acceptation, coût et support non résolus. |
| PRD-D11 | C/P | Suggestions IA du propriétaire (Drive, Sheets, montants, création mission, approbation/réponse) conservées comme pistes non approuvées ; exclusions V1 actuelles maintenues. |

Après approbation, mettre à jour `BUSINESS_CONTEXT.md`, `DECISION_LOG.md`, `open_questions.json` (Q-14/Q-15/Q-21/Q-24), la politique de libellés et, si nécessaire, les schémas du référentiel dans une nouvelle version. Ne pas réécrire les originaux Gemini ni transformer une proposition en règle validée.

**Amendements 0.2.0 (30/11/2026)** — le registre complet (D20–D43) est dans DECISION_LOG.md :

| ID | Statut | Amendement / justification |
|---|---|---|
| PRD-D12 | C | Vues Devis, Arrêts de valeur, Accords irrévocables avec compteurs (S-INT) |
| PRD-D13 | P | Rattachement aux IDs existants, aucun nouvel ID (Q-27) |
| PRD-D14 | C/P | Devis toujours prioritaire (C) → plancher candidat P2, P1 sur signaux réels (P, Q-26) |
| PRD-D15 | C (résumé e-mail) ; faisabilité à évaluer (résumé documentaire) ; P (format, analyse progressive) | Résumé e-mail : exigence rapportée ; résumé documentaire : capacité demandée sous réserve de faisabilité ; analyse documentaire progressive : politique proposée (révisé 4.2.1) |
| PRD-D16 | C/P | Détection des relances (C) ; règles de regroupement (P, Q-28) |
| PRD-D17 | C | Aucune attribution de travail dans MailFlow ; confirme PRD-D07 |
| PRD-D18 | P | Gmail lecture seule en V1 ; MF-018/MF-019 reportés (ADR-007) |
| PRD-D19 | P | Pas de GPU partagé (ADR-001, Accepted) ; orientation cloud-primaire Google proposée, non décidée (ADR-002, révisé 4.2) ; fournisseur à départager |
| PRD-D20 | P | Portes A/B à la place de la porte unique §13.2 |
| PRD-D21 | P | Liste centrée conversation, classification au niveau message ; aperçu texte brut |

## 17. Acceptation du document

| Validation | Nom / date / décision |
|---|---|
| Demandeur / développeur — périmètre et exigences | À renseigner |
| Référente messagerie — workflow et expérience | À renseigner |
| Direction — périmètre, accès et exploitation | À renseigner |
| IT — sécurité, infrastructure, GPU et déploiement | À renseigner |

**Décision actuelle :** poursuivre l'architecture et les maquettes sur données fictives. Les autorisations de traitement, d'écriture Gmail et de déploiement ne sont pas accordées par ce document.

## 18. Questions ouvertes et bloquants (0.2.0)

Liste complète et responsables : `knowledge-base/open_questions.json` (Q-01 à Q-45).

| Bloquant pour | Questions |
|---|---|
| Toute donnée réelle | Autorisation écrite du traitement IA des e-mails et documents réels (Q-32) ; client OAuth et refresh token (Q-35) ; revue indépendante des correctifs de sécurité Phase 3.1 (Q-43) ; rétention des données (Q-09) ; utilisateurs autorisés (Q-42) |
| Choix d'architecture IA | Quotas Studio (Q-36) ; identifiant de message Studio (Q-37) ; webhook sécurisé (Q-38) ; écran pré-inférence avec Studio (Q-39) ; PJ dans Studio (Q-41) ; facturation et plafond Cloud (Q-33) |
| Pilote | Planchers et seuils P1/P2 (Q-26) ; rattachement des vues (Q-27) ; regroupement des relances (Q-28) ; résumés (Q-29) ; vocabulaire (Q-31) ; jeu validé par la référente (Q-11) ; volume réel (Q-07) |
| Exploitation | Paiement Workspace (Q-34) ; paramètre webhook restauré (Q-40) ; exécutions Studio limitées aux tests (Q-44) ; revue du serveur partagé (Q-45) ; Wexia vs Workday (Q-30) |

L'analyse juridique CNDP reste différée à la demande du client ; la confidentialité et la sécurité techniques restent obligatoires.
