# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_courbes_rendu.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-16 : messages affichés traduisibles par tr() (coeur.hub_langue)) ; 1.1 (2026-12-14 : rangé dans coeur/, imports « from coeur import … ») ; avant : 1.0 (2026-12-14)
================================================================================

ROLE DU MODULE
--------------
Le DESSIN d'un graphe de courbes avec matplotlib, sans Qt : un graphe du
modèle (hub_courbes.Graphe) et ses séries calculées deviennent une figure,
puis une image. Utilisé par :
    hub_gui_courbes.py   assistant de bureau (canevas Qt et exports) ;
    hub_service_courbes  page Courbes du serveur (image à l'écran et exports).

Ce code était dans hub_gui_courbes.py jusqu'à sa version 1.6. Il en a été
SORTI SANS CHANGEMENT en 1.7 (lot 8 du serveur) pour que le serveur dessine
exactement comme le bureau : mêmes axes, même légende, même alignement des
grilles, même image exportée. hub_gui_courbes réexporte les mêmes noms.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_courbes.py        lecture, calcul, modèles (T1–T16)
          |
    hub_courbes_rendu.py  CE MODULE : dessin matplotlib (backend Agg seul)
          |
    hub_gui_courbes.py    bureau (Qt)        hub_service_courbes.py  serveur

INVARIANTS
----------
Les règles du dessin restent celles écrites dans hub_gui_courbes, où elles
sont nées, et gardent leurs numéros : W7 (image rendue sur sa propre figure,
à la taille du modèle), W11 (un axe matplotlib par axe Y, un seul cycle de
couleurs), W12 (légende hors du cadre par la mise en page « constrained »,
image refusée si elle échoue), W13 (nombre fixe de graduations de y1 quand
un axe est aligné). En plus :
  D1  Aucun import Qt, ni direct ni par un backend matplotlib interactif :
      seul le backend Agg est utilisé. Le module se charge dans un
      conteneur sans affichage.
  D2  Aucune écriture disque : les fonctions rendent des figures ou des
      octets ; c'est hub_actions qui écrit.
================================================================================
"""

from __future__ import annotations

import io
import warnings
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import is_color_like
from matplotlib.figure import Figure

from coeur import hub_courbes
from coeur.hub_courbes import Graphe, Modele, SerieCalculee

from coeur.hub_langue import tr

__version__ = "1.2"



# Décalage, en POINTS, entre deux axes Y d'un même côté. Le premier axe d'un
# côté est sur le bord du cadre ; les suivants sont repoussés vers l'extérieur
# d'autant. En points et non en fraction de la largeur du cadre : quand le
# cadre se rétrécit (légende à droite, fenêtre étroite), un décalage
# proportionnel faisait chevaucher le libellé d'un axe et les graduations du
# suivant.
DECALAGE_AXES_Y = 62


def dessiner(figure: Figure, modele: Graphe | Modele,
             series: list[SerieCalculee]) -> list[str]:
    """Dessine les séries sur une figure matplotlib, selon la mise en forme d'un graphe.

    `modele` est un Graphe, ou un Modele (son graphe actif : mêmes attributs,
    T15). Les séries reçues sont celles de CE graphe (series_du_graphe).

    Un axe matplotlib par axe Y du modèle (T12) : l'axe y1 est le cadre
    principal, les autres partagent son axe X (twinx). Un axe sans aucune
    courbe tracée n'est pas dessiné, sauf y1.

    Après l'appel, `figure.simulhub_axes` associe chaque identifiant d'axe Y
    dessiné à son objet matplotlib : c'est ce qu'utilise « Figer le zoom »
    (W6) pour relire les limites de chaque axe.

    Returns:
        Messages à afficher (couleur invalide, échelle log impossible…).
    """
    import matplotlib

    messages = []
    figure.clear()
    principal = figure.add_subplot(111)
    par_axe: dict[str, list[SerieCalculee]] = {}
    for serie in series:
        par_axe.setdefault(serie.axe if modele.axe(serie.axe) else "y1", []).append(serie)

    # --- un axe matplotlib par axe Y utilisé -----------------------------------
    axes_mpl = {}
    par_cote = {"gauche": 0, "droite": 0}
    for axe in modele.axes_y:
        if axe.identifiant != "y1" and axe.identifiant not in par_axe:
            continue
        mpl = principal if axe.identifiant == "y1" else principal.twinx()
        rang = par_cote[axe.cote]
        par_cote[axe.cote] += 1
        if axe.cote == "droite":
            mpl.yaxis.set_ticks_position("right")
            mpl.yaxis.set_label_position("right")
            mpl.spines["right"].set_visible(True)
            mpl.spines["right"].set_position(("outward", DECALAGE_AXES_Y * rang))
        else:
            mpl.yaxis.set_ticks_position("left")
            mpl.yaxis.set_label_position("left")
            mpl.spines["left"].set_visible(True)
            mpl.spines["left"].set_position(("outward", DECALAGE_AXES_Y * rang))
        if mpl is not principal:
            # Un axe jumeau ne garde que son propre côté : sinon ses bords
            # se superposent à ceux du cadre principal.
            for bord in ("top", "bottom", "left" if axe.cote == "droite" else "right"):
                mpl.spines[bord].set_visible(False)
            mpl.patch.set_visible(False)
        mpl.set_ylabel(axe.libelle)
        axes_mpl[axe.identifiant] = mpl

    # --- courbes, avec UN seul cycle de couleurs pour tous les axes ------------
    # Chaque axe matplotlib a son propre cycle : sans cela, la première courbe
    # de chaque axe serait bleue, et on ne saurait plus laquelle est laquelle.
    cycle = matplotlib.rcParams["axes.prop_cycle"].by_key().get("color", ["C0"])
    traits = []
    for rang, serie in enumerate(series):
        couleur = serie.couleur.strip() or None
        if couleur is not None and not is_color_like(couleur):
            messages.append(tr("« {libelle} » : couleur « {couleur} » inconnue, "
                               "couleur automatique utilisée.").format(libelle=serie.libelle, couleur=couleur))
            couleur = None
        couleur = couleur or cycle[rang % len(cycle)]
        mpl = axes_mpl.get(serie.axe, principal)
        (trait,) = mpl.plot(serie.x, serie.y, label=serie.libelle, color=couleur,
                            linestyle=serie.style or "-", linewidth=serie.epaisseur)
        traits.append(trait)

    # Avec plusieurs axes, chaque axe prend la couleur de sa courbe quand il
    # n'en porte qu'une : on lit ainsi d'un coup d'œil quelle échelle va avec
    # quelle courbe.
    if len(axes_mpl) > 1:
        for identifiant, mpl in axes_mpl.items():
            couleurs = {t.get_color() for t in mpl.get_lines()}
            if len(couleurs) == 1:
                couleur = couleurs.pop()
                mpl.yaxis.label.set_color(couleur)
                mpl.tick_params(axis="y", colors=couleur)

    principal.set_title(modele.titre)
    principal.set_xlabel(modele.axe_x.libelle)
    reglages = [(modele.axe_x, principal.set_xscale, principal.set_xlim, "X", series)]
    for axe in modele.axes_y:
        if axe.identifiant in axes_mpl:
            mpl = axes_mpl[axe.identifiant]
            reglages.append((axe, mpl.set_yscale, mpl.set_ylim,
                             f"Y ({axe.identifiant})", par_axe.get(axe.identifiant, [])))
    for axe, regler_echelle, regler_limites, nom, concernees in reglages:
        if axe.log:
            valeurs = [s.x if nom == "X" else s.y for s in concernees]
            if any((v <= 0).any() for v in valeurs):
                messages.append(tr("Échelle logarithmique en {nom} : les valeurs "
                                   "négatives ou nulles ne sont pas affichées.").format(nom=nom))
            regler_echelle("log")
        if axe.minimum is not None or axe.maximum is not None:
            regler_limites(axe.minimum, axe.maximum)
    _grilles_des_axes_secondaires(modele, principal, axes_mpl, par_axe, messages)
    if modele.grille:
        principal.grid(True, which="major", alpha=0.4)

    # --- légende (T13) -----------------------------------------------------------
    if modele.legende and traits:
        position = modele.position_legende
        if position in hub_courbes.POSITIONS_EXTERIEURES:
            emplacement = {"dehors_dessous": "outside lower center",
                           "dehors_droite": "outside right upper",
                           "dehors_gauche": "outside left upper"}[position]
            # Sous le graphe, les entrées s'étalent en ligne (3 par ligne au
            # plus) au lieu de s'empiler et de manger la hauteur du tracé.
            colonnes = min(3, len(traits)) if position == "dehors_dessous" else 1
            figure.legend(handles=traits, loc=emplacement, ncols=colonnes)
        else:
            if position not in hub_courbes.POSITIONS_INTERIEURES:
                messages.append(tr("Position de légende « {position} » inconnue : "
                                   "position automatique utilisée.").format(position=position))
                position = "best"
            principal.legend(handles=traits, loc=position)

    # Mise en page « constrained » : rejouée à CHAQUE dessin (donc aussi au
    # redimensionnement de la fenêtre), elle réserve la place des axes Y
    # décalés et d'une légende placée hors du cadre (« outside … », qui
    # n'existe qu'avec ce moteur, matplotlib 3.7 ou plus récent).
    figure.set_layout_engine("constrained")
    figure.simulhub_axes = axes_mpl
    return messages


def _grilles_des_axes_secondaires(modele: Graphe | Modele, principal, axes_mpl: dict,
                                  par_axe: dict, messages: list[str]) -> None:
    """Graduations et grille des axes Y autres que y1 (T14, W13)."""
    from matplotlib.ticker import FixedLocator, MaxNLocator

    secondaires = [a for a in modele.axes_y
                   if a.identifiant != "y1" and a.identifiant in axes_mpl]
    if not secondaires:
        return
    y1 = modele.axes_y[0]
    graduations_y1: list[float] = []
    bas = haut = 0.0
    if not y1.log:
        # W13 : nombre de graduations de y1 indépendant de la taille en pixels.
        principal.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
        bas, haut = principal.get_ylim()
        tolerance = 1e-9 * (haut - bas)
        graduations_y1 = [float(g) for g in
                          principal.yaxis.get_major_locator().tick_values(bas, haut)
                          if bas - tolerance <= g <= haut + tolerance]

    for axe in secondaires:
        mpl = axes_mpl[axe.identifiant]
        mode = axe.grille
        if mode == hub_courbes.GRILLE_ALIGNEE:
            raison = (tr("y1 est en échelle logarithmique") if y1.log else
                      tr("son échelle est logarithmique") if axe.log else
                      tr("ses bornes sont fixées") if (axe.minimum is not None
                                                   or axe.maximum is not None) else "")
            alignement = None
            if not raison:
                valeurs = [s.y[np.isfinite(s.y)] for s in par_axe.get(axe.identifiant, [])]
                valeurs = np.concatenate(valeurs) if valeurs else np.array([])
                if valeurs.size:
                    alignement = hub_courbes.aligner_axe(
                        bas, haut, graduations_y1, float(valeurs.min()),
                        float(valeurs.max()), modele.aligner_zeros)
                if alignement is None:
                    raison = tr("graduations de y1 inexploitables")
            if alignement is not None:
                mpl.set_ylim(alignement.bas, alignement.haut)
                mpl.yaxis.set_major_locator(FixedLocator(alignement.graduations))
                zero_attendu = (modele.aligner_zeros and bas <= 0.0 <= haut
                                and float(valeurs.min()) <= 0.0 <= float(valeurs.max()))
                if zero_attendu and not alignement.zero_aligne:
                    messages.append(tr("Axe {identifiant} : zéro non aligné sur celui de y1 "
                                       "(aucun pas rond ne le permet).").format(identifiant=axe.identifiant))
                continue
            messages.append(tr("Axe {identifiant} : graduations non alignées sur y1 "
                               "({raison}) ; grille propre en pointillés.").format(identifiant=axe.identifiant, raison=raison))
            mode = hub_courbes.GRILLE_POINTILLES
        if mode == hub_courbes.GRILLE_POINTILLES and modele.grille:
            # Couleur de l'axe (celle de sa courbe s'il n'en porte qu'une, W11) :
            # on sait ainsi à quel axe appartient chaque ligne pointillée.
            mpl.grid(True, axis="y", which="major", linestyle=(0, (1, 3)),
                     linewidth=0.8, color=mpl.yaxis.label.get_color(), alpha=0.7)


def rendre_image(modele: Graphe | Modele, series: list[SerieCalculee],
                 format_image: str) -> bytes:
    """Image d'un graphe, sur une figure à sa taille d'export (W7).

    `modele` : un Graphe, ou un Modele (son graphe actif, T15).

    Args:
        format_image : « png » ou « jpeg ».
    """
    if format_image not in ("png", "jpeg"):
        raise hub_courbes.ErreurCourbes(tr("Format d'image non pris en charge : {format_image}").format(format_image=format_image))
    reglages = modele.export
    if not (reglages.largeur_cm > 0 and reglages.hauteur_cm > 0 and reglages.dpi > 0):
        raise hub_courbes.ErreurCourbes(tr("Taille ou résolution d'export invalide."))
    figure = Figure(figsize=(reglages.largeur_cm / 2.54, reglages.hauteur_cm / 2.54),
                    dpi=reglages.dpi)
    FigureCanvasAgg(figure)
    dessiner(figure, modele, series)
    tampon = io.BytesIO()
    options = {"pil_kwargs": {"quality": 95}} if format_image == "jpeg" else {}
    # W12 : si la figure est trop petite pour ses axes Y et sa légende,
    # matplotlib renonce à la mise en page et ne fait qu'avertir en console.
    # L'image serait alors abîmée sans que personne ne le voie : on refuse.
    with warnings.catch_warnings(record=True) as avertis:
        warnings.simplefilter("always")
        figure.savefig(tampon, format=format_image, dpi=reglages.dpi,
                       facecolor="white", **options)
    if any("constrained_layout not applied" in str(a.message) for a in avertis):
        raise hub_courbes.ErreurCourbes(
            tr("Image trop petite pour ses axes Y et sa légende : agrandissez la taille "
               "d'export (onglet Mise en forme) ou placez la légende dans le cadre.")
        )
    return tampon.getvalue()


def chemin_par_graphe(base: Path, graphe: Graphe) -> Path:
    """« essai.png » + graphe « Spectre » → « essai_Spectre.png » (W14).

    Les caractères interdits dans un nom de fichier Windows sont remplacés
    par « _ ».
    """
    base = Path(base)
    nom = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c
                  for c in graphe.nom_affiche).strip(" .") or graphe.identifiant
    return base.with_name(f"{base.stem}_{nom}{base.suffix}")
