# -*- coding: utf-8 -*-
"""SimulHub — hub_gui_regroupement.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-22, M9)

ROLE : un geste de l'utilisateur = un rendu 3D et un bilan, pas davantage.
Une modification de fiche passe par plusieurs méthodes, et chacune demandait
son rendu et son contrôle avant export (trois rendus et six contrôles pour une
case cochée, mesurés avant M9). Aucune logique métier ici.

INVARIANTS
----------
RG1 Rien n'est différé après le geste : les demandes partent à la sortie du
    groupe le plus extérieur, dans le même appel. Hors groupe, une demande est
    exécutée tout de suite.
RG2 Le bilan passe avant le rendu, car il peut en demander un.
RG3 Une erreur dans le geste n'empêche ni les demandes ni les gestes suivants.
RG4 Ne pas grouper une méthode qui ouvre une boîte de dialogue : l'affichage
    attendrait sa fermeture.
"""
from __future__ import annotations

from functools import wraps

__version__ = "1.0"

BILAN, RENDU = "bilan", "rendu"
ORDRE = (BILAN, RENDU)                      # RG2


class Regroupement:
    """Utilisable avec `with` ; les groupes s'emboîtent."""

    def __init__(self) -> None:
        self.niveau = 0
        self._dus: dict = {}

    def demander(self, nom: str, action) -> None:
        """Exécute `action`, une seule fois par nom et à la fin si un groupe est ouvert."""
        if self.niveau:
            self._dus[nom] = action
        else:
            action()

    def __enter__(self):
        self.niveau += 1
        return self

    def __exit__(self, *_exc) -> None:
        if self.niveau > 1:
            self.niveau -= 1
            return
        try:                                # niveau gardé à 1 : le bilan peut redemander un rendu
            while self._dus:
                self._dus.pop(next(n for n in ORDRE if n in self._dus))()
        finally:
            self._dus.clear()
            self.niveau = 0


def groupe(methode):
    """Décorateur pour l'onglet CAO et ses ateliers (attribut `onglet`, `o`,
    ou `branche` pour une fiche du Modèle).

    Une méthode décorée et branchée sur un signal Qt reçoit tous ses arguments :
    elle doit accepter ceux qu'elle n'utilise pas."""
    @wraps(methode)
    def enveloppe(self, *args, **kwargs):
        porteur = getattr(self, "branche", self) if not hasattr(self, "o") else self
        onglet = getattr(porteur, "onglet", None) or getattr(porteur, "o", None) or porteur
        with onglet.regroupement:
            return methode(self, *args, **kwargs)
    return enveloppe
