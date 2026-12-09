from flask import Blueprint, request

from .db import cursor
from .periode import parse_periode

vehicules = Blueprint("vehicules", __name__, url_prefix="/api/vehicules")
SELECT_VEHICULES = """
    SELECT v.id, v.immatriculation, v.type, v.statut,
           v.tarif::double precision AS tarif
    FROM vehicule AS v
"""


@vehicules.get("")
def list_vehicules():
    with cursor() as cur:
        cur.execute(SELECT_VEHICULES + " ORDER BY v.id")
        return cur.fetchall()


@vehicules.get("/disponibles")
def disponibles():
    debut, fin = parse_periode(request.args)
    with cursor() as cur:
        cur.execute(
            SELECT_VEHICULES + """
            WHERE v.statut = 'en_service' AND NOT EXISTS (
                SELECT 1 FROM reservation AS r
                WHERE r.vehicule_id = v.id AND r.statut = 'active'
                  AND r.debut < %s AND r.fin > %s
            )
            ORDER BY v.id""",
            (fin, debut),
        )
        return cur.fetchall()
