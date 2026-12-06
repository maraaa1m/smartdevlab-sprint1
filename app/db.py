"""SQLite connection, schema and demo data."""
import sqlite3
from datetime import datetime, timedelta

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS etudiants (
    id            INTEGER PRIMARY KEY,
    nom           TEXT    NOT NULL,
    solde_heures  INTEGER NOT NULL CHECK (solde_heures >= 0),
    heures_gelees INTEGER NOT NULL DEFAULT 0 CHECK (heures_gelees >= 0),
    pfe           INTEGER NOT NULL DEFAULT 0,
    CHECK (heures_gelees <= solde_heures)
);
CREATE TABLE IF NOT EXISTS images (
    id          INTEGER PRIMARY KEY,
    nom         TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS noeuds (
    id            INTEGER PRIMARY KEY,
    nom           TEXT NOT NULL UNIQUE,
    configuration TEXT NOT NULL,
    statut        TEXT NOT NULL DEFAULT 'disponible'
                  CHECK (statut IN ('disponible', 'affecte', 'isole'))
);
CREATE TABLE IF NOT EXISTS reservations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    etudiant_id INTEGER NOT NULL REFERENCES etudiants(id),
    noeud_id    INTEGER NOT NULL REFERENCES noeuds(id),
    image_id    INTEGER NOT NULL REFERENCES images(id),
    debut       TEXT    NOT NULL,
    fin         TEXT    NOT NULL,
    duree       INTEGER NOT NULL CHECK (duree >= 1),
    statut      TEXT    NOT NULL DEFAULT 'confirmee'
);
"""

FORMAT_ISO = "%Y-%m-%dT%H:%M:%S"


def iso(moment):
    return moment.strftime(FORMAT_ISO)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_erreur=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()


def seed_demo(db, maintenant=None):
    """Load demo data, only if the database is empty.

    Demo story (see README): Karim has 20 h, Lina has 2 h, and the Jetson
    cluster is already reserved by Sara for the next 24 hours.
    """
    if db.execute("SELECT COUNT(*) FROM etudiants").fetchone()[0]:
        return

    maintenant = maintenant or datetime.now()
    debut = maintenant.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    fin = debut + timedelta(hours=24)

    with db:
        db.executemany(
            "INSERT INTO etudiants (id, nom, solde_heures, heures_gelees, pfe) VALUES (?, ?, ?, ?, ?)",
            [(1, "Karim", 20, 0, 1), (2, "Lina", 2, 0, 0), (3, "Sara", 40, 24, 1)],
        )
        db.executemany(
            "INSERT INTO images (id, nom, description) VALUES (?, ?, ?)",
            [
                (1, "PyTorch", "Deep learning environment with PyTorch"),
                (2, "ROS", "Robot Operating System for robotics projects"),
                (3, "Embedded Linux", "Lightweight Linux for IoT boards"),
            ],
        )
        db.executemany(
            "INSERT INTO noeuds (id, nom, configuration) VALUES (?, ?, ?)",
            [
                (1, "GPU-01", "GPU server, 24 GB"),
                (2, "GPU-02", "GPU server, 24 GB"),
                (3, "GPU-03", "GPU server, 48 GB"),
                (4, "IoT-01", "IoT cluster, Raspberry Pi"),
                (5, "IoT-02", "IoT cluster, Jetson"),
            ],
        )
        db.execute(
            "INSERT INTO reservations (etudiant_id, noeud_id, image_id, debut, fin, duree) "
            "VALUES (3, 5, 3, ?, ?, 24)",
            (iso(debut), iso(fin)),
        )
