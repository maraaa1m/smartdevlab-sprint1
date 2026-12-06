"""Dialogue layer: the reservation page (T1, T2) and a JSON API for tests and demos."""
from datetime import datetime, timedelta

from flask import Blueprint, current_app, jsonify, render_template, request

from . import depots
from .controleur_reservation import ControleurReservationCalcul
from .db import get_db
from .exceptions import DemandeInvalide, ReservationRefusee

bp = Blueprint("reservations", __name__)

FORMAT_FORMULAIRE = "%Y-%m-%dT%H:%M"


def _controleur():
    return ControleurReservationCalcul(get_db(), current_app.config["DUREE_MAX_HEURES"])


def _entier(valeur, message):
    """Read a whole number from a form field or a JSON value."""
    if isinstance(valeur, bool):
        raise DemandeInvalide(message)
    if isinstance(valeur, float):
        if not valeur.is_integer():
            raise DemandeInvalide(message)
        return int(valeur)
    try:
        return int(valeur)
    except (TypeError, ValueError):
        raise DemandeInvalide(message) from None


def _lire_demande(donnees):
    """Turn raw input (form or JSON) into the arguments of the controller."""
    id_etudiant = _entier(donnees.get("etudiant"), "Choose a student from the list.")
    id_image = _entier(donnees.get("image"), "Choose a system image from the list.")
    duree = _entier(donnees.get("duree"), "Enter a duration in whole hours.")
    configuration = str(donnees.get("configuration") or "").strip()
    try:
        debut = datetime.fromisoformat(str(donnees.get("debut") or ""))
    except ValueError:
        raise DemandeInvalide("Enter a valid start date and time.") from None
    return {
        "id_etudiant": id_etudiant,
        "configuration": configuration,
        "id_image": id_image,
        "duree": duree,
        "debut": debut,
    }


def _prochaine_heure():
    maintenant = datetime.now().replace(minute=0, second=0, microsecond=0)
    return maintenant + timedelta(hours=1)


def _page(ctrl, id_etudiant=None, valeurs=None, resultat=None, statut=200):
    options = ctrl.options_reservation()
    etudiants = options["etudiants"]
    courant = next((e for e in etudiants if e.id == id_etudiant), None)
    if courant is None and etudiants:
        courant = etudiants[0]
    valeurs = valeurs or {
        "configuration": "",
        "image": "",
        "duree": "4",
        "debut": _prochaine_heure().strftime(FORMAT_FORMULAIRE),
    }
    reservations = ctrl.reservations_de(courant.id) if courant else []
    html = render_template(
        "index.html",
        courant=courant,
        valeurs=valeurs,
        reservations=reservations,
        resultat=resultat,
        **options,
    )
    return html, statut


@bp.get("/")
def accueil():
    return _page(_controleur(), request.args.get("etudiant", type=int))


@bp.post("/reserver")
def reserver():
    ctrl = _controleur()
    id_etudiant = request.form.get("etudiant", type=int)
    valeurs = {
        "configuration": request.form.get("configuration", ""),
        "image": request.form.get("image", ""),
        "duree": request.form.get("duree", ""),
        "debut": request.form.get("debut", ""),
    }
    try:
        reservation = ctrl.reserver_ressource(**_lire_demande(request.form))
    except ReservationRefusee as erreur:
        resultat = {"ok": False, "code": erreur.code, "message": erreur.message}
        return _page(ctrl, id_etudiant, valeurs, resultat, erreur.statut_http)
    return _page(ctrl, id_etudiant, None, {"ok": True, "reservation": reservation}, 201)


@bp.post("/api/reservations")
def api_reserver():
    ctrl = _controleur()
    donnees = request.get_json(silent=True) or {}
    try:
        reservation = ctrl.reserver_ressource(**_lire_demande(donnees))
    except ReservationRefusee as erreur:
        corps = {"code": erreur.code, "message": erreur.message}
        return jsonify(erreur=corps), erreur.statut_http

    quota = depots.get_etudiant(get_db(), reservation.etudiant_id).quota
    return (
        jsonify(
            reservation={
                "id": reservation.id,
                "noeud": reservation.noeud_nom,
                "image": reservation.image_nom,
                "debut": reservation.debut.isoformat(),
                "fin": reservation.fin.isoformat(),
                "duree": reservation.duree,
                "statut": reservation.statut,
            },
            quota={
                "solde_heures": quota.solde_heures,
                "heures_gelees": quota.heures_gelees,
                "heures_disponibles": quota.heures_disponibles(),
            },
        ),
        201,
    )
