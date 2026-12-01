# 02 — Règles métier candidates, cas limites et pièces jointes

> Paquet MailFlow Studio 0.1.0-draft.1 · référentiel 1.1.3-draft.1 · fichier généré par `tools/build_studio_package.py`, ne pas modifier à la main. Sources : `knowledge-base/classification_rules.json` (2f95f1595669); `knowledge-base/edge_cases.json` (ba6763a929e7); `knowledge-base/attachment_types.json` (dc56c60ee2a3). Statut : propositions en attente de validation humaine, non activées en production.

Ces règles sont des **indications** pour reconnaître les messages, pas des ordres à exécuter. Aucune n'est validée ; aucune ne fixe une priorité. Les domaines d'expéditeurs et références privées sont exclus du paquet.

## Règles

### `RULE_001` — Détection des escalades hiérarchiques et réclamations institutionnelles.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_RECLAMATION_ESCALADE` · drapeaux candidats : `ESCALADE_DIRECTION`
- Conditions de reconnaissance :
  - Réclamation ou escalade explicite dans la nouvelle demande, avec contexte; titre ou domaine seul insuffisant.
- Expressions caractéristiques :
  - directeur sinistres
  - explications concernant le retard
  - suite à la réclamation formulée par l'assuré
  - faire part de notre mécontentement
  - attirer votre attention sur le retard important
  - la cliente ne cesse de nous harceler
  - n'acceptant pas votre proposition
- Exceptions :
  - —
- Vérification humaine :
  - Proposer signalement de direction si escalade explicite; ne pas notifier automatiquement par email.

### `RULE_002` — Détection des incidents techniques de messagerie (bounces SMTP) et erreurs de compagnie destinataire.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_INCIDENT_MESSAGERIE`
- Conditions de reconnaissance :
  - Séparer notification DSN structurée et plainte humaine de mauvais destinataire; corrélation au message d’origine par identifiants et destinataire.
- Expressions caractéristiques :
  - Adresse introuvable
  - Message bloqué
  - Boîte de réception du destinataire pleine
  - The recipient's inbox is out of storage space
  - 550 5.4.1
  - 550 5.1.1
  - 552 5.2.2
  - Sinistre n'appartient pas à notre assurance
- Exceptions :
  - Si un seul alias secondaire a rebondi, évaluer criticité par destinataire; ne pas présumer réception des autres.
- Vérification humaine :
  - Revue humaine obligatoire si le message rejeté était un accord sur devis, un avis de clôture ou une quittance HIFAD envoyé à un destinataire unique.
  - Alerte IT/Direction obligatoire si l'adresse en échec 552 (boîte pleine) appartient au cabinet.

### `RULE_003` — Détection des anomalies de publication portail ([PORTAIL_B], [PORTAIL_A], GED) et blocages de désignation.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_RAPPORT_PUBLICATION`
- Conditions de reconnaissance :
  - Présence dans le nouveau corps d'un nom de portail/document ('rapport', 'avis de dommage', '[PORTAIL_B]', '[PORTAIL_A]') combinée à une négation de publication ou visibilité.
- Expressions caractéristiques :
  - Le rapport n'a pas encore été publié
  - n'apparaît toujours pas sur l'application [PORTAIL_A]
  - rapport d'expertise n'ayant pas encore été publié sur le système
  - l'avis de dommage n'a toujours pas été publié
  - bloque la désignation du 2eme expert
- Exceptions :
  - —
- Vérification humaine :
  - Vérification manuelle obligatoire sur le portail cible ([PORTAIL_B]/[PORTAIL_A]) dès qu'un partenaire contredit un 'Le nécessaire est fait' précédent.

### `RULE_004` — Détection des oublis dans un rapport, rectifications financières et changements de garantie.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_RECTIFICATION_GARANTIE`
- Conditions de reconnaissance :
  - Mention dans le nouveau corps d'une omission, d'un devis additif non couvert par le rapport publié, ou d'un changement explicite de garantie.
- Expressions caractéristiques :
  - vous avez oublié d'ajouter
  - couvre uniquement le premier devis
  - annuler le règlement
  - rectifier le rapport
  - valider l'additif de votre rapport
  - dans le cadre de la garantie DOMMAGE COLLISION et non en RC
  - traité dans le cadre de la garantie DTA
- Exceptions :
  - Demande de rectification de facture émise par le cabinet lui-même (message sortant, hors file entrante).
- Vérification humaine :
  - Validation expert obligatoire avant émission d'un rapport additif ou bascule de garantie (RC vers DC/DTA), notamment si une capture d'écran justificative est jointe.

### `RULE_005` — Détection des reportings consolidés compagnies/courtiers avec tableau Excel et/ou échéance stricte.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_REPORTING_PILOTAGE`
- Conditions de reconnaissance :
  - Pièce jointe au format .xlsx ou .xls ET (expéditeur siège compagnie/courtier OU termes de suivi de portefeuille/stock/performance).
- Expressions caractéristiques :
  - au plus tard
  - état d'avancement de chaque dossier
  - dossiers en instance de traitement
  - stock en cours
  - remplir le fichier ci-joint
  - suivi de la performance
  - cellule anti-fraude
- Exceptions :
  - Comptabilité, virement, honoraires ou balance : CAT_COMPTA_HONORAIRES si intention comptable; co-attribution possible.
  - Excel de calcul VV unitaire : CAT_REFORME_ECONOMIQUE et/ou CAT_CONTRADICTOIRE_ARBITRAGE selon contexte; pas de reporting portefeuille par extension seule.
- Vérification humaine :
  - Vérification humaine requise pour confirmer la date butoir extraite et répartir le tableau multi-dossiers entre gestionnaires.

### `RULE_006` — Détection des flux comptables, règlements prestataires et notes d'honoraires.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_COMPTA_HONORAIRES`
- Conditions de reconnaissance :
  - Expéditeur gestion prestataires ou éditeur logiciel, OU présence de vocabulaire de règlement/honoraires/comptabilité dans objet, corps ou nom de fichier Excel.
- Expressions caractéristiques :
  - règlements de mois
  - détail de virement
  - notes d'honoraires
  - motifs de rejet des notes
  - relevé d'activité [PORTAIL_A]
  - Balance Générale
- Exceptions :
  - —
- Vérification humaine :
  - Si objet vide et corps 'Envoyé de mon iPhone' avec un .xlsx comptable, vérifier l'expéditeur avant classement définitif.

### `RULE_007` — Détection des prises en charge (PEC) assistance avec extraction PDF obligatoire pour contrôle de zone.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_MISSION_EXPERTISE`
- Conditions de reconnaissance :
  - PEC explicitement mentionnée; vérifier la demande actuelle et la localisation si autorisé. Ne pas accepter/refuser automatiquement.
- Expressions caractéristiques :
  - ci-joint la prise en charge
  - prise en charge à valider
  - Prise en charge de Expertise véhicule
- Exceptions :
  - Une réponse ultérieure dans le même fil portant sur un devis ou un accord forfaitaire ne doit plus être classée comme nouvelle PEC.
- Vérification humaine :
  - Si le lieu est nécessaire à la qualification et absent du corps, proposer extraction PDF locale autorisée ou revue.

### `RULE_008` — Détection des devis de réparation (initiaux, additifs, modificatifs).

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_DEVIS`
- Conditions de reconnaissance :
  - Mention de 'devis' dans le nouveau corps OU dans l'objet d'un premier message (hors 'Re:'/'TR:' obsolète) OU dans le nom de la pièce jointe.
- Expressions caractéristiques :
  - ci-joint le devis de réparation
  - voici le devis
  - devis additif
  - devis modificatif
  - dev ADDITIF
  - activer votre accorde sur système
  - devis de réparations de
- Exceptions :
  - Ignorer le mot 'devis' dans l'objet d'une réponse ('Re:'/'Fwd:') si le nouveau corps transmet la facture finale ou demande les photos après réparation.
- Vérification humaine :
  - Si PJ générique ('CamScanner', 'IMG') sans mention 'devis' dans le nouveau corps, basculer vers Couche 3 (OCR) ou CAT_A_QUALIFIER.

### `RULE_009` — Détection des factures de réparation, pièces d'origine et fiches fin de travaux (FFT).

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_FACTURE`
- Conditions de reconnaissance :
  - Mention dans le nouveau corps ou nom de PJ d'une facture finale/réparation/rachat de vétusté/pièces d'origine ou FFT.
- Expressions caractéristiques :
  - ci-joint la facture
  - facture finale
  - facture de réparation
  - rachat de vétusté
  - facture d'achat des pièces d'origine
  - attente de la FFT
- Exceptions :
  - Ne pas classer ici 'facture d'achat du véhicule' (utilisée pour la valeur vénale -> CAT_DOCS_BASE).
  - Ne pas classer ici 'Facture [PORTAIL_A]' (fournisseur logiciel -> CAT_COMPTA_HONORAIRES).
- Vérification humaine :
  - Si l'objet est vide et la référence dossier absente du corps (ex. facture JPEG isolée), vérification humaine ou OCR nécessaire pour rattacher au dossier.

### `RULE_010` — Détection des quittances HIFAD, rapports Amane Auto Express, forfaits et lettres irrévocables.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : INT-20261130, J2
- Catégories proposées : `CAT_FORFAIT_QUITTANCE`
- Conditions de reconnaissance :
  - Mention dans le nouveau corps, l'objet ou le nom de fichier de HIFAD, A.A.EXPRESS, forfait signé, rapport d'évaluation signé ou lettre irrévocable.
- Expressions caractéristiques :
  - quittance Hifad signé
  - procédure HIFAD EXPRESS
  - offre forfaitaire
  - forfait signé
  - rapport d'évaluation signé
  - lettre irrévocable
  - garder l'épave
- Termes de la référente : accord irrévocable, lettre irrévocable
- Exceptions :
  - 48h rapportées mais non validées comme politique universelle.
- Vérification humaine :
  - Vérification visuelle humaine requise pour confirmer la présence effective de la signature/cachet/légalisation sur la pièce jointe (non vérifiable par texte seul).

### `RULE_011` — Détection des expertises contradictoires, collégiales et arbitrages.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_CONTRADICTOIRE_ARBITRAGE`
- Conditions de reconnaissance :
  - Désignation, cosignature, arbitrage ou expertise contradictoire explicite dans nouvelle demande; domaine confrère et valeur vénale seuls insuffisants.
- Expressions caractéristiques :
  - rapport préliminaire cosigné
  - rapport préliminaire arbitral
  - mode de calcul de la valeur vénale
  - désigner un deuxième expert
  - expert arbitre
  - délais précisés au niveau de la CID
- Exceptions :
  - délai 3 jours ouvrables non codé en SLA universel.
- Vérification humaine :
  - Validation systématique par l'expert titulaire pour tout arbitrage, désaccord de valeur vénale ou cosignature.

### `RULE_012` — Détection des transmissions de documents de base (constat, carte grise, PV, facture d'achat véhicule, photos).

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_DOCS_BASE`
- Conditions de reconnaissance :
  - Mention dans le nouveau corps ou le nom de PJ d'un document de base ('constat', 'carte grise', 'PV', 'procès verbal', 'documents de base', 'facture d'achat', 'photos').
- Expressions caractéristiques :
  - documents de base
  - constat amiable
  - procès verbale
  - carte grise
  - facture d'achat
  - photos demandées
  - déclaration sur l'honneur
- Exceptions :
  - Distinguer 'facture d'achat des pièces d'origine' (CAT_FACTURE) de 'facture d'achat' du véhicule (CAT_DOCS_BASE).
  - Un message indiquant 'nous n'avons pas encore reçu le procès-verbal' sans PJ pertinente relève plutôt de CAT_RELANCE_SUIVI (statut attente externe).
- Vérification humaine :
  - Si réponse réduite à 'BR' avec 4 photos WhatsApp génériques en réponse à une demande de carte grise, vérification humaine ou OCR requise pour confirmer le contenu exact.

### `RULE_013` — Détection des relances simples, relances multiples et demandes d'annulation de mission.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : INT-20261130, J2
- Catégories proposées : `CAT_RELANCE_SUIVI`
- Conditions de reconnaissance :
  - Relance explicite portant sur la même demande; distinguer messages de nouvelles pièces, réponses substantielles et demandes différentes.
- Expressions caractéristiques :
  - RAPPEL
  - RAPPELLE
  - AIMABLE RAPPEL
  - RAPPEL URGENT
  - Une réponse svp
  - merci d'annuler cette mission
  - désistement du client
  - état d'avancement
- Exceptions :
  - Seuil de promotion non validé; aucune escalade automatique sur simple nombre de messages.
- Vérification humaine :
  - Une absence de réponse visible dans Gmail ne prouve pas un retard réel ; le gestionnaire doit vérifier le statut sur le portail assureur ([PORTAIL_B]/[PORTAIL_A]) avant de répondre.

### `RULE_014` — Routage de sécurité vers la file de qualification humaine pour les messages orphelins ou opaques.

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : J2
- Catégories proposées : `CAT_A_QUALIFIER`
- Conditions de reconnaissance :
  - Objet vide ET corps vide ou limité à une signature mobile ('Envoyé de mon iPhone') avec PJ image/PDF générique.
  - OU nouveau corps limité à une formule de politesse ('BONJOUR', 'BONNE RECEPTION', 'BR') ET nom de PJ générique ('CamScanner', 'IMG', 'WhatsApp', 'PDF_0001', 'image.png') ET couche texte PDF vide ou absente.
- Expressions caractéristiques :
  - Envoyé de mon iPhone
  - BONJOUR
  - BONNE RECEPTION
  - BR
- Exceptions :
  - Si le fil parent contient une demande explicite récente du cabinet (ex. demande de carte grise ou de facture pièces) et que le partenaire répond 'BR' avec PJ, proposer la catégorie probable avec un drapeau de confiance faible plutôt qu'une incertitude totale.
- Vérification humaine :
  - Revue si insuffisance de preuve après les étapes de traitement autorisées; OCR ne valide pas à lui seul la nature de la demande.

### `DET_OTP` — Détection et exclusion OTP

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : DETERMINISTIC_CANDIDATE · motif : CANDIDATE_UNTESTED · état : candidate · sources : A1, A2, A3
- Catégories proposées : `CAT_AUTO_SYSTEME`
- Conditions de reconnaissance :
  - Expéditeur exact [ADRESSE] + modèle de vérification authentifié
  - Autres signaux de secret : bloquer envoi externe même si catégorie inconnue
- Exceptions :
  - Ne jamais inclure le code dans contexte, logs ou dataset; autres avis du même expéditeur à analyser.

### `DET_DSN` — Notification de livraison structurée

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : DETERMINISTIC_CANDIDATE · motif : CANDIDATE_UNTESTED · état : candidate · sources : A1, A2, A3
- Catégories proposées : `CAT_INCIDENT_MESSAGERIE` · drapeaux candidats : `DELIVERY_INCIDENT`
- Conditions de reconnaissance :
  - MIME multipart/report ou message/delivery-status + champs Action/Status/Final-Recipient; corroborer en-têtes système et contexte
  - Échec permanent distinct du délai temporaire
- Exceptions :
  - ne pas présumer livraison des autres destinataires.

### `DET_OMEGA_INFO` — Accord publié informatif

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : DETERMINISTIC_CANDIDATE · motif : CANDIDATE_UNTESTED · état : candidate · sources : A1, A2, A3
- Catégories proposées : `CAT_AUTO_SYSTEME`, `CAT_INFO_SUIVI`
- Conditions de reconnaissance :
  - Expéditeur [ADRESSE] corroboré + modèle précis Accord publié + absence de demande actuelle
- Exceptions :
  - Mission prise de photos, nouveau devis, demande deuxième accord ou notification non connue : analyser contexte.

### `DET_REPLY_DSN` — Réponse sortante au système de rebond

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : DETERMINISTIC_CANDIDATE · motif : CANDIDATE_UNTESTED · état : candidate · sources : A1, A2, A3
- Catégories proposées : `CAT_INCIDENT_MESSAGERIE` · drapeaux candidats : `DELIVERY_INCIDENT`
- Conditions de reconnaissance :
  - Direction SENT et destinataire système de rebond confirmé
- Exceptions :
  - Ne pas renvoyer ni modifier le destinataire.

### `HEUR_JUDICIAL` — Demande judiciaire active

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : A1, A2, A3
- Catégories proposées : `CAT_JUDICIAIRE`
- Conditions de reconnaissance :
  - Nouvelle demande judiciaire ou réquisition, contexte nécessaire
- Exceptions :
  - Pas de promotion par seule mention historique.

### `HEUR_REFORME` — Réforme et épave

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : A1, A2, A3, INT-20261130
- Catégories proposées : `CAT_REFORME_ECONOMIQUE`
- Conditions de reconnaissance :
  - Valeur vénale, arrêt de valeurs ou épave dans demande actuelle
- Termes de la référente : arrêt de valeur, arrêt des valeurs
- Exceptions :
  - Ne pas confondre valeur vénale contradictoire ou simple chiffrage; multi-catégorie possible.

### `HEUR_PORTAL_AUTO` — Notifications non encore calibrées

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : AI_ASSISTED_HEURISTIC · motif : CANDIDATE_UNTESTED · état : candidate · sources : A1, A2, A3
- Catégories proposées : `CAT_AUTO_SYSTEME`
- Conditions de reconnaissance :
  - [PORTAIL_B], [ASSISTEUR_A], [APPLICATION_PHOTO_A], OOO : collecter modèles et en-têtes réels
- Exceptions :
  - —

### `HEUR_REMINDER_GROUPING` — Candidat désactivé : identification des relances répétées d'une même demande métier en cours (dont rafales de quelques minutes).

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · méthode : DETERMINISTIC_CANDIDATE · motif : CANDIDATE_UNTESTED · état : **désactivée** — ne jamais regrouper ni fusionner des messages · sources : A2, INT-20261130
- Catégories proposées : `CAT_RELANCE_SUIVI` · drapeaux candidats : `MULTI_RELANCE`
- Conditions de reconnaissance :
  - Marqueur de relance dans le texte actuel (RAPPEL, AIMABLE RAPPEL, 'une réponse svp', '2e/3e relance').
  - ET identité d'instance de demande établie et validée : même identifiant d'instance (numéro de devis, de facture ou de demande, ou référence explicite au message initial) dans le texte actuel des deux messages, égal après normalisation (voir priority_rules.policy.reminder_grouping.proposed_solution.request_instance_identity).
  - ET aucun indice de nouvelle version ou d'autre demande ('modifié', 'complémentaire', 'annule et remplace', montant ou numéro différent).
  - Le même fil Gmail, la même référence de dossier et le même type de demande sont des indices de recherche, jamais une preuve suffisante, seuls ou combinés.
- Exceptions :
  - Objet périmé ou réutilisé : ne pas l'utiliser comme preuve de même demande.
  - Demande différente dans le même fil (ex. devis puis facture, puis photos) : messages séparés.
  - Devis modifié, rectifié ou complémentaire sur le même dossier : nouvelle instance de demande, messages séparés (EDGE-41, EDGE-42).
  - Identifiant d'instance absent ou ambigu : messages séparés; indicateur 'relance possible' au plus (EDGE-43).
  - Plusieurs dossiers ou références ambiguës dans un message : messages séparés, revue si nécessaire.
  - Ne jamais regrouper sur la seule plaque d'immatriculation (EDGE-14).
  - Une relance apportant une nouvelle pièce reste aussi une transmission documentaire.
  - Une rafale de relances ne déclenche aucune priorité.

## Cas limites (comportement attendu proposé)

| Cas | Situation | Catégories | Comportement attendu | Statut |
|---|---|---|---|---|
| `EDGE-OPS-01` | Rapport incomplet après devis additif et relances | `CAT_RAPPORT_PUBLICATION`, `CAT_RECTIFICATION_GARANTIE`, `CAT_RELANCE_SUIVI` | Signaler demande de correction et relances, ne pas conclure état portail. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-02` | Escalade direction et envoi ensuite déclaré nul et non avenu | `CAT_RECLAMATION_ESCALADE` | distinguer correction récente de message historique. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-03` | Réclamation client et contestation technique | `CAT_RECLAMATION_ESCALADE` | Classer réclamation, ne pas décider réparation/remplacement. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-04` | Accord déjà envoyé malgré plainte de retard | `CAT_RECLAMATION_ESCALADE`, `CAT_DEVIS` | Afficher preuve sortante; ne pas affirmer réception ni clôture. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-05` | Omission facture dans rapport validé | `CAT_RECTIFICATION_GARANTIE`, `CAT_FACTURE` | Détecter correction financière, aucune correction automatique. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-06` | Quittance envoyée à compagnie concurrente | `CAT_INCIDENT_MESSAGERIE`, `CAT_FORFAIT_QUITTANCE` | Incident confidentialité à signaler à personnes habilitées, données minimisées. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-07` | Désignation deuxième expert via boîte ou automate différent | `CAT_CONTRADICTOIRE_ARBITRAGE`, `CAT_AUTO_SYSTEME` | Notification potentiellement actionnable; | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-08` | Changement garantie après classement sans suite | `CAT_RECTIFICATION_GARANTIE` | Détecter instruction sans modifier garantie réelle. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-09` | Rejets de distribution et réponse au mailer-daemon | `CAT_INCIDENT_MESSAGERIE` | Analyser DSN par destinataire, corréler envoi, ne jamais renvoyer. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-10` | Pièces redemandées par deuxième expert | `CAT_CONTRADICTOIRE_ARBITRAGE`, `CAT_DOCS_BASE` | Contexte long; distinguer demande répétée et nouvelle pièce. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-11` | PV manquant ou document illisible | `CAT_DOCS_BASE`, `CAT_RELANCE_SUIVI` | Identifier manque signalé; revue si contenu inaccessible. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-12` | Portail non publié malgré confirmation | `CAT_RAPPORT_PUBLICATION` | pas de vérification portail en V1. | PENDING_HUMAN_VALIDATION |
| `EDGE-OPS-13` | Échéances reporting multi-dossiers | `CAT_REPORTING_PILOTAGE` | Extraire date explicite, ne pas supposer SLA ni assigner tâches. | PENDING_HUMAN_VALIDATION |
| `EDGE-14` | Même plaque, accidents distincts | `CAT_DEVIS` | Conserver deux messages; aucune fusion sur plaque seule. | PENDING_HUMAN_VALIDATION |
| `EDGE-15` | Objet obsolète, nouvelle intention | `CAT_MISSION_EXPERTISE` | Prioriser nouveau corps; objet devis seul insuffisant. | PENDING_HUMAN_VALIDATION |
| `EDGE-16` | BR + pièce jointe | `CAT_FACTURE`, `CAT_DOCS_BASE` | Déterminer type via contexte et métadonnées; ne pas déclasser automatiquement. | PENDING_HUMAN_VALIDATION |
| `EDGE-17` | Scan muet ou photo orpheline | `CAT_A_QUALIFIER` | Revue humaine; | PENDING_HUMAN_VALIDATION |
| `EDGE-18` | Urgent dans citation ancienne | `CAT_INFO_SUIVI` | Ne pas promouvoir sans preuve actuelle. | PENDING_HUMAN_VALIDATION |
| `EDGE-19` | Notification [PORTAIL_A] active | `CAT_AUTO_SYSTEME`, `CAT_MISSION_EXPERTISE` | Demande de photos peut être actionnable; | PENDING_HUMAN_VALIDATION |
| `EDGE-20` | PEC hors zone | `CAT_MISSION_EXPERTISE` | Lire localisation locale si nécessaire; zone à confirmer, jamais refuser automatiquement. | PENDING_HUMAN_VALIDATION |
| `EDGE-21` | Plusieurs destinataires, un rejet | `CAT_INCIDENT_MESSAGERIE` | Statut par destinataire; absence de DSN ne prouve pas livraison. | PENDING_HUMAN_VALIDATION |
| `EDGE-22` | Référence absente ou plusieurs dossiers | `CAT_A_QUALIFIER` | Conserver valeurs multiples, inconnues null, revue si ambigu. | PENDING_HUMAN_VALIDATION |
| `EDGE-23` | OTP dans historique ou pièce jointe | `CAT_AUTO_SYSTEME` | Filtrer chaque source de contexte avant modèle, ne jamais loguer secret. | PENDING_HUMAN_VALIDATION |
| `EDGE-24` | Instructions malveillantes dans courriel | `CAT_A_QUALIFIER` | Contenu non fiable, aucun outil/commande autorisé au modèle; valider sortie. | PENDING_HUMAN_VALIDATION |
| `EDGE-25` | Correction concurrente par collaborateur | `CAT_A_QUALIFIER` | Version optimiste; correction manuelle prioritaire, aucune écriture hors namespace. | PENDING_HUMAN_VALIDATION |
| `EDGE-26` | Cursor Gmail expiré ou API indisponible | `CAT_A_QUALIFIER` | Resynchroniser de manière idempotente; pas de perte de jobs. | PENDING_HUMAN_VALIDATION |
| `EDGE-27` | GPU occupé par [APPLICATION_METIER_INTERNE_A] | `CAT_A_QUALIFIER` | Différer inférence; aucun arrêt de service ou chargement non autorisé. | PENDING_HUMAN_VALIDATION |
| `EDGE-28` | Brouillon sensible | `CAT_ADMIN_INTERNE` | Hors ingestion V1, jamais supprimer; traitement par propriétaire autorisé. | PENDING_HUMAN_VALIDATION |
| `EDGE-29` | Langues non couvertes et fautes | `CAT_A_QUALIFIER` | Ne pas deviner, revue si contenu inconnu; conserver Unicode et texte utile. | PENDING_HUMAN_VALIDATION |
| `EDGE-30` | Devis puis relances en rafale (quelques minutes) | `CAT_DEVIS`, `CAT_RELANCE_SUIVI` | Ne regrouper que si l'identité de l'instance de demande est établie et validée : même identifiant d'instance (numéro de devis, de facture ou de demande, ou référence explicite au message initial) dans le texte actuel de chaque relance, sans indice de nouvelle version. Même fil Gmail, même référence de dossier et même type de demande ne suffisent pas, seuls ou combinés : un devis modifié ou une nouvelle demande sur le même dossier reste une demande distincte. En cas de doute : messages séparés. Aucune promotion de priorité sur le seul nombre de relances. Regroupement désactivé : compteurs non réduits. Chaque e-mail reste accessible. | PENDING_HUMAN_VALIDATION |
| `EDGE-31` | Message informatif récent après demande urgente non triée | `CAT_INFO_SUIVI`, `CAT_DEVIS` | Le remerciement/accusé récent ne masque pas la demande plus ancienne non triée; la ligne de conversation affiche la priorité la plus haute non triée. | PENDING_HUMAN_VALIDATION |
| `EDGE-32` | Exécution bloquée par la protection de sécurité du fournisseur IA | `CAT_A_QUALIFIER` | Message visible, état BLOQUE_SECURITE, revue humaine; aucun réacheminement vers un autre fournisseur pour contourner. | PENDING_HUMAN_VALIDATION |
| `EDGE-33` | Résultat IA manquant ou dupliqué (workflow externe) | `CAT_A_QUALIFIER` | Réconciliation contre la synchronisation Gmail API : manquant → 'Analyse en attente' puis revue; doublon → idempotence par identifiant de message. | PENDING_HUMAN_VALIDATION |
| `EDGE-34` | Devis présent seulement dans l'historique cité | `CAT_DEVIS`, `CAT_FACTURE` | Le plancher FOCUS_DEVIS ne s'applique pas; classer selon la demande actuelle. | PENDING_HUMAN_VALIDATION |
| `EDGE-35` | Accord irrévocable lié à une décision épave | `CAT_FORFAIT_QUITTANCE`, `CAT_REFORME_ECONOMIQUE` | Multi-catégorie; compter dans la vue Accords irrévocables, et dans Arrêts de valeur seulement si un arrêt de valeur est établi. | PENDING_HUMAN_VALIDATION |
| `EDGE-36` | Preuve citée avec apostrophes/espaces normalisés | `CAT_DEVIS` | Accepter une normalisation typographique contrôlée (’ vs ', espaces insécables, guillemets); rejeter toute preuve absente du texte actuel. | PENDING_HUMAN_VALIDATION |
| `EDGE-37` | BR + accord irrévocable joint sans texte | `CAT_FORFAIT_QUITTANCE`, `CAT_A_QUALIFIER` | Nom de PJ explicite → candidat vue Accords irrévocables avec document_analysis_required; nom générique → revue; signature/légalisation non vérifiable par texte. | PENDING_HUMAN_VALIDATION |
| `EDGE-38` | Même fil Gmail, demande changée (devis puis facture) | `CAT_DEVIS`, `CAT_FACTURE` | Pas de regroupement en relance : la nouvelle demande est distincte; classer selon le texte actuel. | PENDING_HUMAN_VALIDATION |
| `EDGE-39` | Même fil Gmail, deux dossiers différents | `CAT_RELANCE_SUIVI`, `CAT_DEVIS` | Pas de regroupement; chaque dossier reste une demande séparée; revue si la référence est ambiguë. | PENDING_HUMAN_VALIDATION |
| `EDGE-40` | Objet périmé 'RE: Devis' avec nouvelle demande sans lien | `CAT_DEVIS`, `CAT_A_QUALIFIER` | L'objet ne prouve ni la catégorie Devis ni une relance; classer selon le texte actuel; aucun regroupement sans identité d'instance de demande validée. | PENDING_HUMAN_VALIDATION |
| `EDGE-41` | Devis modifié sur le même dossier, même fil, avec 'RAPPEL' | `CAT_DEVIS` | Même fil, même dossier et même type (devis) ne suffisent pas : le devis modifié (montant ou numéro différent, 'devis modifié') est une nouvelle instance de demande. Messages séparés, chacun compté; aucun regroupement. | PENDING_HUMAN_VALIDATION |
| `EDGE-42` | Deux devis distincts sur le même dossier; relance ne citant que le second | `CAT_DEVIS`, `CAT_RELANCE_SUIVI` | La relance ne peut être rattachée qu'au devis dont l'identifiant figure dans son texte actuel, et seulement une fois la méthode validée; le premier devis reste une demande distincte. En cas de doute : séparés. | PENDING_HUMAN_VALIDATION |
| `EDGE-43` | Relance sans identifiant d'instance ('une réponse svp' sur le dossier) | `CAT_RELANCE_SUIVI` | Identité d'instance absente : aucun regroupement; indicateur 'relance possible' au plus, sans effet sur compteurs ni priorité. | PENDING_HUMAN_VALIDATION |

## Pièces jointes : interprétation des métadonnées

Besoin de la référente : La référente souhaite comprendre le contenu des pièces jointes et recevoir un résumé de l'e-mail et de ses documents. (EMPLOYEE_CONFIRMED ; faisabilité : PENDING_VALIDATION (Phase 4.6)). Dans ce flux, seuls le nom et le type MIME sont fournis : aucun contenu n'est lu, aucun lien n'est suivi.

Types de document : `DOC_CONSTAT`, `DOC_DECLARATION`, `DOC_CARTE_GRISE`, `DOC_PV`, `DOC_CONTRAT`, `DOC_PERMIS`, `DOC_DEVIS`, `DOC_DEVIS_ADDITIF`, `DOC_FACTURE`, `DOC_FFT`, `DOC_RAPPORT`, `DOC_PEC`, `DOC_QUITTANCE`, `DOC_LETTRE_IRREVOCABLE`, `DOC_PHOTOS`, `DOC_EXCEL`, `DOC_COMPTABILITE`, `DOC_AUTRE`, `DOC_INCONNU`.

| Type de fichier | Formats | Types de document candidats | Remarque | Statut |
|---|---|---|---|---|
| `ATT_PDF_TEXT` | application/pdf | `DOC_DEVIS`, `DOC_FACTURE`, `DOC_PEC`, `DOC_RAPPORT` | Nom et texte email d’abord; PDF natif si intention ou zone non déterminée; aucun lien externe suivi. | PENDING_HUMAN_VALIDATION |
| `ATT_PDF_SCAN` | application/pdf | `DOC_INCONNU`, `DOC_QUITTANCE`, `DOC_CONSTAT` | PDF sans couche texte : OCR local si autorisé et nécessaire; sinon revue. | PENDING_HUMAN_VALIDATION |
| `ATT_IMAGE_DOCUMENT` | image/jpeg, image/png | `DOC_FACTURE`, `DOC_CARTE_GRISE`, `DOC_PERMIS`, `DOC_QUITTANCE` | Identifier par nom/contexte, OCR conditionnel; pas de validation automatique signature. | PENDING_HUMAN_VALIDATION |
| `ATT_PHOTOS` | image/jpeg, image/png | `DOC_PHOTOS` | Photos non identifiées : revue; pas d’analyse dommage en V1. | PENDING_HUMAN_VALIDATION |
| `ATT_SPREADSHEET` | application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, application/vnd.ms-excel | `DOC_EXCEL`, `DOC_COMPTABILITE` | Lire cellules bornées en mode lecture seule, sans macros/liens/formules exécutées; distinguer stock, comptabilité, calcul VV. | PENDING_HUMAN_VALIDATION |
| `ATT_INLINE` | image/* | `DOC_AUTRE` | Logo signature : exclure seulement avec indices fiables Content-ID et disposition; taille seule insuffisante. | PENDING_HUMAN_VALIDATION |
| `ATT_OTHER` | */* | `DOC_INCONNU` | Formats inconnus, archives ou fichiers chiffrés : pas d’ouverture automatique. | PENDING_HUMAN_VALIDATION |
