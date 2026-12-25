# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_articulations.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-25, nœud secondaire pour un point maître, AR6, après un essai au Starter) ; 1.0 (2026-12-22, M6 : articulations et ressorts entre corps rigides)
================================================================================

ROLE DU MODULE
--------------
Les ARTICULATIONS (rotule, pivot, glissière…) et les RESSORTS posés entre deux
points de référence : lecture, validation et cartes du Starter.

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/hub_definitions_cao.py  clé « articulations » des définitions,
                                     appelle la validation et la composition
    mailleur/hub_articulations.py    CE MODULE, sans Qt ni écriture de fichier
    mailleur/hub_reperes.py          /SKEW/FIX partagés avec les conditions
    radcoeur/rad_edition.py          allocation des identifiants (ED22)

FORMAT (une ligne de la clé « articulations » du .shm)
------
    {"nom", "actif", "genre", "a": point, "b": point, "axe": "X" | "Y" | "Z",
     "repere": facultatif (RL1), "blocage": "",
     "reglages": {degré: {"raideur", "amortissement", "min", "max",
                          "raideur_butee", "frottement"}}}
    Genre RESSORT : un seul « degré », "ressort", avec "masse", "raideur" et
    "amortissement". Toutes les valeurs sont des textes, vides si non données.

INVARIANTS
----------
AR1 UNITÉS DU STARTER (Mg, mm, s, donc N et N·mm) pour toutes les valeurs, sauf
    les butées de rotation : saisies en degrés, écrites en radians.
AR2 LES DEUX POINTS APPARTIENNENT À DEUX CORPS RIGIDES /RBODY actifs
    différents, comme point maître ou comme point entraîné (DC17). Un nœud
    isolé n'a ni masse ni inertie. Pour articuler sur le bâti, bloquer les
    degrés voulus du point maître suffit. Le ressort admet aussi, d'un
    côté, un point entièrement bloqué en translation : il lui donne sa masse.
AR3 CARTES : une /PART (matériau 0), une /PROP et un élément /SPRING par ligne.
    Articulation : /PROP/TYPE45, axe principal = X local, même repère fixe des
    deux côtés au départ. Ressort : /PROP/TYPE4, le long de la ligne A–B.
    Seuls les degrés LIBRES ont des lignes, translations avant rotations.
AR4 RIEN D'ACTIVÉ EN SILENCE : un degré libre sans valeur est écrit à zéro.
    La raideur de blocage vide (Kn = 0) est calculée par RADIOSS. Elle est
    exigée dès qu'un point entraîné est cité : ce nœud n'a pas de masse propre
    et la documentation ne dit pas ce que vaut alors le calcul automatique.
AR5 SOURCE : documentation Radioss de /PROP/TYPE45, /PROP/TYPE4, /SPRING et /PART.
    Formats NON contrôlés sur un .cfg réel. Starter (essai de Louis du
    2026-12-25) : le pivot de /PROP/TYPE45 est lu sans erreur de syntaxe ;
    les autres genres n'ont pas été essayés.
AR6 (1.1) UNE ARTICULATION NE TOUCHE JAMAIS UN NŒUD MAÎTRE : le Starter refuse
    alors /PROP/TYPE45 (erreur 1768) et exige un nœud secondaire du /RBODY.
    L'utilisateur peut quand même citer le point maître : l'export pose un
    nœud secondaire au même endroit (`maitres_articules`) et y attache
    l'articulation. Un point entraîné (DC17) est déjà un nœud secondaire. Le
    ressort /PROP/TYPE4 n'est pas concerné : il reste sur le point cité.
================================================================================
"""
from __future__ import annotations

import math
from copy import deepcopy

import numpy as np

from coeur.hub_langue import marquer, tr
from mailleur import hub_reperes as rp
from mailleur.hub_calcul import nombre, reel

__version__ = "1.1"

ROTULE, PIVOT, CYLINDRIQUE, PLAN, CARDAN, GLISSIERE, OLDHAM, FIXE, ELASTIQUE, RESSORT = (
    "ROTULE", "PIVOT", "CYLINDRIQUE", "PLAN", "CARDAN", "GLISSIERE", "OLDHAM", "FIXE", "ELASTIQUE", "RESSORT")
# Genre -> (Type de /PROP/TYPE45, degrés libres dans le repère local).
LIBRES = {
    ROTULE: (1, ("Rx", "Ry", "Rz")), PIVOT: (2, ("Rx",)), CYLINDRIQUE: (3, ("Tx", "Rx")),
    PLAN: (4, ("Ty", "Tz", "Rx")), CARDAN: (5, ("Ry", "Rz")), GLISSIERE: (6, ("Tx",)),
    OLDHAM: (7, ("Ty", "Tz")), FIXE: (8, ()), ELASTIQUE: (9, ("Tx", "Ty", "Tz", "Rx", "Ry", "Rz")),
}
LIBELLES = {
    ROTULE: marquer("Rotule"), PIVOT: marquer("Pivot"), CYLINDRIQUE: marquer("Cylindrique"),
    PLAN: marquer("Appui plan"), CARDAN: marquer("Cardan"), GLISSIERE: marquer("Glissière"),
    OLDHAM: marquer("Oldham"), FIXE: marquer("Fixe (6 degrés bloqués)"),
    ELASTIQUE: marquer("Élastique (6 degrés)"), RESSORT: marquer("Ressort-amortisseur"),
}
GENRES = tuple(LIBELLES)
CLE_RESSORT = "ressort"
CHAMPS = ("raideur", "amortissement", "min", "max", "raideur_butee", "frottement")
CHAMPS_RESSORT = ("masse", "raideur", "amortissement")


def articulation(nom: str, genre: str = PIVOT, a: str = "", b: str = "", axe: str = "X", repere=None,
                 blocage: str = "", reglages: dict | None = None, actif: bool = True) -> dict:
    """Une ligne « articulation » (voir FORMAT). TypeError si les réglages ne se lisent pas."""
    propres: dict[str, dict[str, str]] = {}
    for degre, valeurs in (reglages or {}).items():
        propres[str(degre)] = {str(c): str(v).strip() for c, v in valeurs.items() if str(v).strip()}
    return {**({"repere": deepcopy(repere)} if repere is not None else {}),
            "nom": str(nom), "actif": bool(actif), "genre": str(genre), "a": str(a), "b": str(b),
            "axe": str(axe), "blocage": str(blocage).strip(), "reglages": {d: v for d, v in propres.items() if v}}


def degres(genre: str) -> tuple[str, ...]:
    """Lignes de réglages du genre : ses degrés libres, ou « ressort »."""
    return (CLE_RESSORT,) if genre == RESSORT else LIBRES[genre][1]


def champs(genre: str) -> tuple[str, ...]:
    """Colonnes de réglages du genre."""
    return CHAMPS_RESSORT if genre == RESSORT else CHAMPS


def valeurs(ligne: dict, degre: str) -> dict[str, float]:
    """Valeurs du degré, zéro si vide. ValueError si l'une n'est pas un nombre."""
    donnees = ligne["reglages"].get(degre, {})
    return {c: nombre(donnees[c]) if donnees.get(c) else 0.0 for c in champs(ligne["genre"])}


def _motifs_degre(ligne: dict, degre: str) -> list[str]:
    """Valeurs hors domaine d'un degré (AR4)."""
    v = valeurs(ligne, degre)
    if ligne["genre"] == RESSORT:
        motifs = []
        if v["masse"] <= 0:
            motifs.append(tr("la masse du ressort doit être positive."))
        if min(v["raideur"], v["amortissement"]) < 0 or not (v["raideur"] or v["amortissement"]):
            motifs.append(tr("donnez une raideur ou un amortissement positif."))
        return motifs
    motifs = []
    if min(v["raideur"], v["amortissement"], v["raideur_butee"], v["frottement"]) < 0:
        motifs.append(tr("{degre} : raideurs, amortissement et frottement ne peuvent pas être négatifs.").format(
            degre=degre))
    if v["min"] > 0 or v["max"] < 0:
        motifs.append(tr("{degre} : la butée basse est négative, la butée haute positive.").format(degre=degre))
    if (v["min"] or v["max"] or v["frottement"]) and not v["raideur_butee"]:
        motifs.append(tr("{degre} : une butée ou un frottement demande une raideur de butée.").format(degre=degre))
    return motifs


def problemes(lignes, corps: dict[str, str], bloques=(), entraines=()) -> list[str]:
    """Motifs de refus des lignes actives, préfixés par leur nom.

    `corps` : {point en minuscules: corps rigide} (DC17) ; `bloques` : points
    bloqués dans les trois translations ; `entraines` : points sans masse propre.
    """
    motifs = []
    for l in lignes:
        dits: list[str] = []
        if l["genre"] not in GENRES:
            motifs.append(tr("{nom} : articulation « {genre} » inconnue.").format(nom=l["nom"], genre=l["genre"]))
            continue
        if not l["actif"]:
            continue
        a, b = l["a"].lower(), l["b"].lower()
        if not a or not b or a == b:
            dits.append(tr("choisissez deux points différents."))
        else:
            sans = [n for n in (l["a"], l["b"]) if n.lower() not in corps]
            if l["genre"] == RESSORT:                                             # AR2
                fixes = {n.lower() for n in bloques}
                libres = [n for n in sans if n.lower() not in fixes]
                if libres:
                    dits.append(tr("« {point} » n'appartient à aucun corps rigide /RBODY actif et n'est pas "
                                   "bloqué.").format(point=libres[0]))
                elif len(sans) == 2:
                    dits.append(tr("un des deux points doit appartenir à un corps rigide."))
            elif sans:
                dits.append(tr("« {point} » n'appartient à aucun corps rigide /RBODY actif. Pour articuler sur le "
                               "bâti, bloquez les degrés voulus du point maître.").format(point=sans[0]))
            if not sans and corps[a] == corps[b]:
                dits.append(tr("les deux points appartiennent au même corps rigide."))
        if l["axe"] not in ("X", "Y", "Z"):
            dits.append(tr("axe « {axe} » inconnu.").format(axe=l["axe"]))
        try:
            rp.base(l.get("repere"))
            for degre in degres(l["genre"]):
                dits += _motifs_degre(l, degre)
            blocage = nombre(l["blocage"]) if l["blocage"] else 0.0
            if blocage < 0:
                dits.append(tr("la raideur de blocage ne peut pas être négative."))
            if l["genre"] == ELASTIQUE and not any(
                    valeurs(l, d)["raideur"] or valeurs(l, d)["amortissement"] for d in degres(ELASTIQUE)):
                dits.append(tr("donnez au moins une raideur ou un amortissement."))
            legers = {n.lower() for n in entraines} & {a, b}
            if l["genre"] not in (RESSORT, ELASTIQUE) and legers and not blocage:       # AR4
                dits.append(tr("un point entraîné n'a pas de masse propre : donnez la raideur de blocage."))
        except ValueError as erreur:
            dits.append(str(erreur))
        motifs += [f"{l['nom']} : {d}" for d in dits]
    return motifs


def maitres_articules(lignes, rigides) -> dict[str, str]:
    """AR6. {point maître en minuscules: nom de son /RBODY} des points cités par une articulation active."""
    maitres = {r["reference"].lower(): r["nom"] for r in rigides if r["actif"] and r["genre"] == "RBODY"}
    cites = {l[c].lower() for l in lignes if l["actif"] and l["genre"] != RESSORT for c in ("a", "b")}
    return {n: corps for n, corps in maitres.items() if n in cites}


def axes_locaux(ligne: dict) -> np.ndarray:
    """Axes X, Y, Z locaux de l'articulation, en lignes : X est l'axe choisi (AR3)."""
    i = "XYZ".index(ligne["axe"])
    return np.roll(rp.base(ligne.get("repere")), -i, axis=0)


def _repere(ligne: dict) -> dict:
    """Ligne attendue par Reperes : trois points O, Y, Z du repère local (liste, RL6)."""
    _, y, z = axes_locaux(ligne)
    return {"genre": ligne["genre"], "repere": [[0.0, 0.0, 0.0], y.tolist(), z.tolist()]}


def geometrie(ligne: dict, xyz_a, xyz_b, tolerance: float) -> tuple[list[str], list[str]]:
    """(refus, remarques) sur la position des deux points, à `tolerance` près (mm)."""
    ecart = np.asarray(xyz_b, float) - np.asarray(xyz_a, float)
    if ligne["genre"] == RESSORT:
        if np.linalg.norm(ecart) <= tolerance:
            return [tr("{nom} : les deux points sont confondus, le ressort n'a pas de direction.").format(
                nom=ligne["nom"])], []
        return [], []
    # Un écart le long de l'axe est admis s'il est aussi une translation ou une rotation de cet axe.
    if ligne["genre"] in (PIVOT, CYLINDRIQUE, GLISSIERE):
        x = axes_locaux(ligne)[0]
        ecart = ecart - np.dot(ecart, x) * x
    distance = float(np.linalg.norm(ecart))
    if distance <= tolerance:
        return [], []
    return [], [tr("{nom} : les deux points sont décalés de {d} mm hors de l'axe. RADIOSS conseille des points "
                   "confondus.").format(nom=ligne["nom"], d=f"{distance:.4g}")]


def cartes(ligne: dict, reperes) -> tuple[str, list[str]]:
    """(mot-clé de la /PROP, ses lignes après le titre) (AR1, AR3, AR4)."""
    entier = "{:10}".format
    if ligne["genre"] == RESSORT:
        v = valeurs(ligne, CLE_RESSORT)
        return "TYPE4", [
            "#               Mass                                 sens_ID    Isflag     Ileng",
            reel(v["masse"]) + " " * 30 + entier(0) * 3,
            "#                 K1                  C1                  A1                  B1                  D1",
            reel(v["raideur"]) + reel(v["amortissement"]) + reel(0) * 3,
            "#fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                    delta_min           delta_max",
            entier(0) * 5 + " " * 10 + reel(0) * 2,
            "#                 F1                  E1             Ascale1             Hscale1",
            reel(0) * 4]
    numero, libres = LIBRES[ligne["genre"]]
    skew = reperes.identifiant(_repere(ligne))
    lignes = ["#     Type                  Kn                 ScF                  Cr   sens_ID  Skew_ID1  Skew_ID2",
              entier(numero) + reel(ligne["blocage"] or 0) + reel(0) * 2 + entier(0) + entier(skew) * 2]
    for degre in libres:
        v = valeurs(ligne, degre)
        butees = [math.radians(v[c]) if degre[0] == "R" else v[c] for c in ("min", "max")]
        lignes += [f"# {degre} :        K    fct_ID               min                 max     Icomb",
                   reel(v["raideur"]) + entier(0) + reel(butees[0]) + reel(butees[1]) + entier(0),
                   f"# {degre} :        C    fct_ID", reel(v["amortissement"]) + entier(0),
                   f"# {degre} :       Kf                  Ff    fct_ID",
                   reel(v["raideur_butee"]) + reel(v["frottement"]) + entier(0)]
    return "TYPE45", lignes
