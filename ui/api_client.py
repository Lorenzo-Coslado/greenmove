"""Accès à l'API GreenMove depuis l'interface Streamlit.

Deux implémentations avec la même interface :
- ``HttpApiClient`` appelle la vraie API Flask (``API_URL``) ;
- ``MockApiClient`` simule l'API en mémoire (mêmes règles, mêmes codes HTTP),
  pour développer l'interface avant que l'API soit prête.

Contrat supposé (voir docs/04-api.md) :
- POST /api/clients      {"nom", "prenom", "email", "telephone"}
- POST /api/reservations {"client_id", "vehicule_id", "debut", "fin"}  (dates AAAA-MM-JJ, fin exclusive)
- Erreurs : {"error": "message"} avec 400 / 404 / 409.

Les réponses sont normalisées (``id``, ``client_id``…) pour accepter les variantes
de nommage côté API (``id_client``, ``id_vehicule``…).
"""

from __future__ import annotations

import os
from datetime import date

import requests


class ApiError(Exception):
    """Erreur renvoyée par l'API (ou réseau), avec le code HTTP."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


# --- Normalisation des réponses -------------------------------------------

def _first(d: dict, *keys, default=None):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def _norm_client(d: dict) -> dict:
    return {
        "id": _first(d, "id", "id_client", "client_id"),
        "nom": _first(d, "nom", default=""),
        "prenom": _first(d, "prenom", default=""),
        "email": _first(d, "email", default=""),
        "telephone": _first(d, "telephone", default=""),
    }


def _norm_vehicule(d: dict) -> dict:
    return {
        "id": _first(d, "id", "id_vehicule", "vehicule_id"),
        "immatriculation": _first(d, "immatriculation", default=""),
        "type": _first(d, "type", default=""),
        "statut": _first(d, "statut", default=""),
        "tarif": _first(d, "tarif", default=0),
    }


def _norm_reservation(d: dict) -> dict:
    return {
        "id": _first(d, "id", "id_reservation", "reservation_id"),
        "client_id": _first(d, "client_id", "id_client"),
        "vehicule_id": _first(d, "vehicule_id", "id_vehicule"),
        "debut": str(_first(d, "debut", default=""))[:10],
        "fin": str(_first(d, "fin", default=""))[:10],
        "statut": _first(d, "statut", default=""),
    }


# --- Client HTTP ----------------------------------------------------------

class HttpApiClient:
    mode = "API"

    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _call(self, method: str, path: str, **kwargs):
        try:
            r = requests.request(method, f"{self.base_url}{path}", timeout=self.timeout, **kwargs)
        except requests.RequestException as exc:
            raise ApiError(503, f"API injoignable ({self.base_url}) : {exc}") from exc
        if r.status_code >= 400:
            try:
                message = r.json().get("error") or r.text
            except ValueError:
                message = r.text or r.reason
            raise ApiError(r.status_code, message)
        if r.status_code == 204 or not r.content:
            return None
        return r.json()

    def list_clients(self) -> list[dict]:
        return [_norm_client(c) for c in self._call("GET", "/api/clients")]

    def create_client(self, nom: str, prenom: str, email: str, telephone: str) -> dict:
        body = {"nom": nom, "prenom": prenom, "email": email, "telephone": telephone}
        return _norm_client(self._call("POST", "/api/clients", json=body))

    def list_vehicules(self) -> list[dict]:
        return [_norm_vehicule(v) for v in self._call("GET", "/api/vehicules")]

    def vehicules_disponibles(self, debut: date, fin: date) -> list[dict]:
        params = {"debut": debut.isoformat(), "fin": fin.isoformat()}
        return [_norm_vehicule(v) for v in self._call("GET", "/api/vehicules/disponibles", params=params)]

    def list_reservations(self) -> list[dict]:
        return [_norm_reservation(r) for r in self._call("GET", "/api/reservations")]

    def create_reservation(self, client_id: int, vehicule_id: int, debut: date, fin: date) -> dict:
        body = {
            "client_id": client_id,
            "vehicule_id": vehicule_id,
            "debut": debut.isoformat(),
            "fin": fin.isoformat(),
        }
        return _norm_reservation(self._call("POST", "/api/reservations", json=body))

    def cancel_reservation(self, reservation_id: int) -> None:
        self._call("DELETE", f"/api/reservations/{reservation_id}")


# --- Client simulé (mêmes règles que l'API attendue) ----------------------

class MockApiClient:
    """API simulée en mémoire. Données fictives."""

    mode = "Simulation"

    def __init__(self):
        self.clients = [
            {"id": 1, "nom": "Martin", "prenom": "Paul", "email": "paul.martin@example.com", "telephone": "0600000001"},
            {"id": 2, "nom": "Durand", "prenom": "Léa", "email": "lea.durand@example.com", "telephone": "0600000002"},
            {"id": 3, "nom": "Bernard", "prenom": "Hugo", "email": "hugo.bernard@example.com", "telephone": "0600000003"},
            {"id": 4, "nom": "Petit", "prenom": "Emma", "email": "emma.petit@example.com", "telephone": "0600000004"},
            {"id": 5, "nom": "Moreau", "prenom": "Nina", "email": "nina.moreau@example.com", "telephone": "0600000005"},
        ]
        self.vehicules = [
            {"id": 1, "immatriculation": "GM-001-EV", "type": "voiture", "statut": "en_service", "tarif": 45.0},
            {"id": 2, "immatriculation": "GM-002-EV", "type": "voiture", "statut": "en_service", "tarif": 50.0},
            {"id": 3, "immatriculation": "GM-003-VE", "type": "velo", "statut": "maintenance", "tarif": 15.0},
            {"id": 4, "immatriculation": "GM-004-VE", "type": "velo", "statut": "en_service", "tarif": 12.0},
            {"id": 5, "immatriculation": "GM-005-TR", "type": "trottinette", "statut": "en_service", "tarif": 8.0},
        ]
        self.reservations = [
            {"id": 1, "client_id": 1, "vehicule_id": 1, "debut": "2027-01-10", "fin": "2027-01-12", "statut": "active"},
            {"id": 2, "client_id": 2, "vehicule_id": 2, "debut": "2027-01-15", "fin": "2027-01-18", "statut": "active"},
            {"id": 3, "client_id": 3, "vehicule_id": 5, "debut": "2027-02-01", "fin": "2027-02-03", "statut": "active"},
        ]

    @staticmethod
    def _check_periode(debut: date, fin: date) -> None:
        if fin <= debut:
            raise ApiError(400, "La date de fin doit être strictement après la date de début.")

    def _overlaps(self, vehicule_id: int, debut: date, fin: date) -> bool:
        d, f = debut.isoformat(), fin.isoformat()
        return any(
            r["vehicule_id"] == vehicule_id and r["statut"] == "active" and r["debut"] < f and d < r["fin"]
            for r in self.reservations
        )

    def list_clients(self) -> list[dict]:
        return [dict(c) for c in self.clients]

    def create_client(self, nom: str, prenom: str, email: str, telephone: str) -> dict:
        email = (email or "").strip().lower()
        if not nom.strip() or not prenom.strip() or "@" not in email:
            raise ApiError(400, "Nom, prénom et email valide obligatoires.")
        if any(c["email"] == email for c in self.clients):
            raise ApiError(409, "Un client existe déjà avec cet email.")
        client = {"id": max(c["id"] for c in self.clients) + 1, "nom": nom.strip(),
                  "prenom": prenom.strip(), "email": email, "telephone": telephone.strip()}
        self.clients.append(client)
        return dict(client)

    def list_vehicules(self) -> list[dict]:
        return [dict(v) for v in self.vehicules]

    def vehicules_disponibles(self, debut: date, fin: date) -> list[dict]:
        self._check_periode(debut, fin)
        return [dict(v) for v in self.vehicules
                if v["statut"] == "en_service" and not self._overlaps(v["id"], debut, fin)]

    def list_reservations(self) -> list[dict]:
        return [dict(r) for r in self.reservations]

    def create_reservation(self, client_id: int, vehicule_id: int, debut: date, fin: date) -> dict:
        self._check_periode(debut, fin)
        if not any(c["id"] == client_id for c in self.clients):
            raise ApiError(404, "Client inconnu.")
        vehicule = next((v for v in self.vehicules if v["id"] == vehicule_id), None)
        if vehicule is None:
            raise ApiError(404, "Véhicule inconnu.")
        if vehicule["statut"] != "en_service":
            raise ApiError(409, "Véhicule hors service.")
        if self._overlaps(vehicule_id, debut, fin):
            raise ApiError(409, "Véhicule déjà réservé sur cette période.")
        resa = {"id": max((r["id"] for r in self.reservations), default=0) + 1, "client_id": client_id,
                "vehicule_id": vehicule_id, "debut": debut.isoformat(), "fin": fin.isoformat(),
                "statut": "active"}
        self.reservations.append(resa)
        return dict(resa)

    def cancel_reservation(self, reservation_id: int) -> None:
        resa = next((r for r in self.reservations if r["id"] == reservation_id), None)
        if resa is None:
            raise ApiError(404, "Réservation inconnue.")
        resa["statut"] = "annulee"  # annulation logique : on garde l'historique


def make_client():
    """API réelle si API_URL est défini, sinon simulation (ou si MOCK_API=1)."""
    url = os.getenv("API_URL", "").strip()
    if os.getenv("MOCK_API") == "1" or not url:
        return MockApiClient()
    return HttpApiClient(url)
