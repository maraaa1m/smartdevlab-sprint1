"""One group of tests per user story, named after its "Done when" rule."""
import pytest

from app.controleur_reservation import ControleurReservationCalcul

from .conftest import (
    DEBUT,
    DEBUT_APRES_SARA,
    GPU_24,
    GPU_48,
    JETSON,
    KARIM,
    LINA,
    RASPBERRY,
    demande,
)


def reserver(client, **changes):
    return client.post("/api/reservations", json=demande(**changes))


def nb_reservations(lire):
    return lire("SELECT COUNT(*) FROM reservations")[0][0]


def quota(lire, id_etudiant):
    return lire(
        "SELECT solde_heures, heures_gelees FROM etudiants WHERE id = ?", (id_etudiant,)
    )[0]


# ---------------------------------------------------------------- US-02

def test_us02_the_three_choices_are_offered(client):
    page = client.get("/").get_data(as_text=True)
    assert "Hardware configuration" in page
    assert GPU_24 in page and JETSON in page
    assert "System image" in page
    assert "PyTorch" in page and "ROS" in page and "Embedded Linux" in page
    assert "Duration (hours)" in page


def test_us02_the_request_is_sent_to_the_system(client):
    reponse = reserver(client)
    assert reponse.status_code == 201


def test_us02_the_page_form_sends_the_request(client):
    reponse = client.post("/reserver", data=demande())
    page = reponse.get_data(as_text=True)
    assert reponse.status_code == 201
    assert "Reservation confirmed" in page


# ---------------------------------------------------------------- US-03

def test_us03_hardware_unavailable_request_not_accepted(client, lire):
    reponse = reserver(client, configuration=JETSON)  # reserved by Sara
    assert reponse.status_code == 409
    assert reponse.get_json()["erreur"]["code"] == "materiel_indisponible"
    assert nb_reservations(lire) == 1
    assert quota(lire, KARIM) == (20, 0)


def test_us03_balance_too_low_request_not_accepted(client, lire):
    reponse = reserver(client, etudiant=LINA, duree=5)  # Lina has 2 h
    assert reponse.status_code == 409
    erreur = reponse.get_json()["erreur"]
    assert erreur["code"] == "solde_insuffisant"
    assert "5 h requested, 2 h available" in erreur["message"]
    assert nb_reservations(lire) == 1
    assert quota(lire, LINA) == (2, 0)


def test_us03_availability_is_checked_before_the_balance(client):
    reponse = reserver(client, etudiant=LINA, configuration=JETSON, duree=5)
    assert reponse.get_json()["erreur"]["code"] == "materiel_indisponible"


def test_us03_exact_balance_is_accepted(client):
    assert reserver(client, etudiant=LINA, duree=2).status_code == 201


def test_us03_an_isolated_node_is_never_offered(client, app, lire):
    import sqlite3

    connexion = sqlite3.connect(app.config["DATABASE"])
    connexion.execute("UPDATE noeuds SET statut = 'isole' WHERE nom = 'IoT-01'")
    connexion.commit()
    connexion.close()

    reponse = reserver(client, configuration=RASPBERRY)
    assert reponse.status_code == 409
    assert reponse.get_json()["erreur"]["code"] == "materiel_indisponible"


def test_us03_second_request_gets_another_node_then_none_left(client):
    premiere = reserver(client).get_json()["reservation"]
    deuxieme = reserver(client).get_json()["reservation"]
    assert {premiere["noeud"], deuxieme["noeud"]} == {"GPU-01", "GPU-02"}
    assert reserver(client).status_code == 409  # only two 24 GB nodes


def test_us03_a_slot_that_starts_when_the_other_ends_is_free(client):
    assert reserver(client, configuration=JETSON, debut=DEBUT_APRES_SARA).status_code == 201


def test_us03_a_slot_that_overlaps_is_refused(client):
    reponse = reserver(client, configuration=JETSON, debut="2030-01-01T20:00")
    assert reponse.status_code == 409


# ---------------------------------------------------------------- US-04

def test_us04_slot_is_reserved_and_hours_are_frozen(client, lire):
    reponse = reserver(client)
    corps = reponse.get_json()
    assert reponse.status_code == 201
    assert corps["reservation"]["noeud"] == "GPU-01"
    assert corps["reservation"]["duree"] == 4
    assert corps["reservation"]["fin"] == "2030-01-01T13:00:00"
    assert corps["quota"] == {
        "solde_heures": 20,
        "heures_gelees": 4,
        "heures_disponibles": 16,
    }
    assert nb_reservations(lire) == 2
    assert quota(lire, KARIM) == (20, 4)


def test_us04_frozen_hours_are_not_available_for_the_next_request(client):
    assert reserver(client, duree=16, configuration=GPU_48).status_code == 201
    reponse = reserver(client, duree=5)  # 20 h balance, 16 h frozen: only 4 h left
    assert reponse.status_code == 409
    assert reponse.get_json()["erreur"]["code"] == "solde_insuffisant"
    assert reserver(client, duree=4).status_code == 201


def test_us04_nothing_is_saved_if_freezing_fails(app, client, lire, monkeypatch):
    def echec(self, etudiant, duree):
        raise RuntimeError("database error")

    monkeypatch.setattr(ControleurReservationCalcul, "geler_heures", echec)
    with pytest.raises(RuntimeError):
        reserver(client)
    assert nb_reservations(lire) == 1  # the reservation was rolled back
    assert quota(lire, KARIM) == (20, 0)


# ---------------------------------------------------------- invalid input

@pytest.mark.parametrize(
    "changes",
    [
        {"duree": 0},
        {"duree": -3},
        {"duree": "abc"},
        {"duree": 2.5},
        {"duree": 169},
        {"configuration": ""},
        {"configuration": "Quantum computer"},
        {"image": 99},
        {"image": None},
        {"etudiant": 99},
        {"debut": "not a date"},
        {"debut": ""},
    ],
)
def test_invalid_requests_are_refused_with_422(client, lire, changes):
    reponse = reserver(client, **changes)
    assert reponse.status_code == 422
    assert reponse.get_json()["erreur"]["code"] == "demande_invalide"
    assert nb_reservations(lire) == 1


def test_refusal_message_is_shown_on_the_page(client):
    page = client.post("/reserver", data=demande(configuration=JETSON)).get_data(as_text=True)
    assert "Request not accepted" in page
    assert "No IoT cluster, Jetson is available" in page


def test_account_panel_shows_hours_of_the_chosen_student(client):
    page = client.get("/?etudiant=3").get_data(as_text=True)  # Sara: 40 h, 24 frozen
    assert "40 h" in page and "24 h" in page and "16 h" in page
