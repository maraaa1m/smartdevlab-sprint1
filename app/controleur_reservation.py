"""ControleurReservationCalcul: the control class of the use case
"Reserve a computing resource" (US-02, US-03, US-04).

Order of the checks follows the statement: hardware availability first,
then the hour balance. If anything fails, nothing is saved.
"""
from datetime import datetime, timedelta

from . import depots
from .exceptions import DemandeInvalide, MaterielIndisponible, QuotaInsuffisant


class ControleurReservationCalcul:
    def __init__(self, db, duree_max=168):
        self.db = db
        self.duree_max = duree_max

    # ----- US-02: what the student can choose (T1, T2) -----------------

    def options_reservation(self):
        return {
            "etudiants": depots.lister_etudiants(self.db),
            "configurations": depots.lister_configurations(self.db),
            "images": depots.lister_images(self.db),
        }

    def reservations_de(self, id_etudiant):
        return depots.lister_reservations(self.db, id_etudiant)

    # ----- main operation ----------------------------------------------

    def reserver_ressource(self, id_etudiant, configuration, id_image, duree, debut):
        """Reserve a computing resource. Returns the new reservation.

        Raises DemandeInvalide, MaterielIndisponible or QuotaInsuffisant
        (all ReservationRefusee) and leaves the database unchanged.
        """
        etudiant, image = self._valider_demande(
            id_etudiant, configuration, id_image, duree, debut
        )
        fin = debut + timedelta(hours=duree)

        with self.db:  # one transaction: all or nothing
            noeud = self.verifier_disponibilite(configuration, debut, fin)  # T3
            self.verifier_quota(etudiant, duree)  # T4
            reservation = self.reserver_creneau(etudiant, noeud, image, debut, fin, duree)  # T6
            self.geler_heures(etudiant, duree)  # T7
        return reservation

    # ----- US-03: the two checks (T3, T4, T5) --------------------------

    def verifier_disponibilite(self, configuration, debut, fin):
        """T3: return a free node of this configuration, or refuse (T5)."""
        for noeud in depots.noeuds_utilisables(self.db, configuration):
            if depots.noeud_libre(self.db, noeud.id, debut, fin):
                return noeud
        raise MaterielIndisponible(
            f"No {configuration} is available from {debut:%Y-%m-%d %H:%M} "
            f"to {fin:%Y-%m-%d %H:%M}. Choose another configuration or another time."
        )

    def verifier_quota(self, etudiant, duree):
        """T4: the available hours (balance minus frozen hours) must cover the duration."""
        if not etudiant.quota.peut_couvrir(duree):
            raise QuotaInsuffisant(duree, etudiant.quota.heures_disponibles())

    # ----- US-04: reserve the slot and freeze the hours (T6, T7) -------

    def reserver_creneau(self, etudiant, noeud, image, debut, fin, duree):
        """T6"""
        return depots.creer_reservation(
            self.db, etudiant.id, noeud, image, debut, fin, duree
        )

    def geler_heures(self, etudiant, duree):
        """T7"""
        etudiant.quota.geler(duree)
        depots.sauvegarder_quota(self.db, etudiant)

    # ----- input validation --------------------------------------------

    def _valider_demande(self, id_etudiant, configuration, id_image, duree, debut):
        etudiant = depots.get_etudiant(self.db, id_etudiant)
        if etudiant is None:
            raise DemandeInvalide("Choose a student from the list.")
        if configuration not in depots.lister_configurations(self.db):
            raise DemandeInvalide("Choose a hardware configuration from the list.")
        image = depots.get_image(self.db, id_image)
        if image is None:
            raise DemandeInvalide("Choose a system image from the list.")
        if isinstance(duree, bool) or not isinstance(duree, int) or duree < 1:
            raise DemandeInvalide("Enter a duration of at least 1 hour.")
        if duree > self.duree_max:
            raise DemandeInvalide(f"The duration cannot exceed {self.duree_max} hours.")
        if not isinstance(debut, datetime):
            raise DemandeInvalide("Enter a valid start date and time.")
        return etudiant, image
