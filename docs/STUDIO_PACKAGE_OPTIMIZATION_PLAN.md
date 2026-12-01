# Plan d'optimisation du paquet de connaissances Studio (documenté, non construit)

**Statut :** plan proposé le 01/12/2026 (Phase 4.3.1), à la suite de la revue Codex de la Phase 4.3. **Aucune variante n'est construite.** Ces variantes ne seront préparées qu'après la démonstration de la viabilité architecturale de Studio, c'est-à-dire la réussite des étapes 1 et 2 de [PHASE_4_4_INTEGRATION_PLAN.md](PHASE_4_4_INTEGRATION_PLAN.md). Si Studio est rejeté, le même plan s'applique au prompt de l'intégration directe de Gemini.

**Taille actuelle (paquet complet).** Environ 38 100 jetons estimés pour les fichiers candidats au téléversement, selon `MANIFEST.json` : la valeur était de 37 276 avant la Phase 4.3.1, les libellés anonymes et les règles ajoutés l'ont légèrement augmentée. Méthode : `ceil(max(caractères / 4, mots × 1,3))`, estimation heuristique. Les limites réelles de Studio ne sont pas vérifiées.

## Variantes à comparer (Phase 4.5)

| Variante | Contenu | Rôle | Hypothèse à tester |
|---|---|---|---|
| **A — Paquet de référence complet** | Paquet actuel : compétence, fichiers 01 à 07, prompt du workflow, schéma | **Borne haute diagnostique**, seulement si l'ingestion le permet (étape 5) | Toute l'information disponible améliore-t-elle la qualité, ou dilue-t-elle les consignes ? |
| **B — Paquet opérationnel compact** | Compétence et prompt resserrés. Définitions des 19 catégories et 83 sous-catégories réduites à l'essentiel (définition, inclure, exclure, confusions fréquentes). Une seule liste d'identifiants (dans le schéma, pas répétée dans le prompt). Règles réduites aux conditions de reconnaissance. Glossaire limité aux termes utiles à la classification. 6 à 8 exemples choisis pour les cas difficiles | **Candidat préféré** | Qualité proche de A pour une fraction du coût en jetons et une meilleure stabilité |
| **C — Instructions minimales** | Prompt court : tâche, identifiants autorisés et contrat de sortie, sans fichier de connaissance ni exemple | **Témoin expérimental** | Mesure ce que la connaissance métier apporte réellement |

## Règles de construction (quand elles seront autorisées)

- Les trois variantes sont **générées** par `tools/build_studio_package.py` depuis les mêmes sources canoniques ; aucune n'est maintenue à la main.
- Chaque variante a son propre manifeste, ses hachages, son estimation de jetons et passe `tools/validate_studio_package.py`. Aucune ne peut réintroduire de noms confidentiels ni de niveaux de priorité.
- Toutes partagent le **même** contrat de sortie (`OUTPUT_SCHEMA.json`) et les mêmes contrôles après réponse, pour une comparaison équitable.
- Les exemples restent fictifs et distincts du jeu d'évaluation figé. Le jeu figé ne sert qu'une fois, à la fin.

## Mesures de comparaison

- **Qualité.** Rappel et précision par catégorie et par vue (Devis, Arrêts de valeur, Accords irrévocables).
- **Fiabilité de sortie.** Validité du JSON ; preuves introuvables ; contradictions entre champs ; stabilité entre répétitions.
- **Coût.** Jetons d'entrée et de sortie, latence.

Règle de choix : la variante la plus simple et la moins coûteuse qui reste dans les marges de qualité définies par [BENCHMARK_PLAN_PHASE_4_5.md](BENCHMARK_PLAN_PHASE_4_5.md).
