from datetime import date

from flask import Blueprint, abort, request

from .db import cursor

vehicules = Blueprint("vehicules", __name__, url_prefix="/api/vehicules")
SELECT_VEHICULES = """
    SELECT v.id_vehicule AS id, v.immatriculation, v.type, v.statut,
           v.tarif::double precision AS tarif
    FROM vehicule AS v
"""


def parse_date(value):
    try:
        parsed = date.fromisoformat(value)
    except (ValueError, TypeError):
        abort(400, "Date attendue au format AAAA-MM-JJ.")
    if parsed.isoformat() != value:
        abort(400, "Date attendue au format AAAA-MM-JJ.")
    return parsed


@vehicules.get("")
def list_vehicules():
    with cursor() as cur:
        cur.execute(SELECT_VEHICULES + " ORDER BY v.id_vehicule")
        return cur.fetchall()


@vehicules.get("/disponibles")
def disponibles():
    debut = parse_date(request.args.get("debut"))
    fin = parse_date(request.args.get("fin"))
    if fin <= debut:
        abort(400, "La fin doit être strictement postérieure au début.")
    with cursor() as cur:
        cur.execute(
            SELECT_VEHICULES + """
            WHERE v.statut = 'en_service' AND NOT EXISTS (
                SELECT 1 FROM reservation AS r
                WHERE r.id_vehicule = v.id_vehicule AND r.statut = 'active'
                  AND r.debut < %s AND r.fin > %s
            )
            ORDER BY v.id_vehicule""",
            (fin, debut),
        )
        return cur.fetchall()
