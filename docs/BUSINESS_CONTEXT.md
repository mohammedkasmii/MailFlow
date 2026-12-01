# Contexte métier et produit — MailFlow V1

> **Mise à jour du 30/11/2026 (KB 1.1.0-draft.1).** Les sections 1–8 ci-dessous datent du 27/11 et sont conservées comme historique. Elles sont amendées par la section 9 : une référente principale (et non 2–5 collaborateurs), Workspace Business Standard confirmé, trois vues métier prioritaires, résumés, relances, orientation cloud-primaire sans GPU partagé. En cas de conflit, la section 9 prévaut.

## 1. Situation

EXPERTISE SHOUL, cabinet d'expertise automobile, utilise une boîte Gmail professionnelle partagée par 2–5 collaborateurs. Le volume déclaré est de l'ordre de 100–200 messages/jour (estimation, à vérifier). L'application indépendante doit rendre les messages importants visibles, faciliter le classement et la recherche, sans remplacer Gmail ni les outils métier.

Les audits Gemini rapportent, au 27/11/2026 : 151 879 messages en boîte de réception (85 658 fils), 131 286 envoyés, 153 messages non lus (140 fils), 48 fils non lus associés à relances/urgences/réclamations, 18 fils non lus de plus de 48h, environ 30 fils d'incidents SMTP sur 30 jours, 1 712 brouillons, 32 messages étoilés et 11 spams non lus; aucun libellé personnalisé ni filtre automatique. Ces compteurs n'ont pas été reproduits par l'API. Non lu ≠ non traité. Les recherches ciblées peuvent se chevaucher. [A3 pp. 3–7]

L'audit initial couvre approximativement 400+ fils recensés, plus de 130 examinés et 25 messages ouverts en détail (limites rapportées, non inventaire exhaustif). La conversation suivante apporte des observations plus récentes, une simulation et une étude PJ. Le rapport 35 pages a été généré avant ces études et ne les contient pas. [A1 pp. 1–2, 20–21; A2 pp. 5–6, 30–53; A3 p. 1]

## 2. Cycle métier simplifié

Mission / déclaration → expertise avant réparation → devis initial et accord → expertise en cours et devis additif → contrôle après réparation et factures / FFT → rapport, publication et clôture. Ce cycle n'est pas universel : indemnisation forfaitaire (HIFAD, Amane Auto Express), réforme économique et épave, contradictoire, arbitrage, contentieux et procédures spécifiques peuvent suivre des parcours différents. Les messages contiennent aussi des demandes de documents, relances, reporting portefeuille, honoraires et flux techniques. [A1 pp. 3–13; A3 pp. 7–10]

Les interlocuteurs incluent sièges assureurs, agences, courtiers, garages, experts confrères, sociétés d'assistance, loueurs et flottes, autorités judiciaires, prestataires logiciels et collaborateurs. Les plateformes observées ou citées incluent OmegaFlow, ARDEX, Cover Edge, Weproov Go, WEB SAM, Ecosys, My-Auto et AIS-SinAuto. Leur mention ne justifie pas une intégration automatique.

## 3. Périmètre confirmé par le demandeur

- Application web autonome hébergée sur serveur agence, une boîte partagée; Gmail reste utilisable normalement.
- Classification multicatégorie et priorisation; libellés uniquement dans namespace MailFlow, conservation des mails dans leur emplacement d'origine. Aucune suppression, archive, modification de lecture ou envoi automatique.
- Pas d'intégration Wexia ni de portail assureur, pas de tâche/assignment, CRM, décision d'expertise ou gestion documentaire complète.
- L'agence possède et finance ses services Google si utilisés. Aucun transfert cloud automatique sans approbation.

## 4. Proposition de fonctionnalités à figer dans le PRD

Boîte intelligente (filtrage, recherche, résumé, priorité justifiée, lien Gmail), file À vérifier, vue incidents SMTP, historique du fil, corrections manuelles auditées et indicateurs de qualité. Le tableau de bord ne prétend pas connaître le statut réel du sinistre. Une classification peut comporter plusieurs catégories, intentions, types documentaires, organisations et indicateurs. Priorité unique P1–P4; action métier requise et vérification de classification sont indépendantes. Si action inconnue, null. Si plusieurs références, conserver toutes avec provenance et ne pas fusionner par plaque.

## 5. Résultats des études et limites

| Étude | Résultats rapportés | Limite |
|---|---|---|
| 50 derniers fils (A2 pp. 6–32) | P1 10, P2 17, P3 12, P4 11; 39 actions métier, 24 besoins de contexte, 8 revues, 26 candidats règles, 20 IA, 4 revue primaire | Classification Gemini non validée; fenêtre courte, salve notifications |
| 50 mails avec PJ (A2 pp. 40–46) | 9 sujet seul, 25 sujet+corps, 5 métadonnées en plus, 8 contenu requis, 3 incertains; 39/50 sans lecture binaire | Échantillon conditionné par PJ; pas de performance indépendante; 7/10 extractions rapportées mais détail incohérent |
| 33 annexes (A3 pp. 27–32) | Cas judiciaires, relances, anomalies, OTP, DSN, brouillon | Certaines entrées sont groupes ou incidents; chevauchement avec simulation |
| 13 incidents (A2 pp. 46–53) | Rapport incomplet, escalade, contestation, accord déjà envoyé, oubli, mauvais destinataire, coordination, garantie, rebonds, pièces répétées/manquantes, portail, échéances | Qualitatif; pas de taux d'occurrence exhaustif |

## 6. Pipeline proposé

1. Synchroniser Gmail entrant et sortant en lecture seule d'abord; message ID unique, thread ID, historique pertinent. Import initial 30 jours + non lus pertinents, plus anciens messages seulement pour contexte. Ne pas importer en masse toute la boîte.
2. Parser MIME, distinguer dernier texte des citations; écarter logos, bloquer secrets/OTP dans chaque source de contexte. Règles candidates fiables avant IA.
3. Construire contexte minimal, utiliser métadonnées PJ puis texte PDF/Excel local si nécessaire, OCR conditionnel après validation. Ne pas suivre les liens externes ou transmettre les binaires.
4. Modèle local ou cloud autorisé via adaptateur commun, sortie JSON validée. Priorité basée sur preuve actuelle; revue indépendante; aucun accès outils au modèle. Valeurs inconnues null.
5. Persister analyse versionnée, preuve, corrections, jobs durables; UI filtrée. Activer seulement après shadow mode les labels MailFlow, jamais les autres.

## 7. Infrastructure observée (S1 et S2)

Ubuntu 24.04.5 LTS, Xeon Gold 6142 (16 cœurs/32 threads), 62 GiB RAM utilisables, 37 GiB disponibles au relevé, NVMe ~1 TB (375 GiB disponibles), HDD ~2 TB (799 GiB disponibles), RTX 4060 Ti 16 GB (151 MiB utilisés lors du relevé), Ollama installé sans modèle chargé à cet instant. 55 conteneurs actifs incluant Wexia, RMA, MCMA, Supabase et RustDesk. Services locaux Wexia AI/YOLO. Quatre conteneurs Wexia signalés unhealthy. Mesures du soir non représentatives des pics. Tailscale/SSH établis; ports 18080 et 18480 candidats libres au relevé uniquement.

Proposition : développement sur PC personnel avec fixtures; déploiement Compose isolé, PostgreSQL propre, worker persistant, reverse proxy seul accessible. Ne pas modifier Docker global, réseaux/DB Wexia, services existants, GPU ou configurations hôte sans coordination. Pas de `docker system prune`. Local-first à évaluer (Qwen2.5 7B/14B, Mistral Nemo, Llama3.1 8B déjà installés), cloud optionnel autorisé; aucun benchmark réel réalisé. Les limites CPU/RAM, fenêtres GPU, port/TLS, backups et politique Tailscale restent à valider.

## 8. Critères de succès proposés

Rappel P1 ≥98%, macro-F1 multi-label ≥85%, zéro modification non autorisée et zéro fuite de secrets dans payloads/logs, reprise après panne, corrections manuelles conservées, revue exploitable. Les cibles sont provisoires et non prouvées; taille suffisante de P1 nécessaire. Rapport A3 recommande <60 s et 5–10 jours ouvrés shadow mode; objectif de latence et protocole à convenir. Mesurer temps de tri et recherche avant/après, pas d'économies inventées. [A3 p.24]

## 9. Mise à jour du 30/11/2026 — entretien, Google, Studio

### 9.1 Besoins confirmés par la référente (INT-20261130, EMPLOYEE_CONFIRMED)

- **Difficulté principale :** beaucoup d'e-mails arrivent en même temps. Exemple : un agent envoie un devis, puis des relances quelques minutes plus tard. Il devient difficile de distinguer une nouvelle demande d'une relance.
- **Trois catégories à rendre visibles en priorité :** Devis, Arrêt de valeur, Accord irrévocable.
- **Usage du matin :** ouvrir MailFlow et voir combien de demandes sont à traiter par catégorie (ex. « 20 devis à traiter » — exemple illustratif, non mesuré), puis répartir le travail dans l'application métier existante.
- **Les devis doivent toujours recevoir une attention prioritaire.** Cela ne signifie pas que tout devis est urgent (P1) : voir `priority_rules.json → policy.category_priority_floors`.
- **Fonctions attendues (besoins ; les solutions correspondantes sont des propositions, voir PRD §0) :** classement automatique, organisation par catégorie, priorisation, résumés courts en français, détection des PJ, analyse et résumé des documents quand c'est techniquement possible, compteurs de travail par catégorie, identification des relances répétées.
- **Exclusions confirmées :** attribution de travail dans MailFlow, création/clôture de missions, cycle de vie des missions, approbations financières automatiques, réponses automatiques, CRM, intégration directe avec l'application métier en V1.

**Terminologie à confirmer (Q-30) :** l'application métier est appelée Wexia dans le projet ; « Workday » a été mentionné pendant l'entretien. Même produit ou deux produits : non déterminé.

**Rattachement taxonomique (proposé, Q-27) :** Devis → `CAT_DEVIS` ; Arrêt de valeur → `CAT_REFORME_ECONOMIQUE / SUB_ARRET_VALEURS` ; Accord irrévocable → `CAT_FORFAIT_QUITTANCE / SUB_LETTRE_IRREVOCABLE_EPAVE`. Aucun nouvel ID créé. Voir `taxonomy.json → employee_focus_views`.

### 9.2 Environnement Google (GWS-20261130)

Workspace Business Standard, domaine `expertiseshoul.net`, 13 licences, Studio accessible. Projet Cloud `mailflow-expertise-shoul` avec Gmail API, audience OAuth Internal, scope `gmail.readonly`. Pas de client OAuth, pas de facturation Cloud, pas de Vertex AI. Statut de paiement Workspace à vérifier. Détails : [GOOGLE_ECOSYSTEM_AUDIT_20261130.md](GOOGLE_ECOSYSTEM_AUDIT_20261130.md).

### 9.3 Orientation technique révisée

- Aucune inférence sur le GPU partagé ni sur l'Ollama de Wexia en V1 (ADR-001). Remplace la proposition « local-first » du §7.
- IA cloud-primaire Google **proposée, non décidée** (ADR-002, révisé 4.2) ; trois candidats : Workspace Studio, Vertex AI direct, hybride (ADR-003 à ADR-005).
- Principe proposé, non validé par un benchmark : le modèle extrait des faits ; Python décide la priorité (ADR-006, révisé 4.2).
- Gmail en lecture seule en V1 ; libellés reportés (ADR-007). Remplace la proposition d'écriture du §6 point 5 pour V1.
- MailFlow synchronise Gmail lui-même ; Studio n'est jamais la seule source de visibilité (ADR-010).

### 9.4 Critères de succès (amende §8)

Les cibles « rappel P1 ≥ 98 % / macro-F1 ≥ 85 % » ne sont pas démontrables avec 300–500 labels. Proposition : porte A (lecture seule) et porte B (écritures), voir [BENCHMARK_PLAN_PHASE_4_5.md](BENCHMARK_PLAN_PHASE_4_5.md). Succès produit = moins d'e-mails importants manqués et un âge des P1 plus court, pas un score de modèle.
