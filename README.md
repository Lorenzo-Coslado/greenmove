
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
  .env.example      # variables d'environnement
  init.sql          # schéma + données de test (Amine)
  api/              # API Flask (Diogo)
    Dockerfile      # conteneurisation API (Alpha)
  ui/               # interface Streamlit (Lorenzo)
    Dockerfile      # conteneurisation UI (Alpha)
  tests/            # tests T01–T10 (Amine)
  docs/             # audit, urbanisation, cible, API, data, cloud, recette
  docs/adr/         # décisions d'architecture
```

## Démarrage

### Prérequis

- Docker
- Docker Compose v2

### Configuration

Copier le fichier `.env.example` vers `.env`.

Sous Linux :

```bash
cp .env.example .env
```

Sous Windows (PowerShell) :

```powershell
Copy-Item .env.example .env
```

Adapter les variables d'environnement si nécessaire.

Ne jamais versionner le fichier `.env`.

### Lancement des services

```bash
docker compose up --build -d
docker compose ps
```

### Accès aux applications

- API Flask : http://localhost:5000
- Interface Streamlit : http://localhost:8501
- PostgreSQL : accessible uniquement via le réseau Docker backend.

### Consultation des logs

Afficher les logs de tous les services :

```bash
docker compose logs -f
```

Afficher les logs d'un service spécifique :

```bash
docker compose logs -f api
docker compose logs -f ui
docker compose logs -f db
```

### Arrêt des services

```bash
docker compose down
```

Les données PostgreSQL sont conservées dans le volume persistant `postgres_data`, même après l'arrêt et la suppression des conteneurs.

### Architecture Docker

| Service | Technologie | Port | Réseau |
|---|---|---|---|
| ui | Streamlit | 8501 | frontend |
| api | Flask | 5000 | frontend, backend |
| db | PostgreSQL 16 | 5432 (interne) | backend |

L'architecture repose sur deux réseaux Docker :

- `frontend` : communication entre l'interface Streamlit et l'API Flask.
- `backend` : communication entre l'API Flask et PostgreSQL.

Le service API attend que PostgreSQL soit opérationnel grâce au healthcheck configuré dans Docker Compose.

Le port PostgreSQL n'est pas exposé sur la machine hôte.

Les données sont stockées dans le volume Docker `postgres_data`.

## Workflow Git

- On ne pousse jamais directement sur `main`.
- Une branche par tâche : `feat/<prenom>-<sujet>`, `docs/<prenom>-<sujet>`, `fix/<prenom>-<sujet>`.
- PR avec description + 1 review avant merge (voir le tableau des reviews dans [TASKS.md](TASKS.md)).
- Commits : `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `chore: ...`.
