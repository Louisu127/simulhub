# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_temps.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-24) — réglage « Temps affiché » proposé d'office
================================================================================

ROLE DU MODULE
--------------
Un .vtkhdf converti porte le NUMÉRO de chaque pas (0, 1, 2…), pas son temps.
Ce module retrouve l'origine, l'échelle et l'unité à mettre dans les réglages
« Temps affiché » (P9 de hub_vue3d), à partir des fichiers du calcul.

PLACE DANS L'ARCHITECTURE
-------------------------
    vue3d/hub_temps.py        CE MODULE : lecture des fichiers du calcul
          |
    bureau/hub_gui_vue3d.py   remplit les trois champs à l'ouverture (U27)

INVARIANTS
----------
T1  Lecture seule. Bibliothèque standard et coeur.hub_langue seulement : ni
    Qt, ni VTK, ni numpy.
T2  Deux sources, dans cet ordre :
      1. les animations brutes (<base>A001…) : temps écrit par le solveur dans
         l'en-tête. Seulement s'il y en a autant que de pas ;
      2. le fichier Engine (<base>_0001.rad), carte /ANIM/DT : début et
         intervalle DEMANDÉS. Écartée s'il existe une reprise (_0002.rad), si
         le fichier contient plus de pas que /RUN n'en permet, ou si /ANIM/DT
         est absente ou ambiguë.
    Les noms <base>A001 et <base>_0001.rad sont fixés par RADIOSS ; <base> est
    le nom du .vtkhdf.
T3  RIEN N'EST DEVINÉ. Sans source sûre, le résultat porte un message et pas
    de réglage : l'affichage garde les numéros de pas.
T4  Un réglage est une droite : temps = (pas - origine) x échelle. Des temps
    irréguliers (écart de plus de TOLERANCE x intervalle) ne s'y ramènent pas,
    aucun réglage n'est proposé.
T5  Recherche limitée au dossier du .vtkhdf, puis à l'étude qui le contient
    (premier parent portant DOSSIER_ETUDE) et à ses sous-dossiers directs.
    Jamais au-delà : une autre étude peut avoir un calcul du même nom. Deux
    dossiers possibles dans l'étude : aucun choix n'est fait.
T6  L'unité est la troisième unité de travail du /BEGIN du starter (seconde
    ligne d'unités). Illisible : unité vide, le reste est quand même proposé.
================================================================================
"""

from __future__ import annotations

import math
import re
import struct
from dataclasses import dataclass
from pathlib import Path

from coeur.hub_langue import tr

__version__ = "1.0"

DOSSIER_ETUDE = "_simulhub"      # T5 : même marque que coeur/hub_etat
NIVEAUX_MAX = 4                  # T5 : <étude>/resultats/vtkhdf/x.vtkhdf, plus un
TOLERANCE = 0.05                 # T4 : le solveur écrit au premier cycle suivant l'instant
ENTETE_ANIMATION = 0x542C        # premier entier d'une animation, celui qu'exige le convertisseur


@dataclass(frozen=True)
class ReglageTemps:
    """Ce qu'il faut mettre dans « Temps affiché ».

    Attributs :
        origine : numéro de pas (décimal) où le temps vaut zéro.
        echelle : intervalle entre deux pas ; None si rien n'est sûr (T3).
        unite : unité de temps du modèle, ou "".
        message : d'où vient le réglage, ou pourquoi il n'y en a pas.
    """
    origine: float = 0.0
    echelle: float | None = None
    unite: str = ""
    message: str = ""


def proposer(chemin: str | Path, temps: list[float]) -> ReglageTemps:
    """Réglage à proposer pour un .vtkhdf.

    Args:
        chemin : le .vtkhdf ouvert.
        temps : valeurs de temps lues dans ce fichier.

    Returns:
        Un ReglageTemps. Message vide et échelle None quand la question ne se
        pose pas : un seul pas, ou fichier qui porte déjà de vrais temps.
    """
    nombre = len(temps)
    if nombre < 2 or any(valeur != rang for rang, valeur in enumerate(temps)):
        return ReglageTemps()
    chemin = Path(chemin)
    try:
        dossier = _dossier_du_calcul(chemin)
        if dossier is None:
            return ReglageTemps(message=tr(
                "Fichiers du calcul introuvables : le temps affiché est le numéro du pas."))
        unite = _unite_de_temps(dossier / f"{chemin.stem}_0000.rad")
        animations = _animations(dossier, chemin.stem)
        if len(animations) == nombre:
            droite = _droite([_temps_animation(fichier) for fichier in animations])
            source = animations[0].name
        else:
            droite = _depuis_engine(dossier, chemin.stem, nombre)
            source = f"{chemin.stem}_0001.rad"
    except (OSError, ValueError, struct.error):
        droite = None
    if droite is None:
        return ReglageTemps(message=tr(
            "Intervalle entre les pas incertain : le temps affiché est le numéro du pas."))
    debut, intervalle = droite
    # P9 : affiché = (pas - origine) x échelle, donc origine = -début / échelle.
    origine = -debut / intervalle if debut else 0.0
    return ReglageTemps(origine, intervalle, unite,
                        tr("Rempli d'après {fichier}.").format(fichier=source))


def _dossier_du_calcul(chemin: Path) -> Path | None:
    """Dossier qui contient le calcul du même nom (T5), ou None."""
    def convient(dossier: Path) -> bool:
        return ((dossier / f"{chemin.stem}_0001.rad").is_file()
                or (dossier / f"{chemin.stem}A001").is_file())

    chemin = chemin.resolve()
    if convient(chemin.parent):
        return chemin.parent
    for etude in list(chemin.parents)[:NIVEAUX_MAX]:
        if (etude / DOSSIER_ETUDE).is_dir():
            candidats = [d for d in (etude, *sorted(etude.iterdir()))
                         if d.is_dir() and convient(d)]
            return candidats[0] if len(candidats) == 1 else None
    return None


def _animations(dossier: Path, base: str) -> list[Path]:
    """Animations brutes de la série, dans l'ordre des numéros."""
    motif = re.compile(re.escape(base) + r"A(\d{3,4})", re.IGNORECASE)
    trouvees = [(int(m.group(1)), f) for f in dossier.iterdir()
                if (m := motif.fullmatch(f.name))]
    return [fichier for _numero, fichier in sorted(trouvees)]


def _temps_animation(fichier: Path) -> float:
    """Temps écrit par le solveur (réel de 4 octets après l'en-tête)."""
    with fichier.open("rb") as flux:
        entete, temps = struct.unpack(">if", flux.read(8))
    if entete != ENTETE_ANIMATION or not math.isfinite(temps):
        raise ValueError(fichier.name)
    return temps


def _droite(temps: list[float]) -> tuple[float, float] | None:
    """(début, intervalle) si les temps sont réguliers (T4), sinon None."""
    intervalle = (temps[-1] - temps[0]) / (len(temps) - 1)
    # Les temps sont en simple précision : 6 chiffres évitent « 9.99999974e-06 ».
    debut, intervalle = float(f"{temps[0]:.6g}"), float(f"{intervalle:.6g}")
    if intervalle <= 0:
        return None
    if any(abs(t - debut - rang * intervalle) > TOLERANCE * intervalle
           for rang, t in enumerate(temps)):
        return None
    return debut, intervalle


def _depuis_engine(dossier: Path, base: str, nombre: int) -> tuple[float, float] | None:
    """(début, intervalle) demandés par /ANIM/DT, sinon None (T2)."""
    if (dossier / f"{base}_0002.rad").exists():
        return None
    cartes = _cartes(dossier / f"{base}_0001.rad")
    demandes = [lignes for cle, lignes in cartes if cle == "/ANIM/DT"]
    fins = [lignes for cle, lignes in cartes if re.fullmatch(r"/RUN/.+/\d+(/[A-Z])?", cle)]
    if len(demandes) != 1 or len(fins) != 1 or not demandes[0] or not fins[0]:
        return None
    debut, intervalle = (_reel(mot) for mot in demandes[0][0].split()[:2])
    fin = _reel(fins[0][0].split()[0])
    if intervalle <= 0 or debut < 0:
        return None
    # Moins de pas que prévu : calcul arrêté, l'intervalle reste juste. Plus de
    # pas (au-delà de l'animation finale) : le .rad a changé depuis le calcul.
    if nombre > (fin - debut) / intervalle + 2.5:
        return None
    return debut, intervalle


def _unite_de_temps(starter: Path) -> str:
    """Unité de temps du modèle (T6), ou ""."""
    try:
        lignes = next(lignes for cle, lignes in _cartes(starter, "/BEGIN") if cle == "/BEGIN")
        unite = lignes[3].split()[2]
    except (OSError, StopIteration, IndexError):
        return ""
    return unite if re.fullmatch(r"[a-zµ]+", unite) else ""   # un nombre est permis au /BEGIN


def _cartes(fichier: Path, jusqu_a: str | None = None) -> list[tuple[str, list[str]]]:
    """Découpe un .rad en (mot-clé en capitales, lignes de données).

    Avec `jusqu_a`, la lecture s'arrête à la fin de cette carte : un starter
    peut peser des centaines de Mo et /BEGIN est au début.
    """
    cartes: list[tuple[str, list[str]]] = []
    with fichier.open(encoding="latin-1") as flux:
        for ligne in flux:
            ligne = ligne.strip()
            if not ligne or ligne.startswith(("#", "$")):
                continue
            if ligne.startswith("/"):
                if jusqu_a and cartes and cartes[-1][0] == jusqu_a:
                    break
                cartes.append((ligne.upper(), []))
            elif cartes:
                cartes[-1][1].append(ligne)
    return cartes


def _reel(mot: str) -> float:
    """Réel RADIOSS, exposant Fortran « D » compris.

    Raises:
        ValueError : texte illisible ou nombre non fini.
    """
    valeur = float(mot.upper().replace("D", "E"))
    if not math.isfinite(valeur):
        raise ValueError(mot)
    return valeur
