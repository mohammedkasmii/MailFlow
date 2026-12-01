# 01 — Taxonomie de classification

> Paquet MailFlow Studio 0.1.0-draft.1 · référentiel 1.1.3-draft.1 · fichier généré par `tools/build_studio_package.py`, ne pas modifier à la main. Sources : `knowledge-base/taxonomy.json` (19420f71afab). Statut : propositions en attente de validation humaine, non activées en production.

19 catégories canoniques, 83 sous-catégories. Classification **multi-étiquette** : une catégorie principale et, si le message en relève réellement, d'autres catégories. Repli : `CAT_A_QUALIFIER`.

## Vues de travail de la référente

Vues de travail demandées par la référente le 30/11/2026. Ce sont des vues (filtres + compteurs) au-dessus des IDs canoniques existants, pas de nouvelles catégories. Le rattachement aux IDs est une proposition à valider; l'importance métier n'est pas une priorité d'urgence.

### Devis (`FOCUS_DEVIS`)

- Termes employés : devis, devis à traiter, accord sur devis
- Catégories : `CAT_DEVIS`
- Importance métier : HIGH (EMPLOYEE_CONFIRMED) — n'est pas une urgence
- Rattachement aux identifiants : PROPOSED, PENDING_VALIDATION

### Arrêts de valeur (`FOCUS_ARRET_VALEUR`)

- Termes employés : arrêt de valeur, arrêt des valeurs
- Catégories : `CAT_REFORME_ECONOMIQUE` ; sous-catégories : `SUB_ARRET_VALEURS`
- Importance métier : HIGH (EMPLOYEE_CONFIRMED) — n'est pas une urgence
- Rattachement aux identifiants : PROPOSED, PENDING_VALIDATION
- Point ouvert : Le terme employé 'arrêt de valeur' est rapproché de SUB_ARRET_VALEURS ('Arrêt des valeurs') et du synonyme VV (GLOS_009); équivalence à confirmer.
- Point ouvert : Inclure ou non SUB_VALEUR_VENALE et les arbitrages de valeur vénale (CAT_CONTRADICTOIRE_ARBITRAGE) dans la vue.
- Point ouvert : Promotion éventuelle en catégorie de premier niveau : non décidée (Q-27).

### Accords irrévocables (`FOCUS_ACCORD_IRREVOCABLE`)

- Termes employés : accord irrévocable, lettre irrévocable
- Catégories : `CAT_FORFAIT_QUITTANCE` ; sous-catégories : `SUB_LETTRE_IRREVOCABLE_EPAVE`
- Importance métier : HIGH (EMPLOYEE_CONFIRMED) — n'est pas une urgence
- Rattachement aux identifiants : PROPOSED, PENDING_VALIDATION
- Point ouvert : L'audit rapporte 'accord irrévocable' et 'lettre irrévocable' (A1, dataset annexes); sous-catégorie actuelle mêle lettre irrévocable et décision épave.
- Point ouvert : Séparation éventuelle de SUB_LETTRE_IRREVOCABLE_EPAVE en deux sous-catégories : non décidée (Q-27).

## Catégories

### `CAT_MISSION_EXPERTISE` — Demande d'expertise et prise en charge

Ouverture ou affectation d'une nouvelle mission d'expertise avant ou après réparation, incluant les prises en charge (PEC) d'assistance.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_MISSION_AVANT_REP` — Demande d'expertise avant réparation (OBSERVED)
  - `SUB_MISSION_APRES_REP` — Demande d'expertise après réparation / photos fin de travaux (OBSERVED)
  - `SUB_PEC_ASSISTANCE` — Prise en charge assistance (PEC) (OBSERVED)
  - `SUB_MISSION_HORS_ZONE` — Mission potentiellement hors zone d'affectation (OBSERVED)
  - `SUB_MISSION_EN_COURS` — Expertise en cours de réparation (REPORTED_OBSERVATION)
  - `SUB_PASSAGE_PHOTOS` — Passage / prise ou reprise de photos (REPORTED_OBSERVATION)
- Inclure si :
  - Demande explicite d'expertiser un véhicule avant ou après réparation.
  - Transmission d'une prise en charge (PEC) avec coordonnées assuré et localisation.
  - Invitation d'un garage ou d'une agence à prendre les photos après réparation ou pièces sous réserve.
- Exclure si :
  - Envoi isolé d'un devis ou d'une facture sans demande de passage terrain (voir CAT_DEVIS ou CAT_FACTURE).
  - Simple fil conservant un ancien objet 'DEMANDE D'EXPERTISE' alors que le nouveau message concerne une facture ou une relance.
- Compatible avec : `CAT_DOCS_BASE`, `CAT_FACTURE`, `CAT_RELANCE_SUIVI`
- Souvent confondue avec : `CAT_DEVIS`, `CAT_FACTURE`, `CAT_RELANCE_SUIVI`
- Exemples anonymisés :
  - Objet: DEMANDE D'EXPERTISE [ASSURE] [IMMAT] SIN N [SINISTRE] | Corps: Prière d'expertiser le véhicule cité en objet. Contact: [TEL].
  - Objet: Référence dossier : [REF] | Corps: Merci de trouver ci-joint la prise en charge. | PJ: PEC.pdf

### `CAT_DOCS_BASE` — Documents de base et pièces justificatives

Transmission de pièces administratives ou justificatives nécessaires à l'instruction du dossier hors devis et factures de réparation.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_CONSTAT_DECLARATION` — Constat amiable ou déclaration de sinistre (OBSERVED)
  - `SUB_CARTE_GRISE` — Carte grise (OBSERVED)
  - `SUB_PV_POLICE` — Procès-verbal (PV) ou récépissé (OBSERVED)
  - `SUB_FACTURE_ACHAT_VEHICULE` — Facture d'achat du véhicule (pour valeur vénale) (OBSERVED)
  - `SUB_ATTESTATION_CONTRAT` — Contrat d'assurance, attestation, permis ou déclaration sur l'honneur (OBSERVED)
  - `SUB_PHOTOS_SINISTRE` — Photos du véhicule ou du sinistre (OBSERVED)
- Inclure si :
  - Envoi de constat, PV, carte grise, contrat, permis, attestation, facture d'achat du véhicule ou photos demandées.
  - Réponse explicite à une demande de documents de base du cabinet.
- Exclure si :
  - Facture de réparation ou d'achat de pièces détachées de réparation (voir CAT_FACTURE).
  - Devis de réparation (voir CAT_DEVIS).
- Compatible avec : `CAT_MISSION_EXPERTISE`, `CAT_DEVIS`, `CAT_CONTRADICTOIRE_ARBITRAGE`
- Souvent confondue avec : `CAT_FACTURE`, `CAT_A_QUALIFIER`
- Exemples anonymisés :
  - Objet: [ASSURE] | Corps: Veuillez trouver en pj les documents de base et numéro [TEL]. | PJ: CART GRISE.pdf, CONSTAT.pdf, CONTART.pdf
  - Objet: RE: [ASSURE] [IMMAT] | Corps: Ci-joint le document demandé. | PJ: CARTE GRISE [PRENOM].jpg

### `CAT_DEVIS` — Devis de réparation et demande d'accord

Transmission d'un devis initial, modificatif ou additif, ou demande d'accord sur devis.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_DEVIS_INITIAL` — Devis initial de réparation (OBSERVED)
  - `SUB_DEVIS_ADDITIF` — Devis additif / complémentaire après démontage (OBSERVED)
  - `SUB_DEVIS_MODIFICATIF` — Devis modificatif ou de remplacement (OBSERVED)
  - `SUB_ACCORD_REP` — Demande / transmission accord réparation (REPORTED_OBSERVATION)
  - `SUB_ACCORD_PUBLIE` — Accord publié ou contesté (REPORTED_OBSERVATION)
- Inclure si :
  - Nouveau message transmettant un devis (initial, additif, modificatif) ou demandant un accord/validation de devis.
  - Mention explicite d'un montant de devis ou de pièces complémentaires à valider.
- Exclure si :
  - Message d'un fil contenant 'Devis' dans un ancien objet alors que le nouveau message transmet la facture finale (voir CAT_FACTURE).
  - Une relance sans nouveau devis garde CAT_DEVIS si le devis est l’objet actuel, avec intention RELANCE.
- Compatible avec : `CAT_DOCS_BASE`, `CAT_RELANCE_SUIVI`
- Souvent confondue avec : `CAT_FACTURE`, `CAT_RELANCE_SUIVI`, `CAT_A_QUALIFIER`
- Exemples anonymisés :
  - Objet: DEVIS ADDITIF [IMMAT] [ASSURE] | Corps: Veuillez trouver ci-joint le devis additif... jupe arrière nécessite réparation.
  - Objet: TR: CamScanner [DATE].pdf | Corps: Veuillez trouver ci-joint le devis de réparation de [ASSURE] immat [IMMAT].

### `CAT_FACTURE` — Facture de réparation et pièces de clôture

Transmission d'une facture finale de réparation, d'une facture d'achat de pièces d'origine, d'une facture de rachat de vétusté ou d'une fiche fin de travaux (FFT).

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_FACTURE_FINALE` — Facture finale de réparation (OBSERVED)
  - `SUB_FACTURE_PIECES_ORIGINE` — Facture d'achat de pièces d'origine (OBSERVED)
  - `SUB_FACTURE_RACHAT_VETUSTE` — Facture concernant le rachat de vétusté / franchise (OBSERVED)
  - `SUB_FICHE_FIN_TRAVAUX` — Fiche fin de travaux (FFT) (OBSERVED)
  - `SUB_FACTURE_ADDITIVE` — Facture additive (REPORTED_OBSERVATION)
- Inclure si :
  - Envoi d'une ou plusieurs factures de réparation, factures additives ou factures de pièces détachées.
  - Envoi ou demande urgente de signature de Fiche Fin de Travaux (FFT).
- Exclure si :
  - Facture d'achat du véhicule neuf/occasion destinée au calcul de valeur vénale (voir CAT_DOCS_BASE).
  - Facture fournisseur d'abonnement logiciel ou note d'honoraires du cabinet (voir CAT_COMPTA_HONORAIRES).
- Compatible avec : `CAT_MISSION_EXPERTISE`, `CAT_RAPPORT_PUBLICATION`, `CAT_FORFAIT_QUITTANCE`
- Souvent confondue avec : `CAT_DOCS_BASE`, `CAT_DEVIS`, `CAT_COMPTA_HONORAIRES`
- Exemples anonymisés :
  - Objet: [ASSURE] [IMMAT] | Corps: Ci-joint la facture finale.
  - Objet: FFT / [ASSURE] // [MARQUE] [IMMAT] | Corps: BR

### `CAT_FORFAIT_QUITTANCE` — Forfait, quittance et accord irrévocable

Demandes ou retours signés liés aux procédures forfaitaires et rapides (HIFAD, Amane Auto Express, forfait classique) ainsi qu'aux lettres irrévocables / décisions épave. Pour les décisions épave, utiliser également CAT_REFORME_ECONOMIQUE si pertinent.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_DEMANDE_FORFAIT` — Demande d'offre forfaitaire / HIFAD Express (OBSERVED)
  - `SUB_QUITTANCE_HIFAD_SIGNEE` — Retour de quittance HIFAD ou A.A. Express signée (OBSERVED)
  - `SUB_RAPPORT_EVALUATION_SIGNE` — Retour de rapport d'évaluation / accord forfaitaire signé (OBSERVED)
  - `SUB_LETTRE_IRREVOCABLE_EPAVE` — Lettre irrévocable légalisée ou décision sur épave (OBSERVED)
  - `SUB_QUITTANCE_DEMANDEE` — Demande d’émission de quittance (REPORTED_OBSERVATION)
- Inclure si :
  - Demande de proposition forfaitaire ou de bascule en procédure HIFAD Express.
  - Retour de quittance HIFAD, rapport Amane Auto Express, forfait signé ou lettre irrévocable cachetée/légalisée.
  - Décision de l'assuré de garder ou céder l'épave.
- Exclure si :
  - Simple accusé de réception sans document signé retourné.
- Compatible avec : `CAT_RELANCE_SUIVI`, `CAT_RAPPORT_PUBLICATION`
- Souvent confondue avec : `CAT_RAPPORT_PUBLICATION`, `CAT_A_QUALIFIER`
- Exemples anonymisés :
  - Objet: TR: [ASSURE] // [MARQUE] [IMMAT] | Corps: Nous vous remettons ci-joint en retour la quittance Hifad signé par l'assuré.
  - Objet: [ASSURE] | Corps: Copie de la lettre irrévocable dûment cachetée et légalisée par notre assuré.

### `CAT_CONTRADICTOIRE_ARBITRAGE` — Expertise contradictoire, collégiale et arbitrage

Échanges impliquant un deuxième expert, une expertise collégiale, un expert arbitre ou un calcul/contrôle de valeur vénale contradictoire.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_DESIGNATION_2EME_EXPERT` — Désignation 2e expert / expertise collégiale (OBSERVED)
  - `SUB_RAPPORT_PRELIMINAIRE_CONFRERE` — Transmission rapport préliminaire ou proposition confrère (OBSERVED)
  - `SUB_COSIGNATURE_RAPPORT` — Échange pour cosignature ou pièces réclamées par confrère (OBSERVED)
  - `SUB_ARBITRAGE_VALEUR_VENALE` — Arbitrage et mode de calcul de la valeur vénale (OBSERVED)
- Inclure si :
  - Désignation d’un deuxième expert ou arbitre; ne pas déduire une obligation du montant seul.
  - Échanges entre cabinets d'expertise (propositions, rapports préliminaires cosignés, rapports arbitraux, modes de calcul VV).
- Exclure si :
  - Expertise unilatérale simple sans confrère ni arbitre.
- Compatible avec : `CAT_DOCS_BASE`, `CAT_RELANCE_SUIVI`, `CAT_RECLAMATION_ESCALADE`
- Souvent confondue avec : `CAT_RAPPORT_PUBLICATION`, `CAT_DEVIS`
- Exemples anonymisés :
  - Objet: Re: Expertise Collégiale - [REF]/[IMMAT] | Corps: Ci joint notre proposition ainsi que le rapport préliminaire cosigné.
  - Objet: Re: Avis des dommages supérieurs à 20.000 DH | Corps: Veuillez trouver ci-joint le mode de calcul de la valeur vénale. | PJ: MODE DE CALCULE.xlsx

### `CAT_RAPPORT_PUBLICATION` — Rapport d'expertise et publication portail

Demande de publication, republication ou remise d'un rapport d'expertise (ou avis de dommage), ainsi que signalement d'absence de visibilité sur un portail assureur ([PORTAIL_B], [PORTAIL_A], GED).

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_DEMANDE_PUBLICATION_RAPPORT` — Demande d'édition ou publication de rapport (OBSERVED)
  - `SUB_ANOMALIE_PORTAIL_GED` — Anomalie de publication / dossier invisible sur [PORTAIL_B] ou [PORTAIL_A] (OBSERVED)
  - `SUB_TRANSMISSION_RAPPORT_JUDICIAIRE` — Remise d'original de rapport pour procédure judiciaire (OBSERVED)
  - `SUB_CLOTURE_REOUVERTURE` — Clôture / réouverture de mission (REPORTED_OBSERVATION)
  - `SUB_VALIDATION_RAPPORT` — Validation du rapport (REPORTED_OBSERVATION)
- Inclure si :
  - Demande d'activer, publier, republier ou éditer un rapport d'expertise ou un avis de dommage.
  - Signalement qu'un rapport déclaré publié n'apparaît pas sur [PORTAIL_B] ou [PORTAIL_A].
  - Demande de remise d'original du rapport pour procédure judiciaire.
- Exclure si :
  - Rapport Excel consolidé multi-dossiers demandé par un siège (voir CAT_REPORTING_PILOTAGE).
  - Un rapport incomplet peut coexister avec CAT_RECTIFICATION_GARANTIE.
- Compatible avec : `CAT_FACTURE`, `CAT_RELANCE_SUIVI`, `CAT_RECTIFICATION_GARANTIE`
- Souvent confondue avec : `CAT_RECTIFICATION_GARANTIE`, `CAT_REPORTING_PILOTAGE`
- Exemples anonymisés :
  - Objet: RE: [REF] [ASSURE] | Corps: Le rapport n'a pas encore été publié.
  - Objet: Fwd: [ASSURE] [IMMAT] | Corps: L'avis de dommage n'a toujours pas été publié, ce qui bloque la désignation du 2e expert.

### `CAT_RECTIFICATION_GARANTIE` — Rectification, oubli et changement de garantie

Signalement d'une omission ou d'une erreur dans un rapport/devis/facture ou instruction de modification de garantie ou de procédure (RC vers DC/DTA, réforme vers normale).

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_OUBLI_RECTIFICATION_RAPPORT` — Oubli de facture ou demande de rapport additif / rectification (OBSERVED)
  - `SUB_CHANGEMENT_GARANTIE_PROCEDURE` — Changement de garantie (RC/DC/DTA) ou de procédure (OBSERVED)
  - `SUB_RECTIFICATION_FACTURE` — Demande de rectification de facture de réparation (OBSERVED)
- Inclure si :
  - Mention d'un oubli dans le rapport, d'un devis additif non inclus ou d'une annulation de règlement/rapport pour correction.
  - Instruction explicite de traiter le dossier sous une autre garantie (ex. Dommage Collision ou DTA au lieu de RC) ou procédure.
- Exclure si :
  - Contestation pure de l'appréciation technique de l'expert par l'assuré (voir CAT_RECLAMATION_ESCALADE).
- Compatible avec : `CAT_RAPPORT_PUBLICATION`, `CAT_RELANCE_SUIVI`, `CAT_RECLAMATION_ESCALADE`
- Souvent confondue avec : `CAT_RAPPORT_PUBLICATION`, `CAT_RECLAMATION_ESCALADE`
- Exemples anonymisés :
  - Objet: [ASSURE] [IMMAT] | Corps: Vous avez oublié d'ajouter le montant de la facture (1 460,00 DH)... dans votre rapport.
  - Objet: TR: urgent RE: facture [ASSURE] | Corps: Traiter le dossier dans le cadre de la garantie DOMMAGE COLLISION et non en RC.

### `CAT_RECLAMATION_ESCALADE` — Réclamation client, contestation et escalade

Réclamation formelle d'un assuré ou d'un intermédiaire, contestation technique d'un chiffrage/décision, ou escalade hiérarchique impliquant une direction compagnie ou une entité réclamations.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_ESCALADE_DIRECTION_ASSUREUR` — Escalade vers direction sinistres ou gestion prestataires (OBSERVED)
  - `SUB_RECLAMATION_ASSURE_DELAI` — Réclamation assuré pour retard ou absence de retour (OBSERVED)
  - `SUB_CONTESTATION_TECHNIQUE` — Contestation technique (réparation vs remplacement, pièce annulée) (OBSERVED)
- Inclure si :
  - Présence d'une entité réclamations ou d'un directeur/responsable siège interpellant le cabinet sur un retard ou un blocage.
  - Mention explicite d'une réclamation assuré, d'un mécontentement ou d'un refus de proposition technique.
- Exclure si :
  - Relance courtoise isolée sans plainte, contestation ni escalade hiérarchique (voir CAT_RELANCE_SUIVI).
- Compatible avec : `CAT_RELANCE_SUIVI`, `CAT_RECTIFICATION_GARANTIE`, `CAT_CONTRADICTOIRE_ARBITRAGE`
- Souvent confondue avec : `CAT_RELANCE_SUIVI`, `CAT_RECTIFICATION_GARANTIE`
- Exemples anonymisés :
  - Objet: TR: [SINISTRE] | Corps: Directeur sinistres [COMPAGNIE], merci d'intervenir d'urgence, le véhicule n'est toujours pas expertisé.
  - Objet: RE: [ASSURE] [IMMAT] | Corps: Notre assurée n'acceptant pas votre proposition actuelle, elle sollicite le remplacement des deux portes.

### `CAT_RELANCE_SUIVI` — Relance et suivi d'avancement de dossier

Demande d'état d'avancement, rappel simple ou répété, mise à jour logistique (coordonnées, disponibilité assuré, report RDV) ou annulation de mission.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_RELANCE_SIMPLE` — Premier rappel ou demande de statut (OBSERVED)
  - `SUB_RELANCE_MULTIPLE` — Relances successives sans retour visible (OBSERVED)
  - `SUB_ASSURE_INJOIGNABLE_REPORT` — Suivi assuré injoignable / report RDV / déblocage pré-déclaration (OBSERVED)
  - `SUB_ANNULATION_DESISTEMENT` — Demande d'annulation de mission (EAD, désistement) (OBSERVED)
  - `SUB_ATTENTE_PIECES` — Attente / demande de pièces (REPORTED_OBSERVATION)
- Inclure si :
  - Message court de type 'RAPPEL', 'Aimable rappel', 'Une réponse svp', 'merci de nous communiquer l'état d'avancement'.
  - Demande d'annulation de mission suite à désistement ou changement de procédure (ex. EAD).
  - Mise à jour d'un numéro de téléphone ou confirmation de disponibilité du véhicule.
- Exclure si :
  - Une réclamation explicite peut coexister avec une relance; ne pas forcer une catégorie unique.
  - Message apportant une pièce nouvelle majeure (devis, facture) qui devient la catégorie principale.
- Compatible avec : `CAT_DEVIS`, `CAT_RAPPORT_PUBLICATION`, `CAT_RECTIFICATION_GARANTIE`, `CAT_RECLAMATION_ESCALADE`
- Souvent confondue avec : `CAT_RECLAMATION_ESCALADE`, `CAT_RAPPORT_PUBLICATION`
- Exemples anonymisés :
  - Objet: RE: [ASSURE] [IMMAT] | Corps: Le client a opté pour la procédure EAD merci d'annuler cette mission.
  - Objet: RE: Proposition forfaitaire [REF] | Corps: Bonjour, Rappel SVP pour la proposition.

### `CAT_REPORTING_PILOTAGE` — Reporting compagnie, stock et pilotage qualité

Demandes consolidées multi-dossiers émanant des sièges compagnies ou courtiers (fichiers Excel d'instances, stock en cours, anti-fraude, bilans de délais/performance).

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_ETAT_INSTANCES_EXCEL` — État consolidé des dossiers en instance ou stock cabinet (OBSERVED)
  - `SUB_RELANCE_LOT_ACCORD_RAPPORT` — Fichier de relance en lot (accords/devis ou rapports non publiés) (OBSERVED)
  - `SUB_EVALUATION_PERFORMANCE_KPI` — Bilan de suivi de la performance et démarche qualité (OBSERVED)
  - `SUB_ENQUETE_ANTIFRAUDE` — Recensement des dossiers transmis à la cellule anti-fraude (OBSERVED)
- Inclure si :
  - Pièce jointe Excel (.xlsx/.xls) listant un portefeuille de sinistres avec demande de mise à jour de statuts ou de retour à échéance.
  - Communication qualité / KPI prestataire d'une compagnie.
- Exclure si :
  - Fichier Excel financier ou comptable (règlements, honoraires, balance générale : voir CAT_COMPTA_HONORAIRES).
  - Fichier Excel unitaire de calcul de valeur vénale d'un seul sinistre (voir CAT_CONTRADICTOIRE_ARBITRAGE).
- Compatible avec : `CAT_RELANCE_SUIVI`
- Souvent confondue avec : `CAT_COMPTA_HONORAIRES`, `CAT_RAPPORT_PUBLICATION`
- Exemples anonymisés :
  - Objet: Demande rapports | Corps: État d'avancement de chaque dossier relatif aux factures GED sans rapport [PORTAIL_B], retour au plus tard [DATE]. | PJ: ETAT [CABINET].xlsx
  - Objet: RE: Dispositif de suivi de la performance des prestataires | PJ: Délai des experts S1-2026.xlsx

### `CAT_COMPTA_HONORAIRES` — Comptabilité, règlements et notes d'honoraires

Flux administratifs et financiers du cabinet hors sinistres unitaires : détails de virements/règlements, rejets de notes d'honoraires, factures d'outils SaaS et comptabilité interne.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_DETAIL_REGLEMENTS_VIREMENTS` — Détail mensuel ou trimestriel des règlements / virements (OBSERVED)
  - `SUB_REGULARISATION_HONORAIRES` — Régularisation / procédure de règlement des notes d'honoraires (OBSERVED)
  - `SUB_FACTURE_FOURNISSEUR_OUTIL` — Facture fournisseur / plateforme métier (ex. [PORTAIL_A]) (OBSERVED)
  - `SUB_COMPTA_INTERNE` — Documents comptables internes (ex. balance générale) (OBSERVED)
- Inclure si :
  - Envoi d'un détail de virement/règlement mensuel ou trimestriel par la gestion prestataires.
  - Demande de régularisation de notes d'honoraires ou facture d'un prestataire du cabinet.
  - Fichier comptable interne (ex. balance générale).
- Exclure si :
  - Facture de réparation automobile liée à un sinistre (voir CAT_FACTURE).
- Compatible avec : —
- Souvent confondue avec : `CAT_FACTURE`, `CAT_REPORTING_PILOTAGE`
- Exemples anonymisés :
  - Objet: Détail des règlements de mois 09-2026 | Corps: Fichier global relatif aux règlements, colonne N pour le montant réglé. | PJ: [CABINET].xlsx
  - Objet: Facture Omega- [REF] | Corps: Relevé d'activité [PORTAIL_A] et facture correspondante.

### `CAT_INCIDENT_MESSAGERIE` — Incident technique de messagerie et erreur d'envoi

Notifications automatiques d'échec ou de délai de distribution (mailer-daemon, postmaster) et retours externes signalant une erreur de destinataire ou de compagnie.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : BUSINESS · sources : J1
- Sous-catégories :
  - `SUB_BOUNCE_ADRESSE_INVALIDE` — Échec SMTP 550 adresse introuvable ou domaine inexistant (OBSERVED)
  - `SUB_BOUNCE_BOITE_PLEINE` — Échec SMTP 552 boîte destinataire pleine (interne ou externe) (OBSERVED)
  - `SUB_BOUNCE_BLOCAGE_SERVEUR` — Message bloqué par serveur distant (550 5.4.1 Access denied) ou délai (4.4.1) (OBSERVED)
  - `SUB_ERREUR_DESTINATAIRE_COMPAGNIE` — Signalement que le sinistre n'appartient pas au destinataire (OBSERVED)
  - `SUB_REPONSE_A_REBOND` — Réponse adressée au système de rebond (REPORTED_OBSERVATION)
  - `SUB_BOUNCE_DELAY` — Retard temporaire de distribution (REPORTED_OBSERVATION)
- Inclure si :
  - Expéditeur mailer-daemon ou postmaster avec statut Delay/Failure/Undeliverable.
  - Réponse d'un destinataire indiquant que le sinistre ne concerne pas son agence ou sa compagnie.
- Exclure si :
  - Anomalie purement applicative sur portail [PORTAIL_B] ou [PORTAIL_A] (voir CAT_RAPPORT_PUBLICATION).
- Compatible avec : —
- Souvent confondue avec : `CAT_A_QUALIFIER`
- Exemples anonymisés :
  - Objet: Delivery Status Notification (Failure) | Corps: 550 5.4.1 Recipient address rejected: Access denied.
  - Objet: RE: [ASSURE] // [MARQUE] [IMMAT] | Corps: Bonjour Sinistre n'appartient pas à notre assurance.

### `CAT_A_QUALIFIER` — Message ambigu ou orphelin à vérifier

Sentinelle de compatibilité pour absence de catégorie fiable; requires_review reste un indicateur indépendant.

- Statut : PENDING_HUMAN_VALIDATION · base : REPORTED_OBSERVATION · type : FALLBACK · sources : J1
- Sous-catégories :
  - `SUB_ORPHELIN_SANS_TEXTE` — E-mail sans objet ni corps avec photo(s) brute(s) (OBSERVED)
  - `SUB_PJ_GENERIQUE_OPAQUE` — Message réduit à 'Bonjour'/'BR' avec PDF scanné ou image générique (OBSERVED)
  - `SUB_ACCUSE_RECEPTION_AMBIGU` — Formule 'Bonne réception' avec pièce jointe non nommée (OBSERVED)
- Inclure si :
  - Aucune catégorie métier fiable après analyse autorisée; message orphelin ou insuffisamment documenté.
- Exclure si :
  - Si une catégorie probable est étayée, garder la catégorie et activer requires_review.
- Compatible avec : —
- Souvent confondue avec : `CAT_DEVIS`, `CAT_FACTURE`, `CAT_DOCS_BASE`
- Exemples anonymisés :
  - Objet: (vide) | Corps: Envoyé de mon iPhone | PJ: PHOTO-[DATE].jpg
  - Objet: [ASSURE] IMM [IMMAT] PEUGEOT | Corps: BONJOUR + signature garage | PJ: CamScanner [DATE].pdf (couche texte vide)

### `CAT_JUDICIAIRE` — Judiciaire et contentieux

Demande ou procédure judiciaire, réquisition, contentieux explicite.

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · type : BUSINESS · sources : A1, A3
- Sous-catégories :
  - `SUB_REQ_TRIBUNAL` — Demande tribunal ou expert judiciaire (REPORTED_OBSERVATION)
  - `SUB_CONTENTIEUX` — Contentieux ou mise en demeure (REPORTED_OBSERVATION)
  - `SUB_ARCHIVES_JUDICIAIRES` — Transmission originaux / archives / photos judiciaires (REPORTED_OBSERVATION)
- Inclure si :
  - Demande explicite d’un tribunal ou expert judiciaire
  - Demande d’archives pour procédure judiciaire
- Exclure si :
  - Réclamation commerciale sans procédure judiciaire
- Compatible avec : —
- Souvent confondue avec : —

### `CAT_REFORME_ECONOMIQUE` — Réforme économique et épave

Évaluation de valeur vénale et procédure épave, hors simple devis réparation.

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · type : BUSINESS · sources : A1, A3
- Sous-catégories :
  - `SUB_VALEUR_VENALE` — Valeur vénale et mode de calcul (REPORTED_OBSERVATION)
  - `SUB_ARRET_VALEURS` — Arrêt des valeurs (REPORTED_OBSERVATION)
  - `SUB_DECISION_EPAVE` — Décision conservation / cession épave (REPORTED_OBSERVATION)
- Inclure si :
  - Demande de valeur vénale, arrêt valeurs ou décision épave
- Exclure si :
  - Devis standard sans question de valeur vénale
- Compatible avec : —
- Souvent confondue avec : —

### `CAT_AUTO_SYSTEME` — Notifications automatiques et sécurité

Flux émis par un système; une notification peut être actionnable.

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · type : SYSTEM · sources : A1, A2, A3
- Sous-catégories :
  - `SUB_OTP` — Authentification / OTP (REPORTED_OBSERVATION)
  - `SUB_OMEGAFLOW` — Notification [PORTAIL_A] (REPORTED_OBSERVATION)
  - `SUB_ARDEX_AUTO` — Notification [PORTAIL_B] (REPORTED_OBSERVATION)
  - `SUB_AUTRES_PORTAILS` — Autres plateformes ([ASSISTEUR_A], [APPLICATION_PHOTO_A], etc.) (REPORTED_OBSERVATION)
  - `SUB_OOO` — Réponse automatique d’absence (REPORTED_OBSERVATION)
  - `SUB_TICKETING` — Accusé automatique de ticket (REPORTED_OBSERVATION)
  - `SUB_AUTO_AUTRE` — Notification système autre (REPORTED_OBSERVATION)
- Inclure si :
  - Émetteur et modèle automatique identifiés
  - Message de sécurité
- Exclure si :
  - Message humain citant un portail
  - Rebond SMTP (CAT_INCIDENT_MESSAGERIE)
- Compatible avec : —
- Souvent confondue avec : —

### `CAT_INFO_SUIVI` — Information et confirmation

Message sans nouvelle demande métier identifiée.

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · type : COMMUNICATION · sources : A2, A3
- Sous-catégories :
  - `SUB_CC_INFO` — Copie informative (REPORTED_OBSERVATION)
  - `SUB_CONFIRMATION` — Accusé ou confirmation (REPORTED_OBSERVATION)
  - `SUB_INFO_GENERALE` — Information générale (REPORTED_OBSERVATION)
- Inclure si :
  - Accusé simple sans document métier ni action
  - Copie strictement informative
- Exclure si :
  - Bonne réception avec PJ métier inconnue
  - Nouvelle demande en copie
- Compatible avec : —
- Souvent confondue avec : —

### `CAT_ADMIN_INTERNE` — Administration interne et autres échanges

Coordination interne, documents non comptables, communication commerciale.

- Statut : PENDING_HUMAN_VALIDATION · base : PROPOSED_RECONCILIATION · type : BUSINESS · sources : A1, A2
- Sous-catégories :
  - `SUB_COORDINATION_INTERNE` — Coordination interne (REPORTED_OBSERVATION)
  - `SUB_TRANSFERT_INTERNE` — Transfert de document interne (REPORTED_OBSERVATION)
  - `SUB_COMMERCIALE` — Communication commerciale / abonnement (REPORTED_OBSERVATION)
- Inclure si :
  - Échange administratif hors sinistre et hors comptabilité
- Exclure si :
  - Honoraires, règlements, facture fournisseur
- Compatible avec : —
- Souvent confondue avec : —
