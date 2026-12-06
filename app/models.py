"""Entities of the domain model used by the sprint (see the class diagram)."""
from dataclasses import dataclass
from datetime import datetime

from .exceptions import QuotaInsuffisant


@dataclass
class QuotaHeures:
    """Hour quota of a student. Frozen hours are reserved but not yet used."""

    solde_heures: int
    heures_gelees: int = 0

    def heures_disponibles(self):
        return self.solde_heures - self.heures_gelees

    def peut_couvrir(self, heures):
        return heures <= self.heures_disponibles()

    def geler(self, heures):
        """T7: freeze hours. Refuses if the available balance is too low."""
        if not self.peut_couvrir(heures):
            raise QuotaInsuffisant(heures, self.heures_disponibles())
        self.heures_gelees += heures


@dataclass
class Etudiant:
    id: int
    nom: str
    quota: QuotaHeures
    pfe: bool = False  # final-year project student


@dataclass
class NoeudDeCalcul:
    id: int
    nom: str
    configuration: str
    statut: str = "disponible"  # disponible, affecte or isole

    def est_utilisable(self):
        """An isolated node (maintenance) is never offered for a reservation."""
        return self.statut != "isole"


@dataclass
class ImageSysteme:
    id: int
    nom: str
    description: str


@dataclass
class ReservationCalcul:
    id: int
    etudiant_id: int
    noeud_id: int
    image_id: int
    debut: datetime
    fin: datetime
    duree: int
    statut: str = "confirmee"
    noeud_nom: str = ""
    image_nom: str = ""
