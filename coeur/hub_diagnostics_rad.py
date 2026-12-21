# -*- coding: utf-8 -*-
"""SimulHub — diagnostic des listings OpenRADIOSS / OpenCourant.
VERSION : 1.0 (2026-12-21). VR1 : ne pas confondre code retour et succès solveur.
Lecture en flux, indépendante de Qt. Un listing incomplet reste indéterminé.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re

__version__ = "1.0"

_ENTETE = re.compile(r"^\s*\**\s*(ERROR|WARNING)\s+ID\s*:\s*(\d+)\b", re.I)
_NORMAL = re.compile(r"\bNORMAL\s+TERMINATION\b", re.I)
_ANORMAL = re.compile(r"\b(?:ERROR|ABNORMAL|FATAL)\s+TERMINATION\b|\bTERMINATED\s+(?:WITH\s+ERRORS?|ABNORMALLY)\b", re.I)
_BILAN = re.compile(r"\b(?:NUMBER\s+OF\s+|TOTAL\s+(?:NUMBER\s+OF\s+)?)(ERRORS|WARNINGS)\s*[:=]\s*(\d+)\b", re.I)


@dataclass
class Diagnostic:
    niveau: str
    code: int
    ligne: int
    titre: str = ""


@dataclass
class Bilan:
    messages: list[Diagnostic] = field(default_factory=list)
    erreurs: int = 0
    avertissements: int = 0
    terminaison_normale: bool = False
    terminaison_anormale: bool = False

    @property
    def etat(self):
        if self.erreurs or self.terminaison_anormale:
            return "echec"
        if not self.terminaison_normale:
            return "indetermine"
        return "avertissements" if self.avertissements else "reussi"


def analyser(lignes, limite=100):
    """VR1. Compte toutes les occurrences, mais borne le détail mémorisé.

    La présence d'un ERROR ID ou d'une terminaison anormale prime toujours.
    Les mots « error » dans les tableaux d'énergie ne sont pas des incidents.
    """
    bilan = Bilan()
    courant = None
    resume = {"ERRORS": 0, "WARNINGS": 0}
    for numero, ligne in enumerate(lignes, 1):
        texte = ligne.strip().strip("*").strip()
        match = _ENTETE.match(ligne)
        if match:
            niveau, code = match.groups()
            niveau = niveau.lower()
            if niveau == "error":
                bilan.erreurs += 1
            else:
                bilan.avertissements += 1
            courant = None
            if len(bilan.messages) < limite:
                courant = Diagnostic(niveau, int(code), numero)
                bilan.messages.append(courant)
        elif courant is not None and texte:
            courant.titre = texte[:240]
            courant = None
        if _ANORMAL.search(texte):
            bilan.terminaison_anormale = True
        elif _NORMAL.search(texte) and not re.search(r"\b(?:NO|NOT)\s+NORMAL\b", texte, re.I):
            bilan.terminaison_normale = True
        if match := _BILAN.search(texte):
            genre, n = match.groups()
            resume[genre.upper()] = max(resume[genre.upper()], int(n))
    # Ne pas compter deux fois les messages détaillés et le récapitulatif.
    bilan.erreurs = max(bilan.erreurs, resume["ERRORS"])
    bilan.avertissements = max(bilan.avertissements, resume["WARNINGS"])
    return bilan


def lire(chemin: Path, limite=100):
    # Listings texte en ASCII, parfois avec des titres locaux non ASCII.
    with Path(chemin).open(encoding="utf-8-sig", errors="replace") as flux:
        return analyser(flux, limite)
