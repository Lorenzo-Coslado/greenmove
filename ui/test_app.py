"""Test du parcours de l'interface en mode simulation (sans API).

Lancer : MOCK_API=1 pytest ui/
"""

from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).with_name("app.py"))


@pytest.fixture
def at(monkeypatch):
    monkeypatch.setenv("MOCK_API", "1")
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    return app


def dispo(at):
    return list(at.dataframe[0].value["Immatriculation"]) if at.dataframe else []


def set_periode(at, debut, fin):
    at.date_input[0].set_value(debut)
    at.date_input[1].set_value(fin)
    at.run()


def bouton(at, label, key=None):
    return next(b for b in at.button if b.label == label or (key and b.key == key))


def test_vehicule_reserve_ou_en_maintenance_non_propose(at):
    set_periode(at, date(2027, 1, 10), date(2027, 1, 12))
    assert "GM-001-EV" not in dispo(at)   # déjà réservé (T05)
    assert "GM-003-VE" not in dispo(at)   # en maintenance
    assert "GM-004-VE" in dispo(at)


def test_reserver_annuler_puis_recreer(at):
    set_periode(at, date(2027, 1, 10), date(2027, 1, 12))
    choix = next(s for s in at.selectbox if any("GM-004" in o for o in s.options))
    choix.select_index(next(i for i, o in enumerate(choix.options) if "GM-004" in o))
    next(b for b in at.button if b.label.startswith("Réserver pour")).click().run()
    assert "créée" in at.success[0].value                       # T06
    assert "GM-004-VE" not in dispo(at)

    resa_id = max(r["id"] for r in at.session_state.api.reservations)
    bouton(at, None, key=f"annuler_{resa_id}").click().run()
    assert "annulée" in at.success[0].value                     # T07
    assert "GM-004-VE" in dispo(at)                             # T08 possible à nouveau


def test_periode_invalide_affiche_400(at):
    set_periode(at, date(2027, 1, 12), date(2027, 1, 10))
    assert any("400" in e.value for e in at.error)              # T03


def test_creation_client_email_existant_affiche_409(at):
    at.text_input[0].input("Paul")
    at.text_input[1].input("Martin")
    at.text_input[2].input("PAUL.martin@example.com")
    at.text_input[3].input("0600000001")
    bouton(at, "Créer le client").click().run()
    assert any("409" in e.value for e in at.error)              # T02


def test_creation_client_le_selectionne(at):
    at.text_input[0].input("Ada")
    at.text_input[1].input("Lovelace")
    at.text_input[2].input("ada@example.com")
    at.text_input[3].input("0611111111")
    bouton(at, "Créer le client").click().run()
    assert at.sidebar.selectbox[0].value["email"] == "ada@example.com"
