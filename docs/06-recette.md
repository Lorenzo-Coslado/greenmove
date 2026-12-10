# Recette du prototype : tests T01 à T10

> Recette intégrée du 10 décembre 2026 sur le code `d20db68`, dans un clone propre. [Sortie pytest](img/recette-pytest.txt) · [Capture du journal](img/recette-pytest.png).

## Environnement et préconditions

| Élément | Valeur |
|---|---|
| Date d'exécution | 10 décembre 2026 |
| Commit testé | `d20db68` |
| Stack | `docker compose up --build -d` : `db` (postgres:16), `api` (port 5000), `ui` (port 8501) |
| Base | Initialisée par `init.sql` : 5 clients, 5 véhicules, 3 réservations. La recette utilise un nouveau projet Compose avec son propre volume. |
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
| T01 | Base initiale | `GET /api/clients` | 200, les 5 clients initiaux | 200, cinq clients initiaux présents | Réussi | [Journal](img/recette-pytest.txt) |
| T02 | Client `paul.martin@example.com` existe | `POST /api/clients` avec `" Paul.MARTIN@example.com "` | 409 | 409 | Réussi | [Journal](img/recette-pytest.txt) |
| T03 | — | `POST /api/reservations` `debut=2027-01-12`, `fin=2027-01-10` | 400 | 400 | Réussi | [Journal](img/recette-pytest.txt) |
| T04 | Client 999999 inexistant | `POST /api/reservations` `client_id=999999` | 404 | 404 | Réussi | [Journal](img/recette-pytest.txt) |
| T05 | Réservation 1 : véhicule 1 du 10 au 12/01/2027 | `POST /api/reservations` véhicule 1, 2027-01-10 → 2027-01-12 | 409 | 409 | Réussi | [Journal](img/recette-pytest.txt) |
| T06 | Véhicule 4 en service et libre | `POST /api/reservations` `{"client_id":1,"vehicule_id":4,"debut":"2027-01-10","fin":"2027-01-12"}` | 201, statut `active` | 201, active | Réussi | [Journal](img/recette-pytest.txt) |
| T07 | Réservation T06 créée | `DELETE /api/reservations/{id T06}` | 204, statut `annulee` dans l'historique | 204, historique annulé | Réussi | [Journal](img/recette-pytest.txt) |
| T08 | T06 annulée | Même requête que T06 | 201, nouvel identifiant | 201, nouvel identifiant | Réussi | [Journal](img/recette-pytest.txt) |
| T09 | Réservation T08 présente | `docker compose down` puis `docker compose up -d`, puis `GET /api/reservations` | Données conservées (volume `postgres_data`) | Historique identique octet par octet | Réussi | [Avant](img/t09-avant.json) / [après](img/t09-apres.json) |
| T10 | Véhicule 5 libre sur la période | Deux `POST` identiques lancés en même temps (2 threads) | Un 201 et un 409, une seule réservation active | 201 + 409, une seule active | Réussi | [Journal](img/recette-pytest.txt) |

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
| Disponibilités du 10 au 12/01/2027 | Véhicules 1 (réservé) et 3 (maintenance) absents | Réussi |
| Disponibilités du 12 au 13/01/2027 | Véhicule 1 présent (fin exclusive) | Réussi |
| Période absente, mal formée, inexistante (30/02) ou vide | 400 | Réussi |
| Réserver le véhicule 3 (maintenance) | 409 | Réussi |
| 5 demandes simultanées, répétées 5 fois | Chaque fois un 201 et quatre 409, jamais de 500 | Réussi |
| Véhicule ou réservation inconnus | 404 | Réussi |
| `tests/check_contraintes.sql` | Toutes les lignes `OK`, base inchangée (ROLLBACK) | Réussi |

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

## Exécution sur le clone de recette

Le clone local de la branche d’intégration a été créé par `git clone --local --single-branch --branch integration/greenmove-20261210`. Après `cp .env.example .env`, les seuls réglages ajoutés étaient `API_PORT=15000` et `UI_PORT=18501`. Le port 5000 était occupé par macOS.

```bash
docker compose -p gmrecette20261210 up --build -d
docker compose -p gmrecette20261210 ps
curl -fsS http://localhost:18501/_stcore/health
docker compose -p gmrecette20261210 exec -T db psql -v ON_ERROR_STOP=1 -U greenmove -d greenmove < tests/check_contraintes.sql
BASE_URL=http://localhost:15000 .venv/bin/python -m pytest -v tests/ ui/ | tee recette-pytest.txt
```

Trois services démarrés, PostgreSQL sain, Streamlit répond `ok`. Les 13 contrôles SQL passent et la transaction se termine par ROLLBACK. Les 20 tests HTTP utilisent Flask et PostgreSQL. Les 5 tests unitaires de parcours Streamlit utilisent la simulation prévue par leur fixture.

Dans Chrome, sur le port 18501, création de Camille Recette (client 10), recherche du 11 au 13 décembre 2026, création puis annulation de la réservation 39. L’API et la requête SQL de contrôle retrouvent le véhicule 1 et le statut `annulee`.

[Disponibilités](img/01-disponibilites.png) · [Confirmation](img/02-reservation.png) · [Annulation](img/03-annulation.png)

Pour T09, les commandes de la procédure ci-dessus ont utilisé le port 15000 et le projet `-p gmrecette20261210`. Le second GET a utilisé `curl --retry 15 --retry-all-errors --retry-delay 1` pendant le démarrage de Flask. `cmp avant.json apres.json` a retourné 0. SHA-256 commun : `f3eadaaea22ac647e2a9fb8efd4ef99217af41174f70648c670ce35c969530fe`. Le dernier `docker compose -p gmrecette20261210 down` a arrêté les services de recette et conservé le volume.
