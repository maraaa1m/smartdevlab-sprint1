"""Reasons why a reservation request is not accepted (US-03)."""


class ReservationRefusee(Exception):
    """Base class: the request is refused and nothing is changed."""

    code = "refusee"
    statut_http = 409

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class DemandeInvalide(ReservationRefusee):
    """The request is incomplete or has a wrong value."""

    code = "demande_invalide"
    statut_http = 422


class MaterielIndisponible(ReservationRefusee):
    """No node of the chosen configuration is free for the slot."""

    code = "materiel_indisponible"


class QuotaInsuffisant(ReservationRefusee):
    """The student does not have enough available hours."""

    code = "solde_insuffisant"

    def __init__(self, demande, disponible):
        super().__init__(
            f"Not enough hours: {demande} h requested, {disponible} h available."
        )
        self.demande = demande
        self.disponible = disponible
