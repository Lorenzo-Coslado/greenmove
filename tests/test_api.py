"""Recette du prototype GreenMove 360 : tests T01 à T08 et T10 (contrat docs/04-api.md).

T09 (persistance après redémarrage) se vérifie avec docker compose : voir docs/06-recette.md.

Lancer, stack démarrée sur une base fraîchement initialisée :
    pip install -r tests/requirements.txt
    pytest -v tests/
URL de l'API : variable BASE_URL (défaut http://localhost:5000).

Les tests T06 -> T07 -> T08 s'enchaînent dans l'ordre du fichier. Ils restent
rejouables : la fixture de module annule au début et à la fin toute réservation
active du véhicule 4 sur la période de test.
"""

from __future__ import annotations

import os
import random
import threading
from datetime import date, timedelta

import pytest
import requests

BASE_URL = os.getenv("BASE_URL", "http://localhost:5000").rstrip("/")
TIMEOUT = 10

EMAILS_INITIAUX = {
    "paul.martin@example.com",
    "lea.durand@example.com",
    "hugo.bernard@example.com",
    "emma.petit@example.com",
    "nina.moreau@example.com",
}
T06 = {"client_id": 1, "vehicule_id": 4, "debut": "2027-01-10", "fin": "2027-01-12"}

etat: dict = {}  # identifiants partagés entre T06, T07 et T08


def api(method: str, path: str, **kwargs) -> requests.Response:
    return requests.request(method, f"{BASE_URL}{path}", timeout=TIMEOUT, **kwargs)


def assert_erreur(r: requests.Response, code: int) -> None:
    assert r.status_code == code, f"{r.status_code} {r.text}"
    assert isinstance(r.json().get("error"), str), r.text


def annuler_reservations(vehicule_id: int, debut: str, fin: str) -> None:
    for resa in api("GET", "/api/reservations").json():
        if (resa["vehicule_id"] == vehicule_id and resa["statut"] == "active"
                and resa["debut"] < fin and debut < resa["fin"]):
            api("DELETE", f"/api/reservations/{resa['id']}")


@pytest.fixture(scope="module", autouse=True)
def periode_t06_libre():
    try:
        api("GET", "/api/clients")
    except requests.ConnectionError:
        pytest.exit(f"API injoignable sur {BASE_URL} : lancer docker compose up --build -d")
    annuler_reservations(4, T06["debut"], T06["fin"])
    yield
    annuler_reservations(4, T06["debut"], T06["fin"])


def test_t01_lister_clients():
    r = api("GET", "/api/clients")
    assert r.status_code == 200
    clients = r.json()
    assert isinstance(clients, list)
    assert EMAILS_INITIAUX <= {c["email"] for c in clients}
    assert {"id", "nom", "prenom", "email", "telephone"} <= set(clients[0])


def test_t02_email_existant():
    # même email avec casse et espaces différents : le contrôle porte sur l'email normalisé
    r = api("POST", "/api/clients",
            json={"nom": "Martin", "prenom": "Paul", "email": "  Paul.MARTIN@example.com "})
    assert_erreur(r, 409)


def test_t03_fin_avant_debut():
    r = api("POST", "/api/reservations", json={**T06, "debut": "2027-01-12", "fin": "2027-01-10"})
    assert_erreur(r, 400)


def test_t04_client_inconnu():
    r = api("POST", "/api/reservations", json={**T06, "client_id": 999999})
    assert_erreur(r, 404)


def test_t05_vehicule_deja_reserve():
    r = api("POST", "/api/reservations", json={**T06, "vehicule_id": 1})
    assert_erreur(r, 409)


def test_t06_reserver_vehicule_libre():
    r = api("POST", "/api/reservations", json=T06)
    assert r.status_code == 201, r.text
    resa = r.json()
    assert {k: resa[k] for k in T06} == T06
    assert resa["statut"] == "active"
    etat["t06_id"] = resa["id"]


def test_t07_annuler_t06():
    resa_id = etat.get("t06_id") or pytest.skip("T06 n'a pas créé de réservation")
    r = api("DELETE", f"/api/reservations/{resa_id}")
    assert r.status_code == 204, r.text
    assert not r.content
    historique = {x["id"]: x for x in api("GET", "/api/reservations").json()}
    assert historique[resa_id]["statut"] == "annulee"   # annulation logique


def test_t08_recreer_t06():
    ancien_id = etat.get("t06_id") or pytest.skip("T06 n'a pas créé de réservation")
    r = api("POST", "/api/reservations", json=T06)
    assert r.status_code == 201, r.text
    assert r.json()["id"] != ancien_id


def demandes_simultanees(nb: int) -> None:
    """nb POST identiques lancés en même temps : un seul 201, tous les autres 409 (jamais 500)."""
    # période libre et différente à chaque exécution, véhicule 5 (trottinette en service)
    debut = date(2030, 1, 1) + timedelta(days=random.randrange(0, 3000, 5))
    corps = {"client_id": 2, "vehicule_id": 5,
             "debut": debut.isoformat(), "fin": (debut + timedelta(days=2)).isoformat()}
    depart = threading.Barrier(nb)
    reponses: list[requests.Response] = []

    def reserver():
        depart.wait()                      # toutes les requêtes partent ensemble
        reponses.append(api("POST", "/api/reservations", json=corps))

    threads = [threading.Thread(target=reserver) for _ in range(nb)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    try:
        codes = sorted(r.status_code for r in reponses)
        assert codes == [201] + [409] * (nb - 1), [r.text[:200] for r in reponses]
        actives = [x for x in api("GET", "/api/reservations").json()
                   if x["vehicule_id"] == 5 and x["debut"] == corps["debut"] and x["statut"] == "active"]
        assert len(actives) == 1
    finally:
        annuler_reservations(5, corps["debut"], corps["fin"])


def test_t10_deux_demandes_simultanees():
    demandes_simultanees(2)


def test_t10_charge_cinq_demandes_simultanees():
    # rend visible un interblocage (deadlock -> 500) si l'API ne verrouille pas le véhicule
    for _ in range(5):
        demandes_simultanees(5)


# --- Contrôles complémentaires du contrat --------------------------------

def test_disponibles_respecte_fin_exclusive_et_maintenance():
    r = api("GET", "/api/vehicules/disponibles", params={"debut": "2027-01-10", "fin": "2027-01-12"})
    assert r.status_code == 200
    ids = {v["id"] for v in r.json()}
    assert 1 not in ids   # réservé du 10 au 12
    assert 3 not in ids   # en maintenance
    r = api("GET", "/api/vehicules/disponibles", params={"debut": "2027-01-12", "fin": "2027-01-13"})
    assert 1 in {v["id"] for v in r.json()}   # libre dès le 12


@pytest.mark.parametrize("params", [
    {},
    {"debut": "2027-01-10"},
    {"debut": "10/01/2027", "fin": "12/01/2027"},
    {"debut": "2027-02-30", "fin": "2027-03-02"},
    {"debut": "2027-01-12", "fin": "2027-01-12"},
])
def test_disponibles_periode_invalide(params):
    assert_erreur(api("GET", "/api/vehicules/disponibles", params=params), 400)


def test_reserver_vehicule_en_maintenance():
    assert_erreur(api("POST", "/api/reservations", json={**T06, "vehicule_id": 3}), 409)


def test_reserver_vehicule_inconnu():
    assert_erreur(api("POST", "/api/reservations", json={**T06, "vehicule_id": 999999}), 404)


def test_annuler_reservation_inconnue():
    assert_erreur(api("DELETE", "/api/reservations/999999"), 404)


def test_creer_client_invalide():
    assert_erreur(api("POST", "/api/clients", json={"nom": " ", "prenom": "A", "email": "a@b.fr"}), 400)
    assert_erreur(api("POST", "/api/clients", json={"nom": "A", "prenom": "B", "email": "sans-arobase"}), 400)
