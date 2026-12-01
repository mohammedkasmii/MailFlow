# Fiche de validation agence

Date : __________   Référent métier : __________   Direction : __________   IT : __________

Remplir lors d'un atelier avec exemples réels, en lecture seule. Noter corrections dans `open_questions.json` / journal des décisions; ne pas activer les candidats automatiquement.

| Contrôle | Responsable | Décision / preuve |
|---|---|---|
| Catégories, sous-catégories et libellés proposés (Q01) | Métier / direction | __________ |
| Priorités P1–P4, 2e/3e rappel, notion d'urgence (Q02) | Métier / direction | __________ |
| HIFAD, CID, FFT, EAD, SAVA, SRV, seuils, délais (Q03–04) | Métier | __________ |
| Notifications OmegaFlow actionnables, ARDEX, PEC/zone (Q05–06) | Métier | __________ |
| Statistiques 30/90 jours, extraction et représentativité (Q07) | IT / développeur | __________ |
| Projet Workspace/OAuth lecture seule et accès Gmail (Q08) | Admin | __________ |
| Confidentialité, rétention, accès IA cloud éventuel (Q09–10) | Direction / IT | __________ |
| Jeu de test annoté, cas rares, split par fil (Q11, Q22) | Métier | __________ |
| PJ : besoin OCR, limites fichiers, formats (Q12) | Métier / développeur | __________ |
| Boîtes secondaires et statut réel de traitement (Q13–14) | Direction / métier | __________ |
| Rôles utilisateurs, GPU partagé, charge en pointe (Q15–17) | IT | __________ |
| Port/TLS/backup, contrat et acceptation (Q18–20) | IT / direction | __________ |
| Corrections Gmail, sécurité et périmètre historique, DSN (Q21, Q23–25) | Métier / IT | __________ |

### Ajouts du 30/11/2026 (KB 1.1.0-draft.1)

| Contrôle | Responsable | Décision / preuve |
|---|---|---|
| Rattachement des vues Devis / Arrêts de valeur / Accords irrévocables aux IDs (Q-27) | Référente | __________ |
| Plancher devis actif P2 et signaux P1 ; planchers des deux autres vues (Q-26, Q-27) | Référente + direction | __________ |
| Regroupement des relances : même fil, inter-fils, fenêtre, affichage (Q-28) | Référente | __________ |
| Contenu et longueur des résumés e-mail / documents (Q-29) | Référente | __________ |
| Libellés « Trié / Reporté » vs « Traité / En attente » (Q-31) | Référente | __________ |
| Nom de l'application métier : Wexia ou Workday (Q-30) | Référente + direction | __________ |
| Autorisation écrite du traitement IA réel (Studio et/ou Vertex) (Q-32) | Direction | __________ |
| Paiement Workspace, paramètre webhook, exécutions Studio limitées aux tests (Q-34, Q-40, Q-44) | Administrateur | __________ |
| Revue indépendante des correctifs de sécurité Phase 3.1 (Q-43) | Relecteur indépendant | __________ |

## Exercices métier (sans modifier Gmail)

Comparer les attentes sur : rappel d'un mot, devis initial/additif, même plaque avec deux accidents, BR + facture, scan sans contexte, judiciaire, notification OmegaFlow de mission vs accord publié, rejet d'un seul destinataire, rapport déclaré publié puis contesté, PEC hors zone, reporting avec échéance. Pour chaque message annoter catégories, intention, priorité, justification, action métier (oui/non/inconnue), revue de classification (oui/non), contexte nécessaire. Documenter tout désaccord.

## Gates

- [ ] Préparation : référentiel validé syntaxiquement et sources privées.
- [ ] Données réelles : autorisation accès, secrets protégés, minimisation, stockage/retention approuvés.
- [ ] Test GPU : accord responsable Wexia, limites et arrêt de l'expérience convenus.
- [ ] Cloud : approbation fournisseur et transfert; sinon désactivé.
- [ ] Pilot : catégories/règles/seuils validés, jeu humain indépendant, fonctionnement shadow mode (aucune écriture).
- [ ] Production : objectifs QA et charge de revue acceptés, sécurité/rollback/backup testé, labels limités namespace, aucune autre mutation Gmail; validation formelle du propriétaire.

Aucun gate n'est marqué validé par ce document.
