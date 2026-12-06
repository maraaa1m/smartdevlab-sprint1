import pytest

from app.exceptions import QuotaInsuffisant
from app.models import NoeudDeCalcul, QuotaHeures


def test_available_hours_are_balance_minus_frozen():
    assert QuotaHeures(solde_heures=20, heures_gelees=6).heures_disponibles() == 14


def test_quota_covers_up_to_the_available_hours():
    quota = QuotaHeures(solde_heures=10, heures_gelees=4)
    assert quota.peut_couvrir(6)
    assert not quota.peut_couvrir(7)


def test_freezing_adds_to_the_frozen_hours():
    quota = QuotaHeures(solde_heures=10)
    quota.geler(3)
    quota.geler(2)
    assert quota.heures_gelees == 5
    assert quota.solde_heures == 10


def test_freezing_too_many_hours_is_refused_and_changes_nothing():
    quota = QuotaHeures(solde_heures=2)
    with pytest.raises(QuotaInsuffisant):
        quota.geler(3)
    assert quota.heures_gelees == 0


def test_isolated_node_is_not_usable():
    assert NoeudDeCalcul(1, "GPU-01", "x", "disponible").est_utilisable()
    assert not NoeudDeCalcul(1, "GPU-01", "x", "isole").est_utilisable()
