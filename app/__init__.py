"""SmartDevLab, sprint 1: reserve a computing resource (US-02, US-03, US-04)."""
from flask import Flask

from .db import close_db, get_db, init_db, seed_demo


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE="smartdevlab.db",
        SEED_DEMO=True,        # load demo data on first start
        NOW=None,              # reference time for the demo data (None = now)
        DUREE_MAX_HEURES=168,  # sanity limit for one reservation (assumption)
    )
    if config:
        app.config.update(config)

    app.teardown_appcontext(close_db)

    from . import routes

    app.register_blueprint(routes.bp)

    with app.app_context():
        init_db()
        if app.config["SEED_DEMO"]:
            seed_demo(get_db(), app.config["NOW"])

    return app
