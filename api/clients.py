import re

from flask import Blueprint, abort, request

from .db import cursor

clients = Blueprint("clients", __name__, url_prefix="/api/clients")
FIELDS = "id, nom, prenom, email, telephone"


@clients.get("")
def list_clients():
    with cursor() as cur:
        cur.execute(f"SELECT {FIELDS} FROM client ORDER BY id")
        return cur.fetchall()


@clients.post("")
def create_client():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Un objet JSON est attendu.")

    values = {}
    for key in ("nom", "prenom", "email", "telephone"):
        value = body.get(key, "" if key == "telephone" else None)
        if not isinstance(value, str) or "\x00" in value:
            abort(400, f"Champ invalide : {key}.")
        values[key] = value.strip()
    if not values["nom"] or not values["prenom"]:
        abort(400, "Nom et prénom obligatoires.")
    values["email"] = values["email"].lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+", values["email"]):
        abort(400, "Adresse email invalide.")

    for key, limit in {"nom": 100, "prenom": 100, "email": 255, "telephone": 20}.items():
        if len(values[key]) > limit:
            abort(400, f"Le champ {key} dépasse {limit} caractères.")

    with cursor() as cur:
        cur.execute(
            f"""INSERT INTO client (nom, prenom, email, telephone)
                VALUES (%(nom)s, %(prenom)s, %(email)s, %(telephone)s)
                ON CONFLICT (email) DO NOTHING RETURNING {FIELDS}""",
            values,
        )
        client = cur.fetchone()
    if client is None:
        abort(409, "Un client existe déjà avec cet email.")
    return client, 201
