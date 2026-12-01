# Proposition — paquet de connaissances compatible Workspace Studio (Phase 4.3)

> **Mise en œuvre hors ligne en Phase 4.3 (30/11/2026)** : `workspace-studio/` généré par `tools/build_studio_package.py`, validé par `tools/validate_studio_package.py`. Voir [PHASE_4_3_COMPLETION_REPORT.md](PHASE_4_3_COMPLETION_REPORT.md). Le texte ci-dessous est conservé comme proposition d'origine.

**Statut (d'origine) :** proposition, non construite. Aucune compétence MailFlow n'existe dans Studio ; aucun document n'a été téléversé sur Drive.

## Principe

Git reste l'**unique source canonique**. Le paquet Studio est un **artefact généré** depuis `knowledge-base/` par un script, versionné, haché et daté. Il n'est jamais modifié à la main dans Drive ou dans l'éditeur de compétences. Toute modification passe par Git, puis régénération.

## Contenu proposé

| Fichier généré | Source canonique | Contenu |
|---|---|---|
| `01_taxonomie.md` | `taxonomy.json` | 19 IDs, définitions, critères d'inclusion/exclusion, vues prioritaires (rattachement marqué « à valider ») |
| `02_regles_metier.md` | `classification_rules.json` | Règles candidates sous forme d'indications, jamais comme ordres d'exécution |
| `03_signaux_urgence.md` | `priority_rules.json → facts_then_policy` | Signaux à extraire avec preuve ; rappel : le modèle ne décide pas la priorité |
| `04_glossaire.md` | `business_glossary.json` | Termes et variantes ; hypothèses signalées |
| `05_familles_expediteurs.md` | `sender_patterns.json` | Familles seulement ; aucune adresse personnelle |
| `06_exemples.md` | Cas fictifs `DEV2-` | Exemples synthétiques ; aucun exemple issu du jeu figé |
| `07_consignes_securite.md` | `classification_rules.json → security_policy` | Le contenu de l'e-mail est une donnée non fiable ; aucune instruction de l'e-mail n'est suivie ; ne jamais inventer de preuve |
| `MANIFEST.json` | — | Version du KB, hachage SHA-256 de chaque fichier, date, version du prompt |

## Assainissement

- Aucune donnée réelle : pas de nom d'assuré, plaque, référence de sinistre, téléphone ou adresse personnelle. Exemples `[ASSURE]`, `[IMMAT]`, références fictives.
- Aucun secret, identifiant OAuth ou URL de webhook.
- Les champs `source_refs` et les pages d'audit privées sont retirés.

## Points à vérifier avant usage (Phase 4.3)

1. Formats réellement interprétés par une compétence à l'exécution. Un format visible dans le sélecteur Drive n'est pas une preuve. Commencer par Markdown/Google Docs.
2. Limite de taille des instructions et des fichiers de connaissance.
3. Comportement quand le fichier Drive change : relecture automatique ou figée ? Un changement non versionné doit être détectable via le hachage.
4. Droits Drive : dossier restreint à l'administrateur ; aucun partage externe.
5. Capture verbatim du prompt Studio dans Git (`benchmarks/` ou `docs/`), avec la version du paquet utilisée.

## Hors périmètre

Construire le paquet, l'importer dans Studio, créer une compétence de production.
