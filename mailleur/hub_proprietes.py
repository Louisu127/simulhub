# -*- coding: utf-8 -*-
"""SimulHub — hub_proprietes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-27, catalogue documentaire) ; 1.3 (2026-12-26, import de cartes préremplies) ; 1.2 (M8, pyramide linéaire) ; 1.1 (M8, prismes quadratiques) ; 1.0 (2026-12-20)

Réglages /PROP/SOLID du modèle CAO. Utilisé par les fiches du bureau et
l'export natif, sans Qt. Référence : /PROP/TYPE14, Starter 2025.

PS1 Une pièce reçoit au plus une propriété active. Les pièces sans affectation
    conservent les valeurs historiques de l'exporteur.
PS2 La formulation automatique est résolue par volume après maillage.
    Les BRIC20 utilisent Isolid 16. Les prismes sont des BRICK ou BRIC20 dégénérés selon leur ordre.
PS3 Les entiers occupent dix colonnes, les réels vingt. Les bornes de
    suppression géométrique sont distinctes de la rupture du matériau.
PS4 Les textes de saisie restent dans le .shm, les valeurs ne sont converties
    que pour la validation et la génération.
"""
from __future__ import annotations

from coeur.hub_core import ErreurSimulHub
from coeur.hub_langue import marquer, tr
from mailleur.hub_calcul import nombre, reel

__version__ = "1.4"

FORMULATIONS = {
    0: marquer("Automatique selon le maillage"),
    24: marquer("HEPH · 1 point, stabilisation physique"),
    14: marquer("HA8 · intégration complète"),
    17: marquer("H8C · 8 points"),
    16: marquer("BRIC20 · quadratique"),
    1: marquer("Belytschko · viscosité hourglass"),
    2: marquer("Hallquist · viscosité hourglass"),
}
CHOIX = {
    "Isolid": FORMULATIONS,
    "Ismstr": {-1: marquer("Automatique"), 1: marquer("Petites déformations"),
               2: marquer("Grandes déformations, bascule autorisée"),
               4: marquer("Grandes déformations"), 10: marquer("Déformation totale de Lagrange")},
    "Icpre": {-1: marquer("Automatique"), 1: marquer("Pression constante"),
              3: marquer("Matériau compressible")},
    "Itetra4": {3: marquer("Pression nodale moyennée"), 1000: marquer("Linéaire · 1 point")},
    "Itetra10": {2: marquer("Quadratique · pas de temps DT1"), 1000: marquer("Quadratique · 4 points")},
    "Inpts": {0: marquer("Automatique"), 222: "2 × 2 × 2", 333: "3 × 3 × 3"},
}
REELS = {
    "dn": marquer("Amortissement HEPH"),
    "h": marquer("Viscosité hourglass"),
    "qa": marquer("Viscosité quadratique"),
    "qb": marquer("Viscosité linéaire"),
    "Vdef_min": marquer("Rapport V/V₀ minimal"),
    "Vdef_max": marquer("Rapport V/V₀ maximal"),
    "ASP_max": marquer("Élancement maximal"),
    "COL_min": marquer("Seuil de collapse"),
}
DEFAUTS = dict(Isolid=0, Ismstr=-1, Icpre=-1, Itetra4=3, Itetra10=2, Inpts=0,
               dn="0.1", h="0.1", qa="1.1", qb="0.05",
               Vdef_min="0.01", Vdef_max="100", ASP_max="100", COL_min="0.01")


class ErreurPropriete(ErreurSimulHub):
    """Propriété de solide incompatible avec les données du modèle."""


def propriete(nom, pieces=(), reglages=None, actif=True):
    """PS1, PS4. Une affectation partagée par une ou plusieurs pièces."""
    if reglages is None:
        reglages = {}
    if not isinstance(reglages, dict) or set(reglages) - DEFAUTS.keys() or type(actif) is not bool:
        raise ErreurPropriete(tr("Réglages de propriété inconnus ou illisibles."))
    valeurs = {**DEFAUTS, **reglages}
    for cle in REELS:
        if type(valeurs[cle]) not in (str, int, float):
            raise ErreurPropriete(tr("Valeur interdite pour {cle}.").format(cle=cle))
        valeurs[cle] = str(valeurs[cle])
    for cle, options in CHOIX.items():
        if type(valeurs[cle]) is not int or valeurs[cle] not in options:
            raise ErreurPropriete(tr("Valeur interdite pour {cle}.").format(cle=cle))
    return dict(nom=str(nom), pieces=sorted({int(p) for p in pieces}), actif=actif, reglages=valeurs)


def lire_cartes_solides(chemin):
    """Propose seulement les propriétés raccordées, sans modifier le catalogue."""
    from radcoeur.rad_cartes_affectation import propriete_solide
    from radcoeur.rad_cartes_preremplies import ErreurCartes, filtrer, lire
    from radcoeur.rad_unites import ErreurUnites

    try:
        fiches = filtrer(lire(chemin), "propriete")
    except ErreurCartes as erreur:
        raise ErreurPropriete(str(erreur)) from erreur
    lignes = []
    for fiche in fiches:
        try:
            carte = propriete_solide(fiche)
            if carte is None:
                continue
            ligne = propriete(carte.nom, reglages=carte.valeurs)
            verifier(ligne["reglages"])
            lignes.append(ligne)
        except (ValueError, ErreurUnites, ErreurPropriete, OverflowError):
            continue    # fiche documentaire conservée, non proposée à l'affectation
    return lignes


BRIC20 = frozenset((15, 20))


def verifier(reglages, types=None):
    """PS2, PS3. Rend les champs réels validés, en unités du Starter."""
    choix = propriete("", reglages=reglages)["reglages"]
    formulation = choix["Isolid"]
    if types is not None:
        if not types:
            raise ErreurPropriete(tr("Pièce absente du maillage."))
        if BRIC20.intersection(types) and (set(types) - BRIC20 or formulation not in (0, 16)):
            raise ErreurPropriete(tr("BRIC20 exige un volume dédié et Isolid 16 ou automatique."))
        if BRIC20.isdisjoint(types) and formulation == 16:
            raise ErreurPropriete(tr("Isolid 16 exige un maillage BRIC20."))
        if formulation and not set(types).intersection((5, 6, 8, 15, 20)):
            raise ErreurPropriete(tr("Pour les tétraèdres seuls, laissez Isolid automatique et réglez Itetra."))
    valeurs = {}
    for cle in REELS:
        try:
            valeurs[cle] = nombre(choix[cle])
        except ValueError as exc:
            raise ErreurPropriete(f"{cle} · {exc}") from exc
        if valeurs[cle] < 0:
            raise ErreurPropriete(tr("{cle} doit être positif ou nul.").format(cle=cle))
    if formulation in (1, 2) and not 0 < valeurs["h"] < .15:
        raise ErreurPropriete(tr("La viscosité h doit être strictement comprise entre 0 et 0,15."))
    if valeurs["Vdef_min"] >= 1 or (valeurs["Vdef_max"] and valeurs["Vdef_max"] <= 1):
        raise ErreurPropriete(tr("Les seuils V/V₀ doivent encadrer 1. Zéro désactive le seuil."))
    if 0 < valeurs["ASP_max"] < 1 or valeurs["COL_min"] > 1:
        raise ErreurPropriete(tr("ASP_max doit valoir 0 ou au moins 1. COL_min ne doit pas dépasser 1."))
    return valeurs


def types_par_piece(maillage):
    """PS2. Ensemble des topologies de chaque volume, en nombre de nœuds."""
    import numpy as np
    # Sept topologies au plus, potentiellement des milliers de volumes.
    resultat = {}
    for k in np.unique(maillage.elements_types):
        for tag in np.unique(maillage.elements_pieces[maillage.elements_types == k]):
            resultat.setdefault(int(tag), set()).add(int(k))
    return resultat


def problemes(lignes, pieces=None, types_par_piece=None):
    """PS1. Contrôle avant export, avec ou sans maillage disponible."""
    motifs, porteurs = [], {}
    for ligne in lignes:
        if not ligne["actif"]:
            continue
        nom = ligne["nom"]
        if not nom.strip() or len(nom) > 100 or not nom.isprintable() or nom.lstrip().startswith(("/", "#")):
            motifs.append(tr("{nom} : nom de propriété invalide.").format(nom=nom))
        if not ligne["pieces"]:
            motifs.append(tr("{nom} : aucune pièce.").format(nom=nom))
        for tag in ligne["pieces"]:
            if tag in porteurs:
                motifs.append(tr("{nom} : la pièce {tag} utilise déjà « {autre} ».").format(
                    nom=nom, tag=tag, autre=porteurs[tag]))
            porteurs[tag] = nom
            if pieces is not None and tag not in pieces:
                motifs.append(tr("{nom} : pièce {tag} absente de la géométrie.").format(nom=nom, tag=tag))
                continue
            try:
                verifier(ligne["reglages"], None if types_par_piece is None else types_par_piece.get(tag, set()))
            except ErreurPropriete as exc:
                motifs.append(tr("{nom} : pièce {tag} · {erreur}").format(nom=nom, tag=tag, erreur=exc))
    return motifs


def lignes_solide(pid, titre, types, reglages=None):
    """PS2, PS3. Résout les champs dépendants de la formulation sans toucher à la fiche."""
    r = propriete("", reglages=reglages)["reglages"]
    v = verifier(r, types)
    quadratique = not BRIC20.isdisjoint(types)
    solid = r["Isolid"] or (16 if quadratique else 24)
    inpts = (r["Inpts"] or (333 if 20 in types else 222)) if solid in (14, 16) else 0
    options = (solid, r["Ismstr"], "", r["Icpre"] if solid in (14, 17, 24) else 0,
               0 if quadratique else r["Itetra10"], inpts, 0 if quadratique else r["Itetra4"], -1)
    # Conserver le format produit historiquement pour une propriété non personnalisée.
    dn = v["dn"] if solid == 24 or not r["Isolid"] else 0
    h = v["h"] if solid in (1, 2) else 0
    return [f"/PROP/SOLID/{pid}", titre,
            "#   Isolid    Ismstr               Icpre  Itetra10     Inpts   Itetra4    Iframe                  dn",
            "".join(f"{x:>10}" for x in options) + reel(dn),
            "".join(map(reel, (v["qa"], v["qb"], h, 0, 0))),
            "".join(map(reel, (0, v["Vdef_min"], v["Vdef_max"], v["ASP_max"], v["COL_min"]))),
            f"{int(not quadratique):30}"]
