"""Database access (one small function per need)."""
from datetime import datetime

from .db import iso
from .models import (
    Etudiant,
    ImageSysteme,
    NoeudDeCalcul,
    QuotaHeures,
    ReservationCalcul,
)


def _etudiant(row):
    return Etudiant(
        id=row["id"],
        nom=row["nom"],
        quota=QuotaHeures(row["solde_heures"], row["heures_gelees"]),
        pfe=bool(row["pfe"]),
    )


def get_etudiant(db, id_etudiant):
    row = db.execute("SELECT * FROM etudiants WHERE id = ?", (id_etudiant,)).fetchone()
    return _etudiant(row) if row else None


def lister_etudiants(db):
    return [_etudiant(r) for r in db.execute("SELECT * FROM etudiants ORDER BY id")]


def sauvegarder_quota(db, etudiant):
    db.execute(
        "UPDATE etudiants SET solde_heures = ?, heures_gelees = ? WHERE id = ?",
        (etudiant.quota.solde_heures, etudiant.quota.heures_gelees, etudiant.id),
    )


def _image(row):
    return ImageSysteme(row["id"], row["nom"], row["description"])


def get_image(db, id_image):
    row = db.execute("SELECT * FROM images WHERE id = ?", (id_image,)).fetchone()
    return _image(row) if row else None


def lister_images(db):
    return [_image(r) for r in db.execute("SELECT * FROM images ORDER BY id")]


def lister_configurations(db):
    rows = db.execute("SELECT DISTINCT configuration FROM noeuds ORDER BY configuration")
    return [r["configuration"] for r in rows]


def noeuds_utilisables(db, configuration):
    """Nodes of this configuration that are not isolated for maintenance."""
    rows = db.execute(
        "SELECT * FROM noeuds WHERE configuration = ? AND statut != 'isole' ORDER BY id",
        (configuration,),
    )
    return [NoeudDeCalcul(r["id"], r["nom"], r["configuration"], r["statut"]) for r in rows]


def noeud_libre(db, noeud_id, debut, fin):
    """True if no confirmed reservation overlaps [debut, fin) on this node."""
    row = db.execute(
        "SELECT 1 FROM reservations "
        "WHERE noeud_id = ? AND statut = 'confirmee' AND debut < ? AND fin > ? LIMIT 1",
        (noeud_id, iso(fin), iso(debut)),
    ).fetchone()
    return row is None


def creer_reservation(db, etudiant_id, noeud, image, debut, fin, duree):
    cur = db.execute(
        "INSERT INTO reservations (etudiant_id, noeud_id, image_id, debut, fin, duree) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (etudiant_id, noeud.id, image.id, iso(debut), iso(fin), duree),
    )
    return ReservationCalcul(
        id=cur.lastrowid,
        etudiant_id=etudiant_id,
        noeud_id=noeud.id,
        image_id=image.id,
        debut=debut,
        fin=fin,
        duree=duree,
        noeud_nom=noeud.nom,
        image_nom=image.nom,
    )


def lister_reservations(db, etudiant_id):
    rows = db.execute(
        "SELECT r.*, n.nom AS noeud_nom, i.nom AS image_nom "
        "FROM reservations r "
        "JOIN noeuds n ON n.id = r.noeud_id JOIN images i ON i.id = r.image_id "
        "WHERE r.etudiant_id = ? ORDER BY r.debut DESC, r.id DESC",
        (etudiant_id,),
    )
    return [
        ReservationCalcul(
            id=r["id"],
            etudiant_id=r["etudiant_id"],
            noeud_id=r["noeud_id"],
            image_id=r["image_id"],
            debut=datetime.fromisoformat(r["debut"]),
            fin=datetime.fromisoformat(r["fin"]),
            duree=r["duree"],
            statut=r["statut"],
            noeud_nom=r["noeud_nom"],
            image_nom=r["image_nom"],
        )
        for r in rows
    ]
