# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_fichier_modele.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 3.6 (2026-12-24, format 9 des repères O, X, Y, MF17) ; 3.5 (2026-12-22, format 8 des articulations, MF16) ; 3.4 (2026-12-21, maillage par pièce) ; 3.3 (2026-12-21, rotations RBODY) ; 3.2 (2026-12-21, mouvements imposés) ; 3.1 (2026-12-21, repères cartésiens fixes) ; 2.2 (sélections liées au maillage) ; 2.1 (calcul et sélections à réparer) ; 2.0 (identités persistantes MF14) ; 1.5 (2026-12-20 : sélections de points CAO et de pièces entières, MF13) ; 1.4 (2026-12-19 : clé « definitions » de l'onglet Modèle, MF12) ; 1.3 (2026-12-19 : recalage des faces des lignes de balayage, MF11, arbre de construction) ; 1.2 (2026-12-19 : recalage des faces des liaisons, MF10, lot M5) ; 1.1 (2026-12-19 : recalage des faces sources des hexas, MF9, lot M6a) ; 1.0 (2026-12-19 : chantier mailleur, lot M2, MF1–MF8)
================================================================================

ROLE DU MODULE
--------------
Le FICHIER MODÈLE SIMULHUB (extension .shm par défaut), « à la .pmx » (choix
de Louis du 2026-12-19). C'est la vérité du pré-traitement d'une CAO :
  - la CAO source (chemin relatif, taille, empreinte) ;
  - les SÉLECTIONS NOMMÉES : des listes de faces CAO, chacune avec un point
    de repère pris SUR la face (« recette » rejouée quand la CAO change) ;
  - plus tard (lots M3, M4) : réglages de maillage, lien avec les blocs du
    .rad régénérés.

Ce module ne connaît ni Qt, ni Gmsh, ni VTK (bibliothèque standard, plus la
Geometrie de hub_geometrie pour le recalage). Il est testé sans Gmsh.

PLACE DANS L'ARCHITECTURE
-------------------------
    coeur/hub_core.py              chemin du fichier modèle (I25, hub_config.ini)
    mailleur/hub_geometrie.py      géométrie lue, repère d'une face (GT8)
    mailleur/hub_fichier_modele.py CE MODULE : contenu, lecture, écriture, recalage
    bureau/hub_gui_geometrie.py    sous-onglet CAO : sélections nommées, Enregistrer

FORMAT (JSON UTF-8, lisible et comparable ligne à ligne)
------
    {"format": "simulhub-modele", "version_format": 1,
     "ecrit_par": "SimulHub 7.5", "date": "2026-12-19T15:30:00",
     "cao": {"chemin": "../geometrie/bride.step", "taille": 123456,
             "empreinte": "sha1:…"},
     "selections": [{"nom": "Encastrement",
                     "faces": [{"face": 5, "genre": "Cylinder",
                                "point": [x, y, z]}],
                     "points": [{"sommet": 12, "point": [x, y, z]}],     (1.5, si non vide)
                     "pieces": [{"piece": 2, "nom": "Bride"}]}],         (1.5, si non vide)
     "maillage": {}, "definitions": {}}

INVARIANTS
----------
MF1 ÉCRITURE ENCADRÉE (fin de la lecture seule, décision de Louis du
    2026-12-19, contexte_projet.md v6.6) : `ecrire` n'écrit que le fichier
    modèle, sur demande, par un fichier temporaire voisin renommé à la fin,
    puis RELIT le fichier et le compare à ce qui devait être écrit
    (ErreurModele sinon). Il crée le dossier parent si besoin, rien d'autre.
MF2 REFUS SI LE FICHIER A CHANGÉ : un modèle lu garde l'empreinte du fichier
    tel qu'il était ; `ecrire` refuse (ErreurModele) si le fichier sur le
    disque n'est plus celui-là (modifié par un autre SimulHub, une autre
    personne, un outil). Un modèle neuf refuse d'écraser un fichier existant.
MF3 CHEMIN DE LA CAO RELATIF au dossier du fichier modèle (« / ») : on peut
    copier ou déplacer l'étude entière. Absolu seulement si aucun chemin
    relatif n'existe (autre lecteur sous Windows).
MF4 EMPREINTE DE LA CAO = sha1 du contenu (« sha1:<hex> ») et taille. Une
    date de fichier ne suffit pas : une copie change la date sans changer la
    CAO.
MF5 NOMS DE SÉLECTION : non vides après retrait des espaces, uniques sans
    tenir compte de la casse (ils deviendront des titres de /GRNOD et /SURF,
    lot M4), 80 caractères au plus. ErreurModele sinon, avec le nom fautif.
MF6 Une sélection garde l'ordre de ses faces, sans doublon. Chaque face porte
    son numéro CAO (GT2), son genre et son point de repère (GT8).
MF7 RECALAGE (`recaler`) : quand la géométrie relue ne reconnaît plus une
    face (numéro absent, genre différent ou repère trop loin), la face est
    cherchée par son repère (face la plus proche, même genre, à moins de la
    tolérance). Trouvée : renumérotée ; sinon : PERDUE, retirée et signalée.
    Rien n'est jamais perdu en silence.
MF9 (1.1) Les faces SOURCES des hexas (clé « hexas » des réglages de
    maillage, MC12 de hub_maillage_cao : dictionnaires face/genre/point)
    sont recalées comme les sélections, sous le nom NOM_HEXAS dans le
    rapport de recalage.
MF10 (1.2) Les deux faces de chaque LIAISON (clé « liaisons » des réglages,
    MC16) sont recalées de même. Une liaison dont une face est perdue est
    retirée (et signalée, comme toute face perdue).
MF11 (1.3) Les faces de départ de chaque LIGNE DE BALAYAGE (clé
    « balayages », MC18) sont recalées de même, sous le nom de la ligne ;
    une ligne qui perd toutes ses faces reste (vide), à refaire ou
    supprimer dans l'arbre. Le format du fichier ne change pas : les
    réglages de maillage sont un dictionnaire libre (MF8), et les anciennes
    clés (hexas…) sont converties à la lecture (MC18).
MF12 (1.4) DÉFINITIONS DU MODÈLE (clé « definitions », onglet Modèle :
    matériaux, conditions, contacts, mailleur/hub_definitions_cao). Elles
    citent les pièces par leur numéro de volume et les sélections par leur
    nom : `renommer` et `supprimer` d'une sélection les mettent à jour
    (par l'onglet). Le format ne change pas (VERSION_FORMAT 1) : un
    SimulHub plus ancien garde la clé telle quelle (MF8).
MF13 (1.5, demande de Louis) Une sélection nommée peut aussi tenir des
    POINTS CAO (sommets, numéro + coordonnées) et des PIÈCES ENTIÈRES
    (numéro de volume + nom), mêlés à ses faces. Recalage : un point est
    retrouvé par ses coordonnées (sommet le plus proche, même tolérance que
    MF7) ; une pièce par son numéro si le nom concorde, sinon par son nom.
    Les clés « points » et « pieces » ne sont écrites que non vides : un
    fichier sans elles reste identique. Format inchangé (1) ; un SimulHub
    plus ancien (avant 7.5, jamais publié avec le mailleur) les perdrait.
MF14 (2.0) Identités des pièces : le format 2 écrit les UUID dans les
    sélections, matériaux, conditions et rôles de contact. Les numéros
    positifs ne sont que la projection courante ; les négatifs sont des
    références orphelines, gardées pour réparation. Format 1 migré à la
    lecture CAO, jamais par simple rapprochement de nom.
MF15 (3.0) Identités des faces et sommets : signatures, UUID des pièces
    parentes et références perdues conservées. Les correspondances ambiguës
    sont refusées. Les règles de maillage perdues restent à réparer.
MF16 (3.5, M6) Le format 8 n'est écrit que si l'étude a des articulations ou
    des points entraînés (DC17, DC18). Les autres études gardent leur format.
MF17 (3.6) Le format 9 n'est écrit que si un repère local est défini par O, X, Y
    (RL6). Un SimulHub plus ancien refuse alors le fichier au lieu de mal lire
    les axes. Les repères O, Y, Z déjà enregistrés gardent leur format.
MF8 VERSION DU FORMAT : un fichier d'un autre `format` ou d'une
    `version_format` plus récente est refusé à la lecture (ErreurModele),
    jamais lu à moitié. Les clés inconnues sont gardées telles quelles
    (`autres`) et réécrites : un SimulHub plus ancien ne détruit pas ce
    qu'un plus récent a ajouté.
================================================================================
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from coeur.hub_langue import tr
from mailleur import hub_identite_cao as ic
from mailleur.hub_calcul import Calcul, ROTATIONS

__version__ = "3.6"

NOM_HEXAS = "Hexas"                      # MF9 : nom des sources dans le rapport de recalage
NOM_LIAISON = "Liaison {numero}"         # MF10 : nom d'une liaison dans le rapport

FORMAT = "simulhub-modele"
FORMAT_IDENTITES = 3
FORMAT_REPERES = 4
FORMAT_MOUVEMENTS = 5
FORMAT_ROTATIONS = 6
FORMAT_PIECES = 7  # maillage par pièce
FORMAT_ARTICULATIONS = 8  # articulations et points entraînés (MF16)
VERSION_FORMAT = 9  # repères locaux O, X, Y (MF17)
LONGUEUR_NOM_MAX = 80                     # MF5
# MF7 : tolérance du repère, en fraction de la diagonale de la géométrie.
TOLERANCE_RELATIVE = 1e-3


class ErreurModele(Exception):
    """Fichier modèle illisible, invalide, ou écriture refusée (MF1, MF2, MF5, MF8)."""


@dataclass
class FaceRetenue:
    """Une face d'une sélection (MF6)."""
    face: int
    genre: str = ""
    point: tuple[float, float, float] | None = None
    signature: str = ""
    parents: tuple[str, ...] = ()


@dataclass
class PointRetenu:
    """Un point CAO (sommet) d'une sélection (MF13)."""
    sommet: int
    point: tuple[float, float, float] | None = None
    signature: str = ""
    parents: tuple[str, ...] = ()


@dataclass
class PieceRetenue:
    """Une pièce entière d'une sélection (MF13)."""
    piece: int
    nom: str = ""


@dataclass
class SelectionNommee:
    """Sélection nommée : des faces CAO, et (MF13) des points et des pièces (MF5, MF6)."""
    nom: str
    faces: list[FaceRetenue] = field(default_factory=list)
    points: list[PointRetenu] = field(default_factory=list)
    pieces: list[PieceRetenue] = field(default_factory=list)
    a_revoir: bool = False
    noeuds: list[int] = field(default_factory=list)
    elements: list[int] = field(default_factory=list)
    empreinte_maillage: str = ""
    faces_perdues: list[FaceRetenue] = field(default_factory=list)
    points_perdus: list[PointRetenu] = field(default_factory=list)

    def a_reparer(self):
        return bool(self.a_revoir or self.faces_perdues or self.points_perdus or any(p.piece < 0 for p in self.pieces))

    def detail_reparation(self):
        lignes = []
        if self.faces_perdues:
            lignes.append(tr("Anciennes faces non reconnues : {ids}.").format(ids=", ".join(str(f.face) for f in self.faces_perdues)))
        if self.points_perdus:
            lignes.append(tr("Anciens points non reconnus : {ids}.").format(ids=", ".join(str(p.sommet) for p in self.points_perdus)))
        if any(p.piece < 0 for p in self.pieces):
            lignes.append(tr("Pièces non reconnues : {noms}.").format(noms=", ".join(p.nom or str(p.piece) for p in self.pieces if p.piece < 0)))
        if self.a_reparer():
            lignes.append(tr("Choisissez la cible correcte dans la vue 3D, puis remplacez la sélection."))
        return "\n".join(lignes)

    def de_maillage(self):
        return bool(self.noeuds or self.elements)

    def definir_maillage(self, noeuds, elements, empreinte):
        self.noeuds, self.elements = sorted(set(noeuds)), sorted(set(elements))
        self.empreinte_maillage = empreinte if self.de_maillage() else ""

    def verifier_maillage(self, empreinte):
        if self.de_maillage() and (not empreinte or self.empreinte_maillage != empreinte):
            raise ValueError(tr("Maillage différent pour « {nom} ». Remplacez cette sélection.").format(nom=self.nom))

    def cibles(self):
        return (self.numeros(), [p.point for p in self.points if p.point is not None],
                self.volumes(), self.noeuds, self.elements)

    def numeros(self) -> list[int]:
        """Numéros CAO des faces, dans l'ordre."""
        return [f.face for f in self.faces]

    def sommets(self) -> list[int]:
        """Numéros CAO des points (MF13)."""
        return [p.sommet for p in self.points]

    def volumes(self) -> list[int]:
        """Numéros des pièces entières (MF13)."""
        return [p.piece for p in self.pieces]

    def vide(self) -> bool:
        """Ni face, ni point, ni pièce."""
        return not (self.faces or self.points or self.pieces or self.de_maillage())

    def resume(self) -> str:
        """« 3 faces, 1 point, 2 pièces » (sans les zéros)."""
        morceaux = []
        for n, un, plusieurs in ((len(self.faces), tr("{n} face"), tr("{n} faces")),
                                 (len(self.points), tr("{n} point"), tr("{n} points")),
                                 (len(self.pieces), tr("{n} pièce"), tr("{n} pièces")),
                                 (len(self.noeuds), tr("{n} nœud"), tr("{n} nœuds")),
                                 (len(self.elements), tr("{n} élément"), tr("{n} éléments"))):
            if n:
                morceaux.append((un if n == 1 else plusieurs).format(n=n))
        return ", ".join(morceaux) or tr("vide")


@dataclass
class ModeleSimulHub:
    """Contenu d'un fichier modèle (voir FORMAT)."""
    chemin: Path                           # le fichier .shm lui-même
    cao: Path                              # chemin absolu de la CAO
    cao_taille: int = 0
    cao_empreinte: str = ""
    selections: list[SelectionNommee] = field(default_factory=list)
    maillage: dict = field(default_factory=dict)
    definitions: dict = field(default_factory=dict)     # MF12 : onglet Modèle (hub_definitions_cao)
    autres: dict = field(default_factory=dict)          # MF8
    # MF2 : empreinte du fichier .shm tel qu'il a été lu ("" = modèle neuf).
    empreinte_lue: str = ""
    # MF14 : None = ancien format non encore migré. Le registre associe UUID
    # et tag courant, positif (ou 0), ou négatif pour une identité orpheline.
    identites: list[dict] | None = None
    identites_empreinte: str = ""
    identites_gmsh: str = ""
    calcul: Calcul = field(default_factory=Calcul)

    def renommer_cible(self, ancien, nouveau):
        """Les chargements suivent les sélections et points de référence."""
        for c in self.calcul.charges + self.calcul.suivis:
            if c.get("famille") != "INTER" and c["selection"].lower() == ancien.lower():
                c["selection"] = nouveau
            if c.get("famille") == "SECTIO":
                if c["cote"].lower() == ancien.lower():
                    c["cote"] = nouveau
                c["repere_section"] = [nouveau if n.lower() == ancien.lower() else n for n in c["repere_section"]]

    def renommer_contact(self, ancien, nouveau):
        for s in self.calcul.suivis:
            if s.get("famille") == "INTER" and s["selection"] == ancien:
                s["selection"] = nouveau

    def identite_de_tag(self, tag: int) -> dict | None:
        """Identité projetée sur un tag, y compris les références orphelines."""
        return next((p for p in (self.identites or []) if p["tag"] == tag), None)

    def problemes_identites(self) -> list[str]:
        """Une sélection partiellement orpheline ne peut pas produire de groupe INP."""
        return [tr("Sélection « {nom} » à refaire après perte de faces ou de points.").format(nom=s.nom)
                for s in self.selections if s.a_revoir or s.faces_perdues or s.points_perdus] + [tr("{nom} : pièce « {piece} » non reconnue ; remplacez la sélection.").format(
                    nom=s.nom, piece=p.nom or p.piece)
                for s in self.selections for p in s.pieces if p.piece < 0]

    def problemes_maillage(self, reglages=None):
        """Les raffinements actifs et les règles topologiques doivent être résolus."""
        from mailleur.hub_maillage_cao import ErreurMaillageCAO, ReglagesMaillage, _raffinement_lu
        try:
            if reglages is None:
                reglages = ReglagesMaillage.de_dict(self.maillage)
            if reglages is None:
                return []
            reglages.valider([s.nom for s in self.selections])
        except ErreurMaillageCAO as erreur:
            return [str(erreur)]
        motifs = []
        for r in map(_raffinement_lu, reglages.raffinements):
            selection = self.selection(r["selection"])
            if r["actif"] and (selection is None or selection.a_reparer() or not selection.faces):
                motifs.append(tr("Raffinement sur « {nom} » : une sélection de faces valide est nécessaire.").format(nom=r["selection"]))
        return motifs

    def verifier_cao_chargee(self) -> None:
        """Refuse une sauvegarde/export si la CAO a changé depuis sa lecture."""
        if self.identites is not None and self.identites_empreinte:
            if not self.cao.is_file() or empreinte_fichier(self.cao) != self.identites_empreinte:
                raise ErreurModele(tr("La CAO a changé depuis sa lecture : relisez-la avant de continuer."))


    # --- sélections (MF5, MF6) --------------------------------------------------

    def selection(self, nom: str) -> SelectionNommee | None:
        """Sélection de ce nom (sans la casse), ou None."""
        cle = nom.strip().lower()
        return next((s for s in self.selections if s.nom.lower() == cle), None)

    def nom_libre(self, base: str | None = None) -> str:
        """Premier nom « Sélection n » (ou « <base> n ») pas encore pris."""
        base = base or tr("Sélection")
        n = 1
        while self.selection(f"{base} {n}") is not None:
            n += 1
        return f"{base} {n}"

    def verifier_nom(self, nom: str, sauf: SelectionNommee | None = None) -> str:
        """Nom nettoyé s'il est acceptable (MF5), sinon ErreurModele."""
        propre = " ".join(nom.split())
        if not propre:
            raise ErreurModele(tr("Le nom d'une sélection ne peut pas être vide."))
        if len(propre) > LONGUEUR_NOM_MAX:
            raise ErreurModele(tr("Nom trop long ({n} caractères, {maxi} au plus) : {nom}").format(
                n=len(propre), maxi=LONGUEUR_NOM_MAX, nom=propre))
        deja = self.selection(propre)
        if deja is not None and deja is not sauf:
            raise ErreurModele(tr("Une sélection s'appelle déjà « {nom} ».").format(nom=deja.nom))
        return propre

    def ajouter_selection(self, nom: str, faces: list[FaceRetenue], points=(), pieces=()) -> SelectionNommee:
        """Nouvelle sélection (MF5, MF6, MF13) ; rend la sélection créée."""
        selection = SelectionNommee(self.verifier_nom(nom), _sans_doublon(faces),
                                    _uniques(points, "sommet"), _uniques(pieces, "piece"))
        self.selections.append(selection)
        return selection

    def renommer(self, selection: SelectionNommee, nom: str) -> None:
        """Renomme (MF5)."""
        nouveau = self.verifier_nom(nom, sauf=selection)
        self.renommer_cible(selection.nom, nouveau)
        selection.nom = nouveau

    def remplacer_faces(self, selection: SelectionNommee, faces: list[FaceRetenue], points=None,
                        pieces=None) -> None:
        """Remplace les faces d'une sélection (MF6) et, s'ils sont donnés, ses points et ses pièces (MF13)."""
        selection.faces_perdues.clear()
        if points is not None:
            selection.points_perdus.clear()
        selection.a_revoir = bool(selection.points_perdus)
        selection.definir_maillage([], [], "")
        selection.faces = _sans_doublon(faces)
        if points is not None:
            selection.points = _uniques(points, "sommet")
        if pieces is not None:
            selection.pieces = _uniques(pieces, "piece")

    def supprimer(self, selection: SelectionNommee) -> None:
        """Retire la sélection."""
        self.renommer_cible(selection.nom, "")
        self.selections = [s for s in self.selections if s is not selection]

    # --- CAO (MF4) ---------------------------------------------------------------

    def etat_cao(self) -> str:
        """« identique », « modifiee » ou « absente » : la CAO sur le disque
        comparée à l'empreinte enregistrée (MF4)."""
        if not self.cao.is_file():
            return "absente"
        if not self.cao_empreinte:
            return "identique"
        if self.cao.stat().st_size != self.cao_taille:
            return "modifiee"
        return "identique" if empreinte_fichier(self.cao) == self.cao_empreinte else "modifiee"

    def noter_cao(self) -> None:
        """Enregistre taille et empreinte de la CAO telle qu'elle est (MF4)."""
        self.verifier_cao_chargee()
        self.cao_taille = self.cao.stat().st_size
        self.cao_empreinte = empreinte_fichier(self.cao)

    # --- texte -------------------------------------------------------------------

    def en_dict(self) -> dict:
        """Contenu JSON (voir FORMAT)."""
        try:
            from coeur.hub_version import lire_version
            auteur = f"SimulHub {lire_version()}"
        except Exception:  # noqa: BLE001 — la version n'est qu'une information
            auteur = "SimulHub"
        def contient_reperes(obj):
            if isinstance(obj, dict):
                return (any(k in obj for k in ("signature", "parents", "faces_perdues", "hexas_perdues", "perdue"))
                        or any(contient_reperes(v) for v in obj.values()))
            if isinstance(obj, list):
                return any(contient_reperes(v) for v in obj)
            return False
        local = any(c.get("repere") is not None for c in
                    [*self.definitions.get("conditions", []), *self.calcul.charges])
        mouvement = any(c.get("genre") == "IMPACC" or "debut" in c or "arret" in c
                        for c in self.calcul.charges)
        if any(isinstance(c.get("repere"), dict) for c in
               [*self.definitions.get("conditions", []), *self.definitions.get("articulations", []),
                *self.calcul.charges]):                                          # MF17
            version = VERSION_FORMAT
        elif self.definitions.get("articulations") or any(
                r.get("points") for r in self.definitions.get("rigides", [])):   # MF16
            version = FORMAT_ARTICULATIONS
        elif "par_piece" in self.maillage:
            version = FORMAT_PIECES
        elif (any(c.get("genre") in ROTATIONS for c in self.calcul.charges)
                or any(c.get("genre") == "INIROT" for c in self.definitions.get("conditions", []))):
            version = FORMAT_ROTATIONS
        elif mouvement:
            version = FORMAT_MOUVEMENTS
        elif local:
            version = FORMAT_REPERES
        elif self.identites is not None or contient_reperes(self.maillage) or any(
                s.faces_perdues or s.points_perdus or any(r.signature or r.parents for r in s.faces+s.points)
                for s in self.selections):
            version = FORMAT_IDENTITES
        else:
            version = 1
        donnees = dict(self.autres)
        donnees.update({
            "format": FORMAT, "version_format": version,
            "ecrit_par": auteur, "date": datetime.now().replace(microsecond=0).isoformat(),
            "cao": {"chemin": chemin_relatif(self.cao, self.chemin.parent),
                    "taille": self.cao_taille, "empreinte": self.cao_empreinte},
            "selections": [_selection_en_dict(s) for s in self.selections],
            "maillage": self.maillage,
            "definitions": self.definitions,
            "calcul": self.calcul.en_dict(),
        })
        if self.identites is not None:
            ic.valider_registre(self.identites)
            par_tag = {p["tag"]: p["id"] for p in self.identites}
            try:
                donnees["definitions"] = ic.transformer_definitions(self.definitions, par_tag.__getitem__)
                if "par_piece" in self.maillage:
                    donnees["maillage"] = dict(self.maillage, par_piece={
                        par_tag[int(t)]: v for t, v in self.maillage["par_piece"].items()})
                for selection in donnees["selections"]:
                    for p in selection.get("pieces", []):
                        p["piece"] = par_tag[p["piece"]]
            except KeyError as erreur:
                raise ErreurModele(tr("Référence de pièce sans identité : {piece}").format(piece=erreur)) from erreur
            donnees["identites_cao"] = {"pieces": self.identites, "empreinte": self.identites_empreinte,
                                       "version_gmsh": self.identites_gmsh}
        return donnees


def _arrondi(point) -> list | None:
    return None if point is None else [round(float(v), 9) for v in point]


def _selection_en_dict(s: SelectionNommee) -> dict:
    """Une sélection pour le JSON (MF13 : points et pièces seulement s'il y en a)."""
    donnees = {"nom": s.nom, "faces": [_en_dict(f) for f in s.faces]}
    if s.faces_perdues:
        donnees["faces_perdues"] = [_en_dict(f) for f in s.faces_perdues]
    if s.points_perdus:
        donnees["points_perdus"] = [_point_en_dict(p) for p in s.points_perdus]
    if s.de_maillage():
        donnees.update(noeuds=s.noeuds, elements=s.elements, empreinte_maillage=s.empreinte_maillage)
    if s.a_revoir or s.faces_perdues or s.points_perdus:
        donnees["a_revoir"] = True
    if s.points:
        donnees["points"] = [_point_en_dict(p) for p in s.points]
    if s.pieces:
        donnees["pieces"] = [{"piece": p.piece, "nom": p.nom} for p in s.pieces]
    return donnees


def _uniques(elements, cle: str) -> list:
    """Sans doublon (même numéro), dans l'ordre (MF13)."""
    vus: set[int] = set()
    rendu = []
    for e in elements:
        if getattr(e, cle) not in vus:
            vus.add(getattr(e, cle))
            rendu.append(e)
    return rendu


def _sans_doublon(faces: list[FaceRetenue]) -> list[FaceRetenue]:
    vues: set[int] = set()
    rendu = []
    for f in faces:
        if f.face not in vues:
            vues.add(f.face)
            rendu.append(f)
    return rendu


# =============================================================================
# Fichiers (MF1–MF4, MF8)
# =============================================================================

def empreinte_fichier(chemin: str | Path) -> str:
    """« sha1:<hex> » du contenu (MF4), lu par morceaux (grosses CAO)."""
    h = hashlib.sha1()
    with open(chemin, "rb") as flux:
        for morceau in iter(lambda: flux.read(1 << 20), b""):
            h.update(morceau)
    return "sha1:" + h.hexdigest()


def chemin_relatif(cible: Path, depuis: Path) -> str:
    """Chemin de `cible` vu de `depuis`, en « / » (MF3) ; absolu si impossible."""
    try:
        return Path(os.path.relpath(Path(cible).resolve(), Path(depuis).resolve())).as_posix()
    except ValueError:                     # autre lecteur sous Windows
        return Path(cible).resolve().as_posix()


def nouveau(chemin: str | Path, cao: str | Path) -> ModeleSimulHub:
    """Modèle neuf, pas encore écrit, pour la CAO `cao` (empreinte notée)."""
    modele = ModeleSimulHub(chemin=Path(chemin), cao=Path(cao).resolve())
    if modele.cao.is_file():
        modele.noter_cao()
    return modele


def lire(chemin: str | Path) -> ModeleSimulHub:
    """Lit un fichier modèle (MF8) ; ErreurModele s'il est illisible ou invalide."""
    chemin = Path(chemin)
    try:
        brut = chemin.read_bytes()
        donnees = json.loads(brut.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erreur:
        raise ErreurModele(tr("Fichier modèle illisible : {fichier} ({erreur})").format(
            fichier=chemin.name, erreur=erreur)) from erreur
    if not isinstance(donnees, dict) or donnees.get("format") != FORMAT:
        raise ErreurModele(tr("{fichier} n'est pas un fichier modèle SimulHub.").format(fichier=chemin.name))
    version = donnees.get("version_format")
    if type(version) is not int or version not in (1, 2, FORMAT_IDENTITES, FORMAT_REPERES, FORMAT_MOUVEMENTS, FORMAT_ROTATIONS, FORMAT_PIECES,
                                                   FORMAT_ARTICULATIONS, VERSION_FORMAT):
        raise ErreurModele(tr("{fichier} vient d'un SimulHub plus récent (format {version}) : mettez SimulHub à jour.").format(
            fichier=chemin.name, version=version))
    try:
        cao = donnees["cao"]
        chemin_cao = Path(cao["chemin"])
        if not chemin_cao.is_absolute():
            chemin_cao = chemin.parent / chemin_cao
        modele = ModeleSimulHub(chemin=chemin, cao=chemin_cao.resolve(),
                                cao_taille=int(cao.get("taille", 0)),
                                cao_empreinte=str(cao.get("empreinte", "")),
                                maillage=dict(donnees.get("maillage") or {}),
                                definitions=dict(donnees.get("definitions") or {}),
                                calcul=Calcul.lire(donnees.get("calcul", {})),
                                empreinte_lue="sha1:" + hashlib.sha1(brut).hexdigest())
        convertir = int
        if version == 2 or (version >= 3 and "identites_cao" in donnees):
            registre = donnees["identites_cao"]
            modele.identites = registre["pieces"]
            if not isinstance(modele.identites, list):
                raise ValueError("registre des identités CAO invalide")
            ic.valider_registre(modele.identites)
            modele.identites_empreinte = str(registre["empreinte"])
            modele.identites_gmsh = str(registre["version_gmsh"])
            convertir = {p["id"]: p["tag"] for p in modele.identites}.__getitem__
            modele.definitions = ic.transformer_definitions(modele.definitions, convertir)
        if "par_piece" in modele.maillage:
            from mailleur.hub_maillage_cao import ReglagesMaillage, ErreurMaillageCAO
            params = modele.maillage["par_piece"]
            if not isinstance(params, dict):
                raise ValueError("par_piece")
            modele.maillage["par_piece"] = {str(convertir(t)): v for t, v in params.items()}
            try:
                ReglagesMaillage.de_dict(modele.maillage)
            except ErreurMaillageCAO as erreur:
                raise ValueError(str(erreur)) from erreur
        for s in donnees.get("selections", []):
            faces = [_de_dict(f) for f in s.get("faces", [])]
            points = [_point_de_dict(p) for p in s.get("points", [])]
            pieces = [PieceRetenue(convertir(p["piece"]), str(p.get("nom", ""))) for p in s.get("pieces", [])]
            selection = modele.ajouter_selection(str(s["nom"]), faces, points, pieces)
            selection.faces_perdues = [_de_dict(f) for f in s.get("faces_perdues", [])]
            selection.points_perdus = [_point_de_dict(p) for p in s.get("points_perdus", [])]
            selection.a_revoir = bool(s.get("a_revoir", False) or selection.faces_perdues or selection.points_perdus)
            for cle in ("noeuds", "elements"):
                ids = s.get(cle, [])
                if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids):
                    raise ValueError(tr("Identifiants de maillage invalides."))
            selection.definir_maillage(s.get("noeuds", []), s.get("elements", []), str(s.get("empreinte_maillage", "")))
    except ErreurModele:
        raise
    except (KeyError, TypeError, ValueError) as erreur:
        raise ErreurModele(tr("Fichier modèle abîmé : {fichier} ({erreur})").format(
            fichier=chemin.name, erreur=erreur)) from erreur
    connues = {"format", "version_format", "ecrit_par", "date", "cao", "selections", "maillage", "definitions", "identites_cao", "calcul"}
    modele.autres = {k: v for k, v in donnees.items() if k not in connues}
    return modele


def ecrire(modele: ModeleSimulHub) -> Path:
    """Écrit le fichier modèle (MF1, MF2) ; rend son chemin.

    Refuse si le fichier a changé depuis la lecture, ou si un modèle neuf
    écraserait un fichier existant. Met à jour `empreinte_lue`."""
    modele.verifier_cao_chargee()
    if modele.identites is not None and modele.cao.is_file():
        modele.noter_cao()
    chemin = modele.chemin
    if chemin.exists():
        actuelle = empreinte_fichier(chemin)
        if actuelle != modele.empreinte_lue:
            raise ErreurModele(tr("{fichier} a changé sur le disque depuis son ouverture : rien n'est écrit. Rouvrez-le.").format(
                fichier=chemin.name) if modele.empreinte_lue else
                tr("{fichier} existe déjà : rien n'est écrit. Ouvrez-le plutôt.").format(fichier=chemin.name))
    texte = json.dumps(modele.en_dict(), ensure_ascii=False, indent=2) + "\n"
    octets = texte.encode("utf-8")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.name + ".tmp")
    try:
        temporaire.write_bytes(octets)
        os.replace(temporaire, chemin)
    finally:
        if temporaire.exists():
            temporaire.unlink()
    if chemin.read_bytes() != octets:                                  # MF1 : contrôle
        raise ErreurModele(tr("Contrôle après écriture échoué : {fichier}").format(fichier=chemin.name))
    modele.empreinte_lue = "sha1:" + hashlib.sha1(octets).hexdigest()
    return chemin


# =============================================================================
# Recalage sur une géométrie relue (MF7)
# =============================================================================

@dataclass
class Recalage:
    """Ce que `recaler` a changé, pour le dire à l'utilisateur."""
    renumerotees: list[tuple[str, int, int]] = field(default_factory=list)   # (sélection, avant, après)
    perdues: list[tuple[str, int]] = field(default_factory=list)             # (sélection, face)
    remarques: list[str] = field(default_factory=list)                       # MF13 : points et pièces
    identites_modifiees: bool = False                                       # MF14 : migration / recalage

    def vide(self) -> bool:
        """Rien n'a changé."""
        return not self.renumerotees and not self.perdues and not self.remarques


def _groupes_signatures(reperes, attribut):
    groupes = {}
    for r in reperes:
        if r.signature:
            groupes.setdefault((r.signature, r.parents), set()).add(getattr(r, attribut))
    return groupes


def recaler(modele: ModeleSimulHub, geometrie) -> Recalage:
    """MF15. Signatures d'entités et UUID propriétaires, sans recherche de
    proximité sur une CAO modifiée. Les références perdues restent visibles
    pour réparation explicite ; elles ne servent jamais à produire un groupe.
    """
    import numpy as np
    from mailleur.hub_geometrie import distances_points_triangles
    mini, maxi = geometrie.boite()
    tolerance = max(float(np.linalg.norm(maxi - mini)) * TOLERANCE_RELATIVE, 1e-9)
    empreinte = empreinte_fichier(modele.cao) if modele.cao.is_file() else ""
    identique = bool(empreinte and empreinte == (modele.identites_empreinte or modele.cao_empreinte))
    tags_fiables = bool(identique and modele.identites_gmsh and modele.identites_gmsh == geometrie.version_gmsh)
    rendu = Recalage()
    _recaler_identites(modele, geometrie, rendu)
    signatures = {tag: ic.signature_face(geometrie, tag) for tag in geometrie.faces}
    par_signature = {}
    for tag, sig in signatures.items():
        if sig:
            par_signature.setdefault(sig, []).append(tag)
    parents = {tag: _parents(geometrie, [tag], modele) for tag in geometrie.faces}
    # Inventaire des anciens repères encore actifs, pour détecter les fusions
    # même lorsque les deux anciennes faces appartiennent à deux sélections.
    anciennes_faces = [f for s in modele.selections for f in s.faces]
    for h in modele.maillage.get("hexas", []):
        try:
            anciennes_faces.append(_de_dict(h if isinstance(h, dict) else {"face": h}))
        except (KeyError, TypeError, ValueError):
            pass
    for b in modele.maillage.get("balayages", []):
        for f in b.get("faces", []):
            try:
                anciennes_faces.append(_de_dict(f))
            except (KeyError, TypeError, ValueError):
                pass
    for l in modele.maillage.get("liaisons", []):
        for cote in ("a", "b"):
            if cote in l and not l[cote].get("perdue", False):
                try:
                    anciennes_faces.append(_de_dict(l[cote]))
                except (KeyError, TypeError, ValueError):
                    pass
    anciens = _groupes_signatures(anciennes_faces, "face")

    def candidat_face(f):
        def compatible(t):
            return (not f.genre or geometrie.faces[t].genre == f.genre) and (not f.parents or parents[t] == f.parents)
        if f.signature:
            candidats = [t for t in par_signature.get(f.signature, ()) if compatible(t)]
            if tags_fiables and f.face in candidats:
                return f.face
            # Aucune fusion automatique de deux entités anciennes.
            if len(anciens.get((f.signature, f.parents), ())) > 1:
                return None
        elif identique and f.point is not None:
            # Migration v1/v2 : même fichier seulement, et repère non ambigu.
            rangs = np.arange(len(geometrie.triangles))
            d = distances_points_triangles(np.asarray(f.point, float), geometrie.points[geometrie.triangles[rangs]])
            candidats = [int(t) for t in np.unique(geometrie.faces_triangles[rangs[d <= tolerance]])
                         if compatible(int(t))]
        else:
            return None
        return candidats[0] if len(candidats) == 1 else None

    destinations = {}
    for f in anciennes_faces:
        tag = candidat_face(f)
        if tag is not None:
            destinations.setdefault(tag, set()).add(f.face)

    def recaler_liste(nom, faces):
        associes = [(f, candidat_face(f)) for f in faces]
        gardees, perdues = [], []
        quantites = {}
        for _, tag in associes:
            if tag is not None:
                quantites[tag] = quantites.get(tag, 0) + 1
        for f, tag in associes:
            if tag is None or quantites[tag] != 1 or len(destinations.get(tag, ())) > 1:
                rendu.perdues.append((nom, f.face))
                perdues.append(f)
                continue
            # Garder le repère initial s'il est signé ; l'OCC peut donner une
            # triangulation différente sans modifier la signature de face.
            repere = f.point if f.signature else geometrie.point_de_face(tag)
            nouveau = FaceRetenue(tag, geometrie.faces[tag].genre,
                                  None if repere is None else tuple(float(v) for v in repere),
                                  signatures[tag], parents[tag])
            if tag != f.face:
                rendu.renumerotees.append((nom, f.face, tag))
            if nouveau != f:
                rendu.identites_modifiees = True
            gardees.append(nouveau)
        return gardees, perdues

    # Sommets : pas de plus proche arbitraire, même dans un assemblage à jeu nul.
    ancien_points = _groupes_signatures([p for s in modele.selections for p in s.points], "sommet")
    tags = np.asarray(geometrie.sommets_tags, dtype=int)
    xyz = np.asarray(geometrie.sommets, dtype=float).reshape(-1, 3)
    def candidat_point(p):
        if p.point is None:
            return None
        dist = np.linalg.norm(xyz - np.asarray(p.point, dtype=float), axis=1)
        seuil = 2e-9 if p.signature else tolerance
        indices = np.flatnonzero(dist <= seuil)
        candidats = []
        for i in indices:
            tag = int(tags[i])
            adj = _parents(geometrie, geometrie.sommets_faces.get(tag, ()), modele)
            if p.parents and p.parents != adj:
                continue
            sign = ic.signature_sommet(geometrie, tag, signatures)
            if p.signature and p.signature != sign:
                continue
            if not p.signature and not identique:
                continue
            candidats.append(PointRetenu(tag, tuple(float(v) for v in xyz[i]), sign, adj))
        if tags_fiables and p.signature:
            meme = [c for c in candidats if c.sommet == p.sommet]
            if len(meme) == 1:
                return meme[0]
        if p.signature and len(ancien_points.get((p.signature, p.parents), ())) > 1:
            return None
        return candidats[0] if len(candidats) == 1 else None

    destinations_points = {}
    candidats_points = {}
    for s in modele.selections:
        for p in s.points:
            q = candidat_point(p)
            candidats_points[id(p)] = q
            if q is not None:
                destinations_points.setdefault(q.sommet, set()).add(p.sommet)

    for selection in modele.selections:
        selection.faces, perdues = recaler_liste(selection.nom, selection.faces)
        selection.faces_perdues.extend(perdues)
        associes = [(p, candidats_points[id(p)]) for p in selection.points]
        points = []
        for p, q in associes:
            if (q is None or len(destinations_points.get(q.sommet, ())) > 1
                    or sum(1 for _, r in associes if r is not None and r.sommet == q.sommet) != 1):
                selection.points_perdus.append(p)
                rendu.remarques.append(tr("⚠ {selection} : point {point} introuvable, retiré").format(
                    selection=selection.nom, point=p.sommet))
            else:
                if p.sommet != q.sommet:
                    rendu.remarques.append(tr("{selection} : point {avant} devenu point {apres}").format(
                        selection=selection.nom, avant=p.sommet, apres=q.sommet))
                if p != q:
                    rendu.identites_modifiees = True
                points.append(q)
        selection.points = points
        selection.a_revoir |= bool(selection.faces_perdues or selection.points_perdus)

    # Les règles de maillage perdues ne disparaissent plus du modèle. Une
    # ligne active non résolue doit être réparée ou explicitement désactivée.
    def recaler_reglage(nom, ligne, cle="faces", cle_perdues="faces_perdues"):
        try:
            faces = [_de_dict(f if isinstance(f, dict) else {"face": f}) for f in ligne.get(cle, [])]
        except (KeyError, TypeError, ValueError):
            return  # illisible : ReglagesMaillage.de_dict le refusera
        gardees, perdues = recaler_liste(nom, faces)
        ligne[cle] = [_en_dict(f) for f in gardees]
        if perdues:
            ligne.setdefault(cle_perdues, []).extend(_en_dict(f) for f in perdues)

    if modele.maillage.get("hexas"):
        recaler_reglage(NOM_HEXAS, modele.maillage, "hexas", "hexas_perdues")
    for numero, ligne in enumerate(modele.maillage.get("balayages", []), start=1):
        recaler_reglage(ligne.get("nom") or str(numero), ligne)
    for numero, l in enumerate(modele.maillage.get("liaisons", []), start=1):
        try:
            deux = [_de_dict(l[c]) for c in ("a", "b")]
        except (KeyError, TypeError, ValueError):
            continue
        for cote, f in zip(("a", "b"), deux):
            if l[cote].get("perdue", False):
                continue
            gardees, perdues = recaler_liste(NOM_LIAISON.format(numero=numero), [f])
            l[cote] = _en_dict(gardees[0]) if gardees else {**_en_dict(perdues[0]), "perdue": True}
        if not any(l[c].get("perdue") for c in ("a", "b")) and l["a"]["face"] == l["b"]["face"]:
            for cote, f in zip(("a", "b"), deux):
                l[cote] = {**_en_dict(f), "perdue": True}
                rendu.perdues.append((NOM_LIAISON.format(numero=numero), f.face))
    return rendu


def _recaler_identites(modele: ModeleSimulHub, geometrie, rendu: Recalage) -> None:
    """MF14 : projette toutes les références de pièces en une seule opération.

    Migration v1 : seulement sur CAO inchangée et empreinte connue. Une pièce
    non reconnue conserve sa définition et reçoit une projection négative.
    """
    import uuid

    empreinte = empreinte_fichier(modele.cao) if modele.cao.is_file() else ""
    empreinte_chargee = getattr(geometrie, "empreinte_source", "")
    if empreinte_chargee and empreinte != empreinte_chargee:
        raise ErreurModele(tr("La CAO a changé depuis sa lecture : relisez-la avant de continuer."))
    anciennes = modele.identites
    if anciennes is None:
        actuelles = ic.nouvelles_identites(geometrie)
        # Sans historique, les anciens tags n'ont de sens que sur le même fichier.
        fiable = bool(empreinte and modele.cao_empreinte == empreinte)
        projection = {p["tag"]: p["tag"] for p in actuelles} if fiable else {}
        anciens = {}
        # Même fichier, mais nom incohérent dans une sélection : ne pas deviner.
        for s in modele.selections:
            for p in s.pieces:
                anciens[p.piece] = {"id": str(uuid.uuid4()), "tag": p.piece,
                                     "nom": p.nom, "signature": ""}
                courant = geometrie.pieces.get(p.piece)
                if p.nom and (courant is None or courant.nom != p.nom):
                    projection.pop(p.piece, None)
        rendu.identites_modifiees = True
        if modele.empreinte_lue:
            rendu.remarques.append(tr("Modèle ancien : migration des identités CAO."))
    else:
        anciens = {p["tag"]: p for p in anciennes}
        rapport = ic.reconcilier(anciennes, geometrie, tags_fiables=bool(
            empreinte and empreinte == modele.identites_empreinte
            and geometrie.version_gmsh == modele.identites_gmsh))
        actuelles = rapport["identites"] + [dict(p) for p in anciennes if p["tag"] < 0]
        projection = {p["ancien_tag"]: p["nouveau_tag"] for p in rapport["conservees"]}
        projection.update({p["tag"]: p["tag"] for p in anciennes if p["tag"] < 0})
        for p in rapport["conservees"]:
            if p["ancien_tag"] != p["nouveau_tag"]:
                rendu.remarques.append(tr("Pièce « {nom} » : volume {avant} devenu {apres}.").format(
                    nom=p["nom"], avant=p["ancien_tag"], apres=p["nouveau_tag"]))
        for p in rapport["ambigues"]:
            rendu.remarques.append(tr("⚠ Correspondance CAO ambiguë : volumes {anciens} -> {nouveaux}.").format(
                anciens=p["anciens"], nouveaux=p["nouveaux"]))

    def convertir(tag):
        tag = int(tag)
        if tag not in projection:
            ancien = anciens.get(tag, {"id": str(uuid.uuid4()), "tag": tag,
                                       "nom": str(tag), "signature": ""})
            orpheline = ic.orpheline(actuelles, ancien)
            projection[tag] = orpheline["tag"]
            rendu.remarques.append(tr("⚠ Pièce « {nom} » non reconnue (volume {tag}) : "
                                     "réaffectation nécessaire.").format(nom=ancien["nom"], tag=tag))
        return projection[tag]

    # Ne pas remapper en place : les permutations 1 -> 2, 2 -> 1 sont légales.
    if "par_piece" in modele.maillage:
        modele.maillage["par_piece"] = {str(convertir(t)): v for t, v in modele.maillage["par_piece"].items()}
    definitions = ic.transformer_definitions(modele.definitions, convertir)
    selections = [[PieceRetenue(convertir(p.piece), p.nom) for p in s.pieces]
                  for s in modele.selections]
    # Les anciennes identités sans référence sont également conservées,
    # pour que le rapport ne confonde pas une suppression et une réutilisation.
    if anciennes is not None:
        for tag in rapport["perdues"]:
            if tag not in projection:
                ic.orpheline(actuelles, anciens[tag])
    ic.valider_registre(actuelles)
    rendu.identites_modifiees |= (actuelles != anciennes or empreinte != modele.identites_empreinte
                                  or geometrie.version_gmsh != modele.identites_gmsh)
    modele.identites = actuelles
    modele.identites_empreinte = empreinte
    modele.identites_gmsh = geometrie.version_gmsh
    modele.definitions = definitions
    for s, pieces in zip(modele.selections, selections):
        s.pieces = pieces


def _parents(geometrie, tags, modele):
    # Une signature géométrique reste utile hors import OCC (tests, outils).
    # Ne pas créer de liaison UUID depuis une géométrie dont la provenance
    # n'a pas été vérifiée par le lanceur.
    return ic.parents_faces(geometrie, tags, modele.identites) if modele is not None and geometrie.empreinte_source else ()


def point_retenu(geometrie, sommet: int, modele=None) -> PointRetenu:
    """PointRetenu d'un sommet et son incidence (MF13, IC2)."""
    import numpy as np
    tags = np.flatnonzero(geometrie.sommets_tags == int(sommet))
    if len(tags) != 1:
        return PointRetenu(int(sommet), None)
    xyz = geometrie.sommets[tags[0]]
    return PointRetenu(int(sommet), tuple(float(v) for v in xyz), ic.signature_sommet(geometrie, sommet),
                       _parents(geometrie, geometrie.sommets_faces.get(int(sommet), ()), modele))


def piece_retenue(geometrie, piece: int) -> PieceRetenue:
    """PieceRetenue d'une pièce de `geometrie` (MF13)."""
    trouvee = geometrie.pieces.get(int(piece))
    return PieceRetenue(int(piece), trouvee.nom if trouvee else "")


def _champs_repere(donnees):
    import math
    import uuid
    point = donnees.get("point")
    if point is not None:
        point = tuple(float(v) for v in point)
        if len(point) != 3 or not all(math.isfinite(v) for v in point):
            raise ValueError("repère CAO invalide")
    signature = donnees.get("signature", "")
    parents = donnees.get("parents", [])
    if (not isinstance(signature, str) or not isinstance(parents, (list, tuple))
            or any(not isinstance(p, str) or str(uuid.UUID(p)) != p for p in parents)
            or len(set(parents)) != len(parents)):
        raise ValueError("identité de repère CAO invalide")
    return point, signature, tuple(sorted(parents))


def _de_dict(donnees: dict) -> FaceRetenue:
    """Face repérée, y compris les références du maillage."""
    return FaceRetenue(int(donnees["face"]), str(donnees.get("genre", "")), *_champs_repere(donnees))


def _point_de_dict(donnees):
    return PointRetenu(int(donnees["sommet"]), *_champs_repere(donnees))


def _identite_en_dict(repere):
    donnees = {"point": _arrondi(repere.point)}
    if repere.signature:
        donnees["signature"] = repere.signature
    if repere.parents:
        donnees["parents"] = list(repere.parents)
    return donnees


def _en_dict(face: FaceRetenue) -> dict:
    return {"face": face.face, "genre": face.genre, **_identite_en_dict(face)}


def _point_en_dict(point: PointRetenu) -> dict:
    return {"sommet": point.sommet, **_identite_en_dict(point)}


def face_retenue(geometrie, numero: int, modele=None) -> FaceRetenue:
    """FaceRetenue : signature, repère et identité des pièces parentes."""
    face = geometrie.faces.get(int(numero))
    point = geometrie.point_de_face(int(numero))
    return FaceRetenue(int(numero), face.genre if face else "",
                       None if point is None else tuple(float(v) for v in point),
                       ic.signature_face(geometrie, numero), _parents(geometrie, [numero], modele))
