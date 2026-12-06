# SmartDevLab, Sprint 1: reserve a computing resource

Web application for the Scrum sprint of the SmartDevLab case study.
It covers three user stories: **US-02** (reserve a computing resource), **US-03** (availability and hour balance checks) and **US-04** (reserve the slot and freeze the hours). Login (US-01) is outside this sprint: you pick the student on the page.

Python 3.10+, Flask, SQLite, pytest.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                    # open http://127.0.0.1:5000
```

The database `smartdevlab.db` is created on the first start, with demo data. Delete the file to start again from the demo data.

## Run the tests

```bash
python -m pytest -v
```

Each "Done when" rule of the sprint stories has its own test (`tests/test_reservation.py`), plus tests for the domain rules (`tests/test_models.py`) and for invalid input.

## Demo script (same as Step 5 in Notion)

Demo data: Karim has 20 h, Lina has 2 h, and the Jetson cluster is already reserved by Sara for the next 24 hours.

1. Open the page: hardware configuration, system image and duration are offered (US-02).
2. As **Karim**, choose "GPU server, 24 GB", PyTorch, 4 h, and press Reserve. The slot is reserved on GPU-01 and 4 h are frozen: balance 20 h, frozen 4 h, available 16 h (US-04).
3. As **Karim**, choose "IoT cluster, Jetson" with the default start time. The request is not accepted: the node is already reserved (US-03).
4. Switch to **Lina**, choose any available configuration with a duration of 5 h. The request is not accepted: 5 h requested, 2 h available (US-03).

## Where each sprint task lives

| Task | What | Where |
|---|---|---|
| T1 | Reservation screen, hardware configuration choice | `app/templates/index.html`, `app/routes.py` (`_page`) |
| T2 | System image and duration choice | `app/templates/index.html`, `ControleurReservationCalcul.options_reservation` |
| T3 | Check hardware availability | `ControleurReservationCalcul.verifier_disponibilite`, `depots.noeud_libre` |
| T4 | Check the hour balance | `ControleurReservationCalcul.verifier_quota`, `QuotaHeures.peut_couvrir` |
| T5 | Refuse an invalid request | `app/exceptions.py`, error handling in `app/routes.py` |
| T6 | Reserve the slot | `ControleurReservationCalcul.reserver_creneau`, `depots.creer_reservation` |
| T7 | Freeze the hours | `ControleurReservationCalcul.geler_heures`, `QuotaHeures.geler` |
| T8 | Tests of the "Done when" rules | `tests/` |

## Structure (follows the UP class diagram)

```
app/
  routes.py                    dialogue: page and JSON API
  controleur_reservation.py    control: ControleurReservationCalcul
  models.py                    entities: Etudiant, QuotaHeures, NoeudDeCalcul, ImageSysteme, ReservationCalcul
  depots.py                    database access
  exceptions.py                refusal reasons
  db.py                        schema and demo data
  templates/, static/          the page
tests/
```

## Rules implemented

- The system picks a free node of the chosen configuration and assigns it to the reservation.
- A node is free if no confirmed reservation overlaps the requested slot. A slot that starts exactly when another one ends is free.
- Isolated nodes (maintenance) are never offered.
- Availability is checked first, then the hour balance, as in the statement.
- Available hours = balance minus frozen hours. Frozen hours count against the next request.
- A refused request changes nothing. If anything fails after the slot is reserved, the reservation is rolled back (one database transaction).

## Assumptions (to mention in the report)

- The statement gives the duration only. We also ask for a **start date and time**, because availability must be checked for a slot. It is pre-filled with the next full hour.
- Login is not part of the sprint. The student is chosen in the account panel.
- A maximum duration of 168 hours (one week) is a technical safety limit, set in `DUREE_MAX_HEURES`. The statement gives no limit.
- The hardware configurations (GPU 24 GB, GPU 48 GB, IoT Raspberry Pi, IoT Jetson) are demo data.

## Git workflow suggestion

Each person commits their own tasks with their own name, for example one branch per task:

```bash
git init
git add . && git commit -m "Add project structure"
git checkout -b t3-availability-check
# work, then
git commit -am "T3: check hardware availability"
```
