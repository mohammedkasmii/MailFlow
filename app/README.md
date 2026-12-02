# MailFlow — M1 : boîte de réception fictive

Tranche verticale complète, **données fictives et IA simulée uniquement** :
1. Ingestion d'e-mails fictifs.
2. Stockage PostgreSQL.
3. Analyse par jobs durables : fournisseur simulé, puis validateur et assembleur V1 réels (`benchmarks/src/mailflow_benchmark/v1_contract.py`, inchangé).
4. API de la boîte de réception.
5. Interface React en français.

## Démarrer (Windows, Docker Desktop lancé)

```powershell
cd C:\Users\hp\Desktop\MailFlow\app
docker compose up -d --build
```

Ouvrir **http://127.0.0.1:18080**.

| Action | Commande |
|---|---|
| Arrêter | `docker compose stop` |
| Repartir de zéro (supprime uniquement les données de ce projet) | `docker compose down -v` puis `docker compose up -d` |

**Au démarrage**, le service `init` est le seul processus d'initialisation :
1. il applique les migrations Alembic ;
2. il charge les 18 e-mails fictifs de `fixtures/emails.json` ; un nouveau lancement ne crée aucun doublon ;
3. le `worker` classe ensuite chaque e-mail par la file de jobs PostgreSQL.

## Isolation

- Le projet Compose `mailflow-dev` a son propre réseau et son propre volume.
- `api`, `worker` et `init` sont sur un réseau interne sans accès à Internet.
- Ports exposés uniquement sur `127.0.0.1` : `18080` pour l'interface, `15432` pour PostgreSQL (tests).
- Aucun GPU, aucun lien avec Wexia ni avec Ollama.
- Aucun accès Gmail et aucun appel Gemini : seul le fournisseur `mock` est autorisé par la configuration.
- L'authentification de développement (« Opérateur (dev) ») est refusée en dehors de `MAILFLOW_ENV=development`.

## Tests

```powershell
cd C:\Users\hp\Desktop\MailFlow\app
docker compose up -d db                                         # base de test « mailflow_test »
cd backend;  uv run pytest -q                                   # tests d'intégration PostgreSQL
cd ..\frontend; npm ci; npm run typecheck; npm run build
cd ..\..;    uv run --no-project python -X utf8 app/scripts/smoke_e2e.py   # pile démarrée
```

## Terminologie provisoire

Les états de tri sont « À traiter », « Reporté » et « Trié ». « Trié » remplace provisoirement « Traité ». Ces libellés sont à valider par l'équipe (Q-31).

## Hors périmètre M1

- Authentification Google.
- Synchronisation Gmail.
- IA réelle.
- Analyse du contenu des pièces jointes.
- Déploiement.
