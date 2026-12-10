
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

Si le port 5000 ou 8501 est occupé, ajouter par exemple `API_PORT=15000` ou `UI_PORT=18501` dans `.env`. Adapter les URL utilisées depuis l’hôte et la variable `BASE_URL` pour la recette. Les services communiquent entre eux sur leurs ports internes.

Ne jamais versionner le fichier `.env`.

### Lancement des services

```bash
docker compose up --build -d
docker compose ps
```

### Accès aux applications

- API Flask : http://localhost:5000/api/clients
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

## Lancer l'interface sans Docker (développement)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r ui/requirements.txt -r ui/requirements-dev.txt
streamlit run ui/app.py          # sans API_URL : mode simulation (données fictives en mémoire)
API_URL=http://localhost:5000 streamlit run ui/app.py   # avec la vraie API
pytest ui/                       # tests du parcours de l'interface
```

## Documentation

| Livrable | Document | Auteur |
|---|---|---|
| L1 | [Audit du SI existant](docs/01-audit.md) | Lorenzo |
| L2 | [Urbanisation et cartographies](docs/02-urbanisation.md) | Lorenzo |
| L3 | [Architecture cible](docs/03-architecture-cible.md) | Alpha |
| L4 | [Catalogue API](docs/04-api.md) | Diogo |
| L5 | [Référentiels et modèle de données](docs/05-data.md) | Amine |
| L6 | [Recette](docs/06-recette.md) | Amine |
| L7 | [Cloud, sécurité, migration](docs/07-cloud.md) | Alpha |

Les schémas sont écrits en [Mermaid](https://mermaid.js.org/) directement dans les fichiers Markdown : GitHub les affiche sans outil supplémentaire.

## Workflow Git

- On ne pousse jamais directement sur `main`.
- Une branche par tâche : `feat/<prenom>-<sujet>`, `docs/<prenom>-<sujet>`, `fix/<prenom>-<sujet>`.
- PR avec description + 1 review avant merge (voir le tableau des reviews dans [TASKS.md](TASKS.md)).
- Commits : `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `chore: ...`.
