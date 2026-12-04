# GreenMove 360

Projet de synthèse Architecture des SI : moderniser le SI d'un loueur de véhicules électriques, vélos et trottinettes. Le prototype porte sur la **réservation** (API Flask + Streamlit + PostgreSQL, conteneurisés avec Docker Compose).

## Équipe

| Membre | Rôle |
|---|---|
| Lorenzo | Architecte entreprise + interface Streamlit |
| Diogo | Architecte applicatif (API) |
| Amine | Architecte data (BDD, MDM, tests) |
| Alpha | Architecte cloud (Docker, sécurité, migration) |

👉 **Qui fait quoi : voir [TASKS.md](TASKS.md).**

## Arborescence

```
greenmove/
  compose.yaml      # stack Docker (Alpha)
  init.sql          # schéma + données de test (Amine)
  api/              # API Flask (Diogo)
  ui/               # interface Streamlit (Lorenzo)
  tests/            # tests T01–T10 (Amine)
  docs/             # dossier : audit, urbanisation, cible, API, data, cloud, recette
  docs/adr/         # décisions d'architecture
```

## Démarrage

> À compléter quand `compose.yaml` sera mergé.

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

- API : http://localhost:5000
- Interface : http://localhost:8501

## Workflow Git

- On ne pousse jamais directement sur `main`.
- Une branche par tâche : `feat/<prenom>-<sujet>`, `docs/<prenom>-<sujet>`, `fix/<prenom>-<sujet>`.
- PR avec description + 1 review avant merge (voir le tableau des reviews dans [TASKS.md](TASKS.md)).
- Commits : `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `chore: ...`.
