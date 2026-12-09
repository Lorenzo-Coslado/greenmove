from flask import Blueprint, abort, request
from psycopg2.errors import ExclusionViolation

from .db import cursor
from .periode import parse_periode

reservations = Blueprint("reservations", __name__, url_prefix="/api/reservations")
FIELDS = "id, client_id, vehicule_id, debut, fin, statut"


def serialize(row):
    return {**row, "debut": row["debut"].isoformat(), "fin": row["fin"].isoformat()}


@reservations.get("")
def list_reservations():
    with cursor() as cur:
        cur.execute(f"SELECT {FIELDS} FROM reservation ORDER BY id")
        return [serialize(row) for row in cur.fetchall()]


@reservations.post("")
def create_reservation():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Un objet JSON est attendu.")
    debut, fin = parse_periode(body)
    for key in ("client_id", "vehicule_id"):
        if type(body.get(key)) is not int or body[key] <= 0:
            abort(400, f"Identifiant invalide : {key}.")

    try:
        with cursor() as cur:
            cur.execute("SELECT id FROM client WHERE id = %s FOR KEY SHARE", (body["client_id"],))
            if cur.fetchone() is None:
                abort(404, "Client inconnu.")
            # Sérialise les créations pour ce véhicule et stabilise son état.
            cur.execute("SELECT statut FROM vehicule WHERE id = %s FOR UPDATE", (body["vehicule_id"],))
            vehicule = cur.fetchone()
            if vehicule is None:
                abort(404, "Véhicule inconnu.")
            if vehicule["statut"] != "en_service":
                abort(409, "Véhicule hors service.")
            cur.execute(
                f"""INSERT INTO reservation (client_id, vehicule_id, debut, fin)
                    VALUES (%s, %s, %s, %s) RETURNING {FIELDS}""",
                (body["client_id"], body["vehicule_id"], debut, fin),
            )
            reservation = serialize(cur.fetchone())
    except ExclusionViolation as exc:
        if exc.diag.constraint_name != "reservation_sans_chevauchement":
            raise
        abort(409, "Véhicule déjà réservé sur cette période.")
    return reservation, 201


@reservations.delete("/<int:reservation_id>")
def cancel_reservation(reservation_id):
    with cursor() as cur:
        cur.execute("UPDATE reservation SET statut = 'annulee' WHERE id = %s", (reservation_id,))
        if cur.rowcount == 0:
            abort(404, "Réservation inconnue.")
    return "", 204
