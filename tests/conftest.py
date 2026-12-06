import sqlite3
from datetime import datetime

import pytest

from app import create_app
from app.db import get_db, seed_demo

# Fixed clock: the Jetson cluster is reserved by Sara from 09:00 on 2030-01-01
# for 24 hours (see seed_demo).
MAINTENANT = datetime(2030, 1, 1, 8, 0)
DEBUT = "2030-01-01T09:00"
DEBUT_APRES_SARA = "2030-01-02T09:00"

KARIM, LINA, SARA = 1, 2, 3
PYTORCH = 1
GPU_24 = "GPU server, 24 GB"
GPU_48 = "GPU server, 48 GB"
RASPBERRY = "IoT cluster, Raspberry Pi"
JETSON = "IoT cluster, Jetson"


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {"TESTING": True, "DATABASE": str(tmp_path / "test.db"), "SEED_DEMO": False}
    )
    with app.app_context():
        seed_demo(get_db(), MAINTENANT)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def lire(app):
    """Run a SQL query on the test database and return the rows."""

    def _lire(sql, params=()):
        connexion = sqlite3.connect(app.config["DATABASE"])
        try:
            return connexion.execute(sql, params).fetchall()
        finally:
            connexion.close()

    return _lire


def demande(**changes):
    base = {
        "etudiant": KARIM,
        "configuration": GPU_24,
        "image": PYTORCH,
        "duree": 4,
        "debut": DEBUT,
    }
    base.update(changes)
    return base
