# Audit de l'écosystème Google — 30 novembre 2026

**Source :** `GWS-20261130` (investigation sur place rapportée par le développeur) et `STUDIO-20261130`. Aucune capture n'est stockée dans le dépôt. Rien n'a été revérifié dans cette phase : aucun accès Google Cloud, Admin Console ou Gmail n'a été effectué pendant la Phase 4.0–4.1.

**Statuts :** **CONSTATÉ** = observé par le développeur dans la console ; **NON FAIT** = explicitement non réalisé ; **À VÉRIFIER** = état incertain.

## 1. Google Workspace

| Élément | Valeur | Statut |
|---|---|---|
| Édition | Google Workspace Business Standard | CONSTATÉ |
| Domaine | `expertiseshoul.net` | CONSTATÉ |
| Boîte professionnelle | `contact@expertiseshoul.net` | CONSTATÉ |
| Licences attribuées | 13 | CONSTATÉ |
| Formule | Flexible | CONSTATÉ |
| Abonnement | Actif au moment de l'inspection | CONSTATÉ |
| Accès Admin Console | Oui | CONSTATÉ |
| Accès Workspace Studio | Oui, inclus dans l'abonnement | CONSTATÉ |
| Avis d'échec de paiement | Reçu auparavant, suspension possible à partir du 7/12/2026 | CONSTATÉ (avis) |
| Résolution du paiement | Console : abonnement actif + avertissement sur le moyen de paiement secondaire | **À VÉRIFIER** (Q-34) |

**Conséquences :**

- La boîte est un compte Workspace, pas un compte Gmail grand public. Cela lève le principal bloquant OAuth signalé par les revues (B1 de REV-A) : une application OAuth *Internal* évite la vérification publique. Exemption à confirmer pour ce locataire.
- L'abonnement Workspace **ne doit pas** être considéré comme incluant un usage programmatique illimité de Gemini API ou de Vertex AI. Ce sont des services facturés séparément.
- Si le paiement n'est pas régularisé, une suspension au 7/12 couperait Gmail, Studio et l'accès OAuth. Risque opérationnel à lever avant tout pilote.

## 2. Google Cloud

| Élément | Valeur | Statut |
|---|---|---|
| MFA pour l'accès Google Cloud | Activée | CONSTATÉ |
| Organisation Cloud | Visible sous `expertiseshoul.net` | CONSTATÉ |
| Projet dédié | Nom `MailFlow`, ID `mailflow-expertise-shoul` | CONSTATÉ |
| Gmail API | Activée | CONSTATÉ |
| Google Auth Platform | Configurée | CONSTATÉ |
| Audience OAuth | Internal | CONSTATÉ |
| Scope | `https://www.googleapis.com/auth/gmail.readonly` sélectionné pendant la configuration | CONSTATÉ ; persistance **À VÉRIFIER** (Q-35) |
| Client OAuth | — | **NON FAIT** |
| URL de rappel OAuth | — | **NON FAIT** |
| Autorisation de la boîte | — | **NON FAIT** |
| Refresh token | — | **NON FAIT** |
| Connexion Google Identity (OIDC) de l'application | — | **NON FAIT** |
| Facturation Cloud | — | **NON FAIT** |
| API Vertex AI | — | **NON FAIT** |
| Gemini API payante | — | **NON FAIT** |

Aucun identifiant OAuth ni clé API ne doit être créé pendant cette phase. Configurer l'application OAuth **ne donne pas** à MailFlow l'accès à la boîte : il faut un client, un consentement explicite du compte de la boîte et un refresh token stocké chiffré.

**À ne pas supposer :**

- que le scope `gmail.readonly` est bien enregistré (revérifier dans la console) ;
- que l'audience Internal dispense de toute évaluation (le confirmer dans la console de ce locataire) ;
- qu'un plafond de dépenses Vertex AI existe et fonctionne comme décrit par REV-A (affirmation datée du 10/11/2026, non vérifiée ici).

## 3. Workspace Studio — capacités constatées

| Capacité | Constat |
|---|---|
| Déclencheur « message Gmail entrant » | Oui |
| Filtrage d'e-mails spécifiques | Oui (marqueur + expéditeur de test) |
| Extraction d'informations par Gemini (*Extraire*) | Oui |
| Prompt Gemini personnalisé | Oui |
| Décisions Gemini | Oui (non testé) |
| Étapes conditionnelles | Oui (non testé) |
| Google Sheets (ajout de ligne) | Oui, testé — **seul chemin exécuté avec succès : Gmail → Gemini → Sheets** |
| Actions Gmail | Présentes (non testées ; **interdites** pour MailFlow V1 en écriture) |
| Actions Google Chat | Présentes (non testées) |
| Actions Drive | Présentes (non testées) |
| Compétences réutilisables | Interface présente : création, éditeur d'instructions, génération assistée, *Ajouter depuis Drive* |
| Webhook sortant | Étape visible après activation administrateur ; **aucune livraison testée** (pas d'URL, pas de requête) |

**Correction Phase 4.2 (constat Codex 6) :** seul Gmail → Gemini → Sheets a été testé. Livraison webhook, compatibilité de l'identifiant de message, entrée sécurisée et quotas restent non vérifiés. Registre de tous les messages (classés, bloqués, échecs) : voir le rapport Studio §0.

Les résultats détaillés de la preuve de concept sont dans [benchmarks/reports/workspace-studio-20261130/STUDIO_POC_REPORT.md](../benchmarks/reports/workspace-studio-20261130/STUDIO_POC_REPORT.md).

### 3.1 Compétences

- Le sélecteur Drive affiche Google Docs, PDF, Markdown, feuilles de calcul et archives. **Qu'un format apparaisse dans le sélecteur ne prouve pas** qu'il soit interprété de façon fiable comme connaissance d'exécution.
- Aucune compétence MailFlow de production n'a été créée. Aucun référentiel complet n'a été téléversé.
- Proposition de paquet de connaissances : [STUDIO_KNOWLEDGE_PACKAGE_PROPOSAL.md](STUDIO_KNOWLEDGE_PACKAGE_PROPOSAL.md). Git reste la source canonique.

### 3.2 Webhooks

| Point | État |
|---|---|
| Paramètre organisationnel | Désactivé au départ, activé pour l'essai |
| Retour à « désactivé » après l'essai | Recommandé, **non confirmé** (Q-40) |
| Étape *Send Webhook* | URL, POST, payload, variables des étapes précédentes |
| Variables retenues | *Étape 1 : ID d'adresse e-mail* ; *Étape 2 : Contenu créé par Gemini* |
| URL configurée / requête envoyée | Non / non |
| Valeur réelle de l'identifiant | Non observée (Q-37) |
| Authentification, en-têtes personnalisés | Non résolu (Q-38) |
| Allowlist d'URL (éditions supérieures) | Semble absente en Business Standard ; **à vérifier** dans la documentation officielle |

Règle : ne jamais exposer le serveur de production ni Wexia pour recevoir un webhook. Les options d'entrée sécurisée seront évaluées en Phase 4.4.

## 4. Limitation clé : écran pré-inférence avec Studio

Studio se déclenche sur un message Gmail entrant et passe directement le sujet, le corps et les noms de PJ à Gemini. Dans la configuration constatée, **MailFlow ne peut pas filtrer le contenu (OTP, liens de réinitialisation, jetons) avant que Gemini ne le reçoive**.

Pistes à étudier (aucune vérifiée) :

| Piste | Évaluation préliminaire |
|---|---|
| Studio déclenché par une autre source (ligne Sheets, fichier Drive, message Chat) alimentée par MailFlow avec du texte assaini | Existence d'un tel déclencheur non constatée. À vérifier. Ferait de Studio un moteur d'inférence en aval de MailFlow. |
| MailFlow réexpédie une copie assainie vers une boîte surveillée par Studio | Exigerait l'envoi de mails : **exclu** (périmètre V1 sans envoi, scope readonly) |
| Filtres Gmail ou condition Studio excluant les OTP connus | La condition voit le contenu brut ; exclusion par motif possible mais non équivalente à l'écran MailFlow (formats inconnus, messages mixtes) |
| Compter sur la protection Studio | Elle vise les instructions malveillantes, pas les secrets ; non démontrée pour les OTP |

**Tant qu'aucune piste n'est démontrée, c'est une limitation matérielle de l'option A (Studio)** : le traitement de secrets par Gemini relève alors des conditions de données Workspace, et doit être explicitement accepté par la direction (Q-32, Q-39).

## 5. Actions de suivi

| # | Action | Responsable | Question |
|---|---|---|---|
| 1 | Confirmer la régularisation du paiement Workspace avant le 7/12 | Administrateur | Q-34 |
| 2 | Remettre le paramètre webhook Studio à « désactivé » et confirmer que le workflow de test est inactif | Administrateur | Q-40 |
| 3 | Vérifier dans l'historique Studio que seuls les messages de test ont atteint Gemini | Administrateur | Q-44 |
| 4 | Revérifier la persistance du scope `gmail.readonly` | Administrateur + développeur | Q-35 |
| 5 | Obtenir l'autorisation écrite de la direction pour le traitement IA réel (Studio et/ou Vertex) | Direction | Q-32 |
| 6 | Décider facturation Cloud, budget et plafond | Direction | Q-33 |
| 7 | Mesurer le volume réel (entrants/jour, pointes) | Développeur, après autorisation readonly | Q-07 |

L'analyse juridique CNDP reste différée à la demande du client. La confidentialité et la sécurité techniques ne le sont pas.
