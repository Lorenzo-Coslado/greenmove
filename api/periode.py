from datetime import date

from flask import abort


def parse_date(value):
    try:
        parsed = date.fromisoformat(value)
    except (ValueError, TypeError):
        abort(400, "Date attendue au format AAAA-MM-JJ.")
    if parsed.isoformat() != value:
        abort(400, "Date attendue au format AAAA-MM-JJ.")
    return parsed


def parse_periode(values):
    debut = parse_date(values.get("debut"))
    fin = parse_date(values.get("fin"))
    if fin <= debut:
        abort(400, "La fin doit être strictement postérieure au début.")
    return debut, fin
