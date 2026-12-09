# Recette du prototype : tests T01 à T10

> **Statut : trame.** Les colonnes « Résultat réel », « Statut » et « Preuve » seront remplies à l'exécution sur la stack complète, une fois l'API mergée.

## Environnement et préconditions

| Élément | Valeur |
|---|---|
| Date d'exécution | _à compléter_ |
| Commit testé | _à compléter (`git rev-parse --short HEAD`)_ |
| Stack | `docker compose up --build -d` : `db` (postgres:16), `api` (port 5000), `ui` (port 8501) |
| Base | Initialisée par `init.sql` : 5 clients, 5 véhicules, 3 réservations. Pour repartir d'une base neuve : `docker compose down -v` |
| Outils | `pytest` + `requests` (`tests/test_api.py`), `curl.exe` sous PowerShell, Postman |

Commandes de recette :

```bash
pip install -r tests/requirements.txt
pytest -v tests/ | tee docs/img/recette-pytest.txt
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < tests/check_contraintes.sql
```

## Résultats

| Test | Préconditions | Requête | Attendu | Résultat réel | Statut | Preuve |
|---|---|---|---|---|---|---|
| T01 | Base initiale | `GET /api/clients` | 200, les 5 clients initiaux | | | |
| T02 | Client `paul.martin@example.com` existe | `POST /api/clients` avec `" Paul.MARTIN@example.com "` | 409 | | | |
| T03 | — | `POST /api/reservations` `debut=2027-01-12`, `fin=2027-01-10` | 400 | | | |
| T04 | Client 999999 inexistant | `POST /api/reservations` `client_id=999999` | 404 | | | |
| T05 | Réservation 1 : véhicule 1 du 10 au 12/01/2027 | `POST /api/reservations` véhicule 1, 2027-01-10 → 2027-01-12 | 409 | | | |
| T06 | Véhicule 4 en service et libre | `POST /api/reservations` `{"client_id":1,"vehicule_id":4,"debut":"2027-01-10","fin":"2027-01-12"}` | 201, statut `active` | | | |
| T07 | Réservation T06 créée | `DELETE /api/reservations/{id T06}` | 204, statut `annulee` dans l'historique | | | |
| T08 | T06 annulée | Même requête que T06 | 201, nouvel identifiant | | | |
| T09 | Réservation T08 présente | `docker compose down` puis `docker compose up -d`, puis `GET /api/reservations` | Données conservées (volume `postgres_data`) | | | |
| T10 | Véhicule 5 libre sur la période | Deux `POST` identiques lancés en même temps (2 threads) | Un 201 et un 409, une seule réservation active | | | |

### Procédure T09 (persistance)

```bash
curl http://localhost:5000/api/reservations > avant.json
docker compose down          # sans -v : le volume est conservé
docker compose up -d
curl http://localhost:5000/api/reservations > apres.json
diff avant.json apres.json   # aucune différence attendue
```

### Contrôles complémentaires

| Contrôle | Attendu | Résultat |
|---|---|---|
| Disponibilités du 10 au 12/01/2027 | Véhicules 1 (réservé) et 3 (maintenance) absents | |
| Disponibilités du 12 au 13/01/2027 | Véhicule 1 présent (fin exclusive) | |
| Période absente, mal formée, inexistante (30/02) ou vide | 400 | |
| Réserver le véhicule 3 (maintenance) | 409 | |
| 5 demandes simultanées, répétées 5 fois | Chaque fois un 201 et quatre 409, jamais de 500 | |
| Véhicule ou réservation inconnus | 404 | |
| `tests/check_contraintes.sql` | Toutes les lignes `OK`, base inchangée (ROLLBACK) | |

## Pré-recette de la couche data (09/12/2026)

Avant que l'API soit mergée, le schéma et les tests ont été vérifiés sur PostgreSQL 16 (image `postgres:16`, Docker 29 sous WSL2). Les tests HTTP tournaient contre une API Flask jetable, écrite d'après le [contrat L4](04-api.md) et non versionnée. Cette pré-recette valide les données et les tests, pas l'API du projet.

| Vérification | Résultat |
|---|---|
| `init.sql` exécuté par `docker-entrypoint-initdb.d` | OK, aucune erreur ; 5 clients, 5 véhicules, 3 réservations, MASTER-001 |
| `tests/check_contraintes.sql` | 13/13 contrôles OK, base inchangée après ROLLBACK |
| Deux sessions `psql` concurrentes sur le même créneau | Une validée, l'autre refusée par `reservation_sans_chevauchement` |
| Réactivation d'une réservation annulée | Refusée par le trigger |
| `pytest tests/` sur une base neuve | 20/20 OK |
| `pytest tests/` rejoué 30 fois sur la même base | 30/30 OK : les tests sont rejouables |

## Écarts constatés

| Test | Comportement observé | Cause | Correction |
|---|---|---|---|
| T10 (pré-recette) | Avec 5 requêtes simultanées, certaines réponses étaient des 500 au lieu de 409 | Interblocage PostgreSQL (`40P01`) entre insertions concurrentes sous contrainte d'exclusion | Verrouiller le véhicule (`SELECT … FOR UPDATE`) au début de la transaction de réservation (voir [L5 §4](05-data.md#4-règles-métier-et-leur-garantie)). Test de charge `test_t10_charge_cinq_demandes_simultanees` ajouté. |

_À compléter lors de la recette officielle sur l'API du projet._
