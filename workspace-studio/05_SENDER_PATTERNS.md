# 05 — Familles d'expéditeurs

> Paquet MailFlow Studio 0.1.0-draft.1 · référentiel 1.1.3-draft.1 · fichier généré par `tools/build_studio_package.py`, ne pas modifier à la main. Sources : `knowledge-base/sender_patterns.json` (df6bbd850025). Statut : propositions en attente de validation humaine, non activées en production.

Familles seulement : aucun domaine, aucune adresse, aucun nom d'organisation. La reconnaissance par domaine reste déterministe dans MailFlow. Un expéditeur n'indique jamais seul la catégorie ou l'urgence.

### `SND_INSURER_HQ` — Siège compagnie d'assurance (Direction, Réclamations, Prestataires, Contradictoire)

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_REPORTING_PILOTAGE`, `CAT_RECLAMATION_ESCALADE`, `CAT_COMPTA_HONORAIRES`, `CAT_CONTRADICTOIRE_ARBITRAGE`, `CAT_RAPPORT_PUBLICATION`, `CAT_RECTIFICATION_GARANTIE`
- Messages récurrents :
  - Demande consolidée avec pièce jointe Excel (.xlsx) et date limite ('au plus tard le...').
  - Notification de désignation 2e expert / arbitre avec lien temporaire portail (ex. [PORTAIL_C] valide 7 jours).
  - Interpellation de l'Entité Réclamations ou Direction Sinistres demandant avis technique ou explications sur retard.
  - Envoi périodique des détails de règlements/virements (colonne N) et motifs de rejet d'honoraires.
- Exceptions :
  - Un même domaine compagnie (ex. [DOMAINE_ASSUREUR_A], [DOMAINE_ASSUREUR_B], [DOMAINE_ASSUREUR_D]) héberge à la fois le siège et les agences locales ; il faut distinguer par préfixe d'adresse (ex. ag.*, bgd.*, assurances.*, agence.* vs noms nominatifs siège ou services centraux).

### `SND_INSURER_AGENCY` — Agence générale ou Bureau Direct d'assurance

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_MISSION_EXPERTISE`, `CAT_DOCS_BASE`, `CAT_DEVIS`, `CAT_FACTURE`, `CAT_FORFAIT_QUITTANCE`, `CAT_RELANCE_SUIVI`, `CAT_RECLAMATION_ESCALADE`, `CAT_RECTIFICATION_GARANTIE`
- Messages récurrents :
  - Messages très courts avec pièce jointe scannée ou photo WhatsApp ('BONJOUR VOICI LE DEVIS', 'Ci-joint la facture', 'BONNE RECEPTION').
  - Relances brèves ('RAPPEL', 'RAPPEL URGENT', 'Une réponse svp').
  - Demandes de passage terrain avec numéro de téléphone de l'assuré dans le corps.
  - Réutilisation fréquente d'un même fil sur plusieurs mois (de la demande d'expertise initiale jusqu'à la facture finale et aux photos après réparation).
- Exceptions :
  - De nombreux agents généraux (notamment [ASSUREUR_E], [ASSUREUR_A], [ASSUREUR_D]) utilisent des adresses @gmail.com ou @yahoo.com ; le domaine seul ne suffit donc pas à les distinguer des particuliers ou garages.

### `SND_BROKER` — Courtier d'assurance

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_REPORTING_PILOTAGE`, `CAT_FORFAIT_QUITTANCE`, `CAT_RELANCE_SUIVI`, `CAT_RECLAMATION_ESCALADE`
- Messages récurrents :
  - Envoi automatisé périodique des dossiers en instance (.xls) avec instruction de répondre uniquement aux adresses en Cc ([COURTIER_A]).
  - Relances rapprochées sur proposition forfaitaire ([COURTIER_B]) ou escalade vers la direction prestataires compagnie ([COURTIER_C]).
- Exceptions :
  - Les mails [COURTIER_A] proviennent de '[ADRESSE]' mais nécessitent une réponse vers les gestionnaires en copie.

### `SND_ASSISTANCE_TPA` — Société d'assistance / Délégataire de prise en charge

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_MISSION_EXPERTISE`
- Messages récurrents :
  - Objet standardisé 'Référence dossier : [NUM]', corps standard 'Merci de trouver ci-joint la prise en charge.' et PDF natif 'PEC.pdf' contenant toutes les données véhicule et localisation.
- Exceptions :
  - Certaines PEC concernent des villes hors zone d'affectation du cabinet ; le texte du mail ne permet pas de les distinguer sans lire le PDF.

### `SND_GARAGE_DEALER` — Garage réparateur et concessionnaire agréé

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_DEVIS`, `CAT_FACTURE`, `CAT_MISSION_EXPERTISE`, `CAT_DOCS_BASE`, `CAT_A_QUALIFIER`
- Messages récurrents :
  - Transmission de devis additif avec plusieurs photos de dommages ('IMG_xxxx.jpg').
  - Demande urgente de Fiche Fin de Travaux (FFT) signée et cachetée.
  - Envoi minimaliste ('BONJOUR', 'BR', 'BONNE RÉCEPTION') accompagné d'un scan CamScanner ou de photos WhatsApp.
- Exceptions :
  - Forte proportion de garages indépendants utilisant @gmail.com ; identification facilitée par la signature commerciale (zone industrielle, tôlerie, peinture, auto).

### `SND_PEER_EXPERT` — Cabinet d'expertise confrère ou expert arbitre

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_CONTRADICTOIRE_ARBITRAGE`, `CAT_DOCS_BASE`, `CAT_RAPPORT_PUBLICATION`
- Messages récurrents :
  - Transmission de rapport préliminaire cosigné, rapport arbitral, proposition de chiffrage ou fichier Excel de calcul de valeur vénale.
  - Demandes de pièces complémentaires (facture de réparation, photos en cours, PV, attestation adverse) avant cosignature.
- Exceptions :
  - [PRESTATAIRE_A] intervient à la fois comme cabinet d'expertise (1er expert) et comme support technique de la plateforme [PORTAIL_A].

### `SND_FLEET_LLD` — Loueur longue durée (LLD) / Gestionnaire de flotte

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_FACTURE`, `CAT_RAPPORT_PUBLICATION`, `CAT_RELANCE_SUIVI`
- Messages récurrents :
  - Transmission de facture de réparation avec demande d'activation de rapport.
  - Relance pour retard de traitement sur dossier collégial/contradictoire.
- Exceptions :
  - Les loueurs de courte durée locaux sont généralement les assurés finaux et n'écrivent pas directement (passage via agence).

### `SND_PLATFORM_SYSTEM` — Plateformes automatisées et notifications système

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_INCIDENT_MESSAGERIE`, `CAT_COMPTA_HONORAIRES`, `CAT_MISSION_EXPERTISE`, `CAT_AUTO_SYSTEME`
- Messages récurrents :
  - [DOMAINE_PRESTATAIRE_B] : factures d'abonnement/activité [PORTAIL_A].
  - [DOMAINE_PORTAIL_A] : notifications automatiques d'enregistrement de mission (souvent visibles en bas de fils transférés par les agences [ASSUREUR_B]).
- Exceptions :
  - Selon un échange observé (29/10/2026), le cabinet considère les désignations automatiques provenant de '[ADRESSE]' comme non recevables à son niveau (à confirmer dans open_questions.json).

### `SND_INTERNAL_OR_UNIDENTIFIED` — Expéditeur personnel, interne ou non identifié

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_A_QUALIFIER`, `CAT_COMPTA_HONORAIRES`, `CAT_DOCS_BASE`
- Messages récurrents :
  - Envois mobiles ('Envoyé de mon iPhone') sans objet contenant des photos brutes (1 à 22 JPEG) ou des documents comptables internes.
- Exceptions :
  - Inclut des collaborateurs internes ou comptables utilisant des comptes personnels @gmail.com (ex. envoi de balance générale ou d'acte de vente).

### `SND_JUDICIAL` — Autorité ou expert judiciaire

- Statut : PENDING_HUMAN_VALIDATION
- Demandes typiques : `CAT_JUDICIAIRE`
- Messages récurrents :
  - Demande de rapport, photos ou archives pour affaire judiciaire
- Exceptions :
  - Vérifier identité et demande; pas de domaine confirmé
