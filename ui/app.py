"""Interface Streamlit GreenMove 360 : choisir un client, voir les véhicules
disponibles sur une période, réserver et annuler."""

from __future__ import annotations

from datetime import date, timedelta

from pathlib import Path

import pandas as pd
import streamlit as st

from api_client import ApiError, make_client

st.set_page_config(page_title="GreenMove 360", page_icon="🚲", layout="wide")

st.html(Path(__file__).with_name("style.css"))

TYPE_LABELS = {"voiture": "Voiture", "velo": "Vélo", "trottinette": "Trottinette"}
STATUT_RESA = {"active": "Active", "annulee": "Annulée"}


def api():
    # Un client par session : en simulation, les données vivent le temps de la session.
    if "api" not in st.session_state:
        st.session_state.api = make_client()
    return st.session_state.api


def flash(kind: str, message: str) -> None:
    """Message affiché après le prochain rafraîchissement de la page."""
    st.session_state.flash = (kind, message)


def show_flash() -> None:
    if "flash" in st.session_state:
        kind, message = st.session_state.pop("flash")
        getattr(st, kind)(message)


def show_error(err: ApiError) -> None:
    st.error(f"**Erreur {err.status}** : {err.message}")


def client_label(c: dict) -> str:
    return f"{c['prenom']} {c['nom']} · {c['email']}"


def vehicule_label(v: dict) -> str:
    return f"{TYPE_LABELS.get(v['type'], v['type'])} {v['immatriculation']} · {float(v['tarif']):.2f} €/jour"


# --- Barre latérale : client ----------------------------------------------

def sidebar() -> dict | None:
    st.sidebar.html('<div class="gm-brand"><span class="gm-mark" aria-hidden="true"></span>GreenMove 360</div>')
    st.sidebar.caption(f"Mode : **{api().mode}**")

    try:
        clients = api().list_clients()
    except ApiError as err:
        st.sidebar.error(f"Impossible de charger les clients ({err.status}) : {err.message}")
        return None

    if not clients:
        st.sidebar.info("Aucun client. Créez-en un ci-dessous.")
        selected = None
    else:
        ids = [c["id"] for c in clients]
        default_id = st.session_state.get("client_id", ids[0])
        index = ids.index(default_id) if default_id in ids else 0
        selected = st.sidebar.selectbox(
            "Choisir un client", clients, index=index, format_func=client_label
        )
        st.session_state.client_id = selected["id"]

    with st.sidebar.expander("Nouveau client"):
        with st.form("nouveau_client", clear_on_submit=True):
            prenom = st.text_input("Prénom")
            nom = st.text_input("Nom")
            email = st.text_input("Email")
            telephone = st.text_input("Téléphone")
            if st.form_submit_button("Créer le client"):
                try:
                    created = api().create_client(nom, prenom, email, telephone)
                except ApiError as err:
                    show_error(err)
                else:
                    st.session_state.client_id = created["id"]
                    flash("success", f"Client {created['prenom']} {created['nom']} créé.")
                    st.rerun()
    return selected


# --- Onglet réservation ---------------------------------------------------

def onglet_reserver(client: dict) -> None:
    st.subheader("Période de location")

    c1, c2 = st.columns(2)
    demain = date.today() + timedelta(days=1)
    debut = c1.date_input("Début", value=demain, format="YYYY-MM-DD")
    fin = c2.date_input("Retour (jour exclu)", value=demain + timedelta(days=2), format="YYYY-MM-DD")

    try:
        dispo = api().vehicules_disponibles(debut, fin)
    except ApiError as err:
        show_error(err)
        return

    if not dispo:
        st.warning("Aucun véhicule disponible sur cette période.")
        return

    nb_jours = (fin - debut).days
    table = pd.DataFrame(
        [{
            "Véhicule": TYPE_LABELS.get(v["type"], v["type"]),
            "Immatriculation": v["immatriculation"],
            "Tarif / jour (€)": float(v["tarif"]),
            f"Total {nb_jours} j (€)": float(v["tarif"]) * nb_jours,
        } for v in dispo]
    )
    st.subheader("Véhicules disponibles")
    st.dataframe(table, hide_index=True, width="stretch")

    with st.form("reserver"):
        vehicule = st.selectbox("Véhicule à réserver", dispo, format_func=vehicule_label)
        if st.form_submit_button(f"Réserver pour {client['prenom']} {client['nom']}", type="primary"):
            try:
                resa = api().create_reservation(client["id"], vehicule["id"], debut, fin)
            except ApiError as err:
                show_error(err)
            else:
                flash("success", f"Réservation n°{resa['id']} créée : {vehicule['immatriculation']} "
                                 f"du {resa['debut']} au {resa['fin']}.")
                st.rerun()


# --- Onglet mes réservations ----------------------------------------------

def onglet_reservations(client: dict) -> None:
    st.subheader(f"Réservations de {client['prenom']} {client['nom']}")
    try:
        reservations = [r for r in api().list_reservations() if r["client_id"] == client["id"]]
        vehicules = {v["id"]: v for v in api().list_vehicules()}
    except ApiError as err:
        show_error(err)
        return

    if not reservations:
        st.info("Aucune réservation pour ce client.")
        return

    afficher_annulees = st.toggle("Afficher les réservations annulées", value=False)
    reservations.sort(key=lambda r: r["debut"])
    for r in reservations:
        if r["statut"] != "active" and not afficher_annulees:
            continue
        v = vehicules.get(r["vehicule_id"])
        nom_vehicule = vehicule_label(v) if v else f"Véhicule {r['vehicule_id']}"
        col_info, col_action = st.columns([5, 1])
        col_info.markdown(
            f"**N°{r['id']}** · {nom_vehicule}  \n"
            f"du **{r['debut']}** au **{r['fin']}** · {STATUT_RESA.get(r['statut'], r['statut'])}"
        )
        if r["statut"] == "active" and col_action.button("Annuler", key=f"annuler_{r['id']}"):
            try:
                api().cancel_reservation(r["id"])
            except ApiError as err:
                show_error(err)
            else:
                flash("success", f"Réservation n°{r['id']} annulée.")
                st.rerun()
        st.divider()


# --- Page -----------------------------------------------------------------

client = sidebar()
st.html('<header class="gm-hero"><h1>Réservation de<br>véhicules</h1><span class="gm-field" aria-hidden="true"></span></header>')
show_flash()

if client is None:
    st.info("Sélectionnez ou créez un client dans la barre latérale.")
else:
    tab_reserver, tab_resas = st.tabs(["Réserver", "Mes réservations"])
    with tab_reserver:
        onglet_reserver(client)
    with tab_resas:
        onglet_reservations(client)
