# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_definitions_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.9 (2026-12-25, articulations sur un nœud secondaire, AR6) ; 1.8 (2026-12-22, articulations, points entraînés, DC17–DC18) ; 1.7 (2026-12-22, contacts sur des sélections nommées, DC16) ; 1.6 (2026-12-22, contrôle préalable des matériaux) ; 1.5 (2026-12-21, rotations RBODY) ; 1.4 (2026-12-21, repères cartésiens fixes) ; 1.3 (2026-12-20, contrôle du catalogue avant composition) ; 1.2 (2026-12-20 : propriétés et paramètres locaux) ; 1.1 (2026-12-20 : points de référence et liaisons rigides /RBODY /RBE2 /RBE3, DC10–DC13) ;
          1.0 (2026-12-19 : onglet Modèle de l'onglet CAO, DC1–DC9)
================================================================================

ROLE DU MODULE
--------------
Les DÉFINITIONS DU MODÈLE posées sur la CAO (onglet « Modèle » de l'onglet
CAO, choix de Louis du 2026-12-19 : comme PrePoMax, elles vivent dans le
fichier modèle .shm et survivent au remaillage) :
  - matériaux de la bibliothèque (celle de RadEdit), affectés à des pièces ;
    M5 (2026-12-21) inclut les sources à facteur dans les paramètres locaux.
  - conditions aux limites (blocage /BCS) et initiales (vitesse /INIVEL/TRA),
    sur des pièces ou sur une sélection nommée ;
  - contacts, recettes de la bibliothèque de contacts, rôles -> pièces.
Puis leur APPLICATION au starter produit par inp2rad : ce module compose,
par radcoeur.rad_edition (mêmes fonctions que la page Modèle d'un .rad),
la liste d'attente qui ajoute ces cartes, et l'écrit par rad_fichier.

Ni Qt, ni Gmsh, ni processus : la conversion par inp2rad est lancée par
mailleur/hub_lanceur.convertir_inp.

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/hub_fichier_modele.py   clé « definitions » du .shm (MF12)
    mailleur/hub_maillage_cao.py     noms écrits dans le .inp (MC19)
    mailleur/hub_lanceur.py          convertir_inp : .inp -> .rad (inp2rad)
    mailleur/hub_definitions_cao.py  CE MODULE : définitions, application
    radcoeur/rad_edition.py          composer_materiau, composer_condition,
                                     composer_contact, enregistrer (ED4–ED19)
    bureau/hub_gui_geometrie.py      onglet Modèle, « Écrire le starter »

FORMAT (clé « definitions » du .shm)
------
    {"materiaux":  [{"nom", "actif", "materiau", "loi", "viscosite",
                     "rupture", "pieces": [volumes]}],
     "conditions": [{"nom", "actif", "genre": "BCS" | "INIVEL",
                     "pieces": [volumes], "selection": "",
                     "ddl": [6 booléens], "vitesse": ["", "", ""]}],
     "contacts":   [{"nom", "actif", "recette", "roles": {rôle: [volumes]},
                     "cibles": {rôle: sélection}}],            (1.7, si non vide)
     "references": [{"nom", "actif", "mode": "coordonnees" | "centre",
                     "xyz": ["", "", ""], "selection": ""}],             (1.1)
     "rigides":    [{"nom", "actif", "genre": "RBODY" | "RBE2" | "RBE3",
                     "reference": "", "selections": [noms], "ddl": [6],
                     "points": [points de référence]}],        (1.8, si non vide)
     "articulations": [voir hub_articulations]}                (1.8, si non vide)

INVARIANTS
----------
DC1 DES LIGNES, COMME LE MAILLAGE (MC18) : chaque définition a un nom et
    « actif » ; une ligne désactivée est gardée, validée, mais pas appliquée.
DC2 CIBLES : une pièce = son numéro de VOLUME CAO (celui de la géométrie
    affichée) ; une sélection = son NOM (sans la casse). Une condition vise
    des pièces OU une sélection, jamais les deux (ED19 de rad_edition).
DC3 VALIDATION SANS BIBLIOTHÈQUE (`valider`) : une pièce n'a qu'un matériau
    actif ; un blocage a au moins un degré coché ; une vitesse a au moins
    une composante non nulle, chaque composante est un nombre ou vide ; une
    sélection citée existe ; un contact a des pièces dans chaque rôle cité.
    Le reste (matériau, loi, recette connus de la bibliothèque) est
    contrôlé à l'application, qui le dit ligne par ligne.
DC4 RETROUVER LES CARTES PAR LEUR TITRE : la /PART dont le titre est le nom
    Elset de la pièce, le /GRNOD/NODE dont le titre est le Nset de la
    sélection (MC19 de hub_maillage_cao : inp2rad garde ces noms). Une
    pièce ou une sélection introuvable dans le .rad arrête l'application
    avec son nom : rien n'est écrit à moitié.
DC5 UNITÉS : celles du /BEGIN du starter (inp2rad écrit Mg, mm, s). Les
    matériaux sont convertis par rad_materiaux (ED9) ; les vitesses sont
    écrites telles quelles, DANS CES UNITÉS (ED16).
DC6 Les options disponibles sont cochées par défaut, sauf exclusion locale.
DC7 Les paramètres absents de l'étude viennent de la recette de contact.
DC8 LE .shm FAIT FOI (choix de Louis, carte du 2026-12-19) : le starter
    est REFAIT depuis l'original de la conversion (`_inp2rad/`, ED6) à
    chaque « Écrire le starter ». `etat_starter` dit si la copie de travail
    a été retouchée depuis la dernière écriture par SimulHub (empreinte
    SHA-256 rangée dans `_inp2rad/<nom>.simulhub`) ; l'interface demande
    alors avant de la remplacer. La copie remplacée est sauvegardée dans
    `_radedit/` (F4 de rad_fichier, par reprendre_original).
DC10 (1.1) POINTS DE RÉFÉRENCE : placés par coordonnées (dans les unités
    de la CAO) ou au CENTRE DE LA BOÎTE englobant les nœuds d'une sélection,
    recalculé à chaque écriture (`pour_inp`). Écrits comme nœuds du .inp
    (MC21 de hub_maillage_cao). Leur nom est unique parmi les points de
    référence ET les sélections nommées (une condition peut viser l'un ou
    l'autre par le même champ « selection »).
DC11 (1.1) LIAISON RIGIDE : un point de référence (maître de /RBODY et
    /RBE2, nœud dépendant de /RBE3) et une ou plusieurs sélections, dont
    l'union des nœuds forme UN groupe (MC21). Cartes composées par
    rad_edition.composer_liaison (ED20) après inp2rad, qui n'écrit pas
    de /RBE2. « ddl » = Trarot_ref de /RBE2 et /RBE3 (ignoré par /RBODY).
DC12 (1.1) Validation : une sélection citée par deux liaisons actives est
    refusée (un nœud esclave de deux corps rigides) ; un recouvrement entre
    sélections différentes n'est PAS détecté ici (il faudrait le maillage) :
    le starter le dira. Un point de référence actif sans liaison active ni
    condition est un AVERTISSEMENT (`avertissements`), pas un refus : seul,
    il n'a pas de masse.
DC13 (1.1) Un point de référence désactivé n'est pas écrit ; une liaison
    ou une condition active qui le cite est alors refusée (DC3).
DC14 Les propriétés solides sont résolues dans hub_export_rad avec les
    topologies du maillage. Une conversion ancienne ne les applique pas.
DC15 Une surcharge scalaire porte son unité. Elle est vérifiée à chaque
    composition, sans modifier la ressource partagée.
DC16 (1.7, M6) UN RÔLE DE CONTACT reçoit des pièces OU une sélection nommée
    (clé facultative « cibles »). Le rôle garde alors une liste vide dans
    « roles » : un SimulHub antérieur, qui ignore « cibles », refuse de
    générer au lieu d'écrire un contact partiel. Le format du .shm ne change
    pas. Seule la génération native sait relier ces groupes.
DC17 (1.8, M6) UN CORPS RIGIDE /RBODY A UN POINT MAÎTRE ET DES POINTS
    ENTRAÎNÉS (clé facultative « points ») : d'autres points de référence,
    ajoutés à son groupe de nœuds. Avec ICOG = 3 le centre de gravité est
    posé au point maître ; une articulation ailleurs passe donc par un point
    entraîné. Un point n'appartient qu'à un corps (`corps_des_points`).
DC18 (1.8, M6) ARTICULATIONS ET RESSORTS : règles et cartes dans
    hub_articulations. Leur présence, ou celle de points entraînés, donne au
    .shm le format 8 (MF16) : un SimulHub antérieur refuse l'étude au lieu
    d'écrire un mécanisme incomplet.
DC9 RECALAGE DES NOMS : renommer une sélection renomme ses citations ;
    la supprimer retire la cible des conditions qui la citaient (elles
    deviennent invalides, dites, jamais effacées).
================================================================================
"""

from __future__ import annotations

import hashlib
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path

from coeur.hub_core import ErreurSimulHub
from mailleur import hub_proprietes as hp
from mailleur.hub_calcul import nombre
import math
from mailleur import hub_articulations as ha, hub_reperes as rp
from coeur.hub_langue import marquer, tr

__version__ = "1.9"

BCS, INIVEL = "BCS", "INIVEL"
INIROT = "INIROT"
GENRES_CONDITION = (BCS, INIVEL, INIROT)
RBODY, RBE2, RBE3 = "RBODY", "RBE2", "RBE3"     # DC11 (mêmes noms que rad_edition, ED20)
GENRES_RIGIDE = (RBODY, RBE2, RBE3)
COORDONNEES, CENTRE = "coordonnees", "centre"    # DC10
NOMS_PAR_DEFAUT = {"proprietes": marquer("Propriété {numero}"),
                   "materiaux": marquer("Matériau {numero}"), BCS: marquer("Blocage {numero}"),
                   INIROT: marquer("Vitesse angulaire initiale {numero}"),
                   INIVEL: marquer("Vitesse initiale {numero}"), "contacts": marquer("Contact {numero}"),
                   "references": marquer("RP {numero}"), "rigides": marquer("Liaison rigide {numero}"),
                   "articulations": marquer("Articulation {numero}")}
SUFFIXE_EMPREINTE = ".simulhub"                  # DC8 : _inp2rad/<nom>.simulhub

# États de la copie de travail (DC8).
ABSENT, GENERE, RETOUCHE = "absent", "genere", "retouche"


class ErreurDefinitions(ErreurSimulHub):
    """Définition invalide ou application impossible (message présentable)."""


# =============================================================================
# Lignes (DC1, DC2)
# =============================================================================

def _parametres(donnees):
    """DC15. Chaque modification appartient au .shm et conserve son unité de saisie."""
    if donnees is None:
        return {}
    if not isinstance(donnees, dict) or any(
            not isinstance(v, dict) or not isinstance(v.get("unite"), str)
            or not isinstance(v.get("valeur"), str) for v in donnees.values()):
        raise ErreurDefinitions(tr("Paramètres locaux illisibles."))
    return deepcopy(donnees)


def materiau(nom: str, materiau_bib: str = "", loi: str = "", pieces=(), viscosite: str = "",
             rupture: str = "", actif: bool = True, parametres=None, exclusions=()) -> dict:
    """Une ligne « matériau » : matériau de la bibliothèque et sa loi, sur des pièces."""
    if not isinstance(exclusions, (list, tuple)) or not all(isinstance(e, str) for e in exclusions):
        raise ErreurDefinitions(tr("Options de matériau illisibles."))
    return {"parametres": _parametres(parametres), "exclusions": sorted(set(exclusions)),
            "nom": str(nom), "actif": bool(actif), "materiau": str(materiau_bib), "loi": str(loi),
            "viscosite": str(viscosite), "rupture": str(rupture), "pieces": sorted({int(p) for p in pieces})}


def condition(genre: str, nom: str, pieces=(), selection: str = "", ddl=(False,) * 6,
              vitesse=("", "", ""), actif: bool = True, repere=None) -> dict:
    """Une ligne « condition » : blocage (BCS) ou vitesse initiale (INIVEL)."""
    return {**({"repere": deepcopy(repere)} if repere is not None else {}),
            "nom": str(nom), "actif": bool(actif), "genre": str(genre),
            "pieces": sorted({int(p) for p in pieces}), "selection": str(selection),
            "ddl": [bool(d) for d in ddl], "vitesse": [str(v).strip() for v in vitesse]}


def contact(nom: str, recette: str = "", roles: dict | None = None, actif: bool = True, parametres=None,
            cibles: dict | None = None) -> dict:
    """Une ligne « contact » : recette de la bibliothèque, pièces ou sélection par rôle (DC16)."""
    if cibles is not None and not isinstance(cibles, dict):
        raise ErreurDefinitions(tr("Sélections du contact illisibles."))
    cibles = {str(r): str(n) for r, n in (cibles or {}).items() if n}
    roles = {**(roles or {}), **{r: (roles or {}).get(r, []) for r in cibles}}
    return {**({"cibles": cibles} if cibles else {}), "parametres": _parametres(parametres), "nom": str(nom), "actif": bool(actif), "recette": str(recette),
            "roles": {str(r): sorted({int(p) for p in v}) for r, v in roles.items()}}


def reference(nom: str, mode: str = COORDONNEES, xyz=("0", "0", "0"), selection: str = "",
              actif: bool = True) -> dict:
    """Un point de référence (DC10)."""
    return {"nom": str(nom), "actif": bool(actif), "mode": str(mode),
            "xyz": [str(v).strip() for v in xyz], "selection": str(selection)}


def rigide(nom: str, genre: str = RBODY, reference_: str = "", selections=(), ddl=(True,) * 6,
           actif: bool = True, points=()) -> dict:
    """Une liaison rigide (DC11) ; `points` : points de référence entraînés (DC17)."""
    return {**({"points": [str(n) for n in points]} if points else {}),
            "nom": str(nom), "actif": bool(actif), "genre": str(genre), "reference": str(reference_),
            "selections": [str(n) for n in selections], "ddl": [bool(d) for d in ddl]}


def _nombre(texte: str) -> float:
    return float(str(texte).strip().replace(",", ".") or 0)


@dataclass
class Definitions:
    """Le contenu de la clé « definitions » (voir FORMAT)."""
    materiaux: list[dict] = field(default_factory=list)
    conditions: list[dict] = field(default_factory=list)
    contacts: list[dict] = field(default_factory=list)
    references: list[dict] = field(default_factory=list)          # DC10
    rigides: list[dict] = field(default_factory=list)             # DC11

    proprietes: list[dict] = field(default_factory=list)       # DC14
    articulations: list[dict] = field(default_factory=list)       # DC18
    # Remarques lues dans le maillage (LI3 de hub_liaisons), jamais enregistrées.
    remarques: list[str] = field(default_factory=list, compare=False, repr=False)

    @classmethod
    def de_dict(cls, donnees: dict | None) -> "Definitions":
        """Lu dans le .shm ; ErreurDefinitions si une ligne est abîmée."""
        donnees = donnees or {}
        try:
            return cls(
                proprietes=[hp.propriete(**p) for p in donnees.get("proprietes", [])],
                materiaux=[materiau(m["nom"], m.get("materiau", ""), m.get("loi", ""), m.get("pieces", ()),
                                    m.get("viscosite", ""), m.get("rupture", ""), m.get("actif", True),
                                    m.get("parametres"), m.get("exclusions", ()))
                           for m in donnees.get("materiaux", [])],
                conditions=[condition(c["genre"], c["nom"], c.get("pieces", ()), c.get("selection", ""),
                                      c.get("ddl", (False,) * 6), c.get("vitesse", ("", "", "")),
                                      c.get("actif", True), c.get("repere"))
                            for c in donnees.get("conditions", [])],
                contacts=[contact(c["nom"], c.get("recette", ""), c.get("roles", {}), c.get("actif", True),
                                  c.get("parametres"), c.get("cibles"))
                          for c in donnees.get("contacts", [])],
                references=[reference(r["nom"], r.get("mode", COORDONNEES), r.get("xyz", ("0", "0", "0")),
                                      r.get("selection", ""), r.get("actif", True))
                            for r in donnees.get("references", [])],
                rigides=[rigide(r["nom"], r.get("genre", RBODY), r.get("reference", ""), r.get("selections", ()),
                                r.get("ddl", (True,) * 6), r.get("actif", True), r.get("points", ()))
                         for r in donnees.get("rigides", [])],
                articulations=[ha.articulation(**a) for a in donnees.get("articulations", [])])
        except (KeyError, TypeError, ValueError, AttributeError, hp.ErreurPropriete) as erreur:
            raise ErreurDefinitions(tr("Définitions du modèle abîmées : {erreur}").format(erreur=erreur)) from erreur

    def en_dict(self) -> dict:
        """Pour la clé « definitions » du .shm."""
        donnees = {cle: deepcopy(getattr(self, cle)) for cle in
                   ("materiaux", "conditions", "contacts", "references", "rigides", "proprietes")}
        if self.articulations:                                                   # DC18
            donnees["articulations"] = deepcopy(self.articulations)
        return donnees

    def vide(self) -> bool:
        """Aucune ligne."""
        return not (self.proprietes or self.materiaux or self.conditions or self.contacts or self.references or self.rigides
                    or self.articulations)

    def nom_libre(self, cle: str, pris=()) -> str:
        """Premier « Matériau n », « Blocage n »… pas encore pris (cle : materiaux, BCS, INIVEL,
        contacts, references, rigides, articulations) ; `pris` : autres noms à éviter (sélections, DC10)."""
        autres = {n.lower() for n in pris}
        pris = {l["nom"] for l in self.proprietes + self.materiaux + self.conditions + self.contacts + self.references + self.rigides
                + self.articulations}
        numero = 1
        while (tr(NOMS_PAR_DEFAUT[cle]).format(numero=numero) in pris  # LG8-ok : marquer()
               or tr(NOMS_PAR_DEFAUT[cle]).format(numero=numero).lower() in autres):  # LG8-ok
            numero += 1
        return tr(NOMS_PAR_DEFAUT[cle]).format(numero=numero)  # LG8-ok : marquer()

    def materiau_de_piece(self, piece: int) -> dict | None:
        """La ligne matériau ACTIVE qui porte la pièce, ou None."""
        return next((m for m in self.materiaux if m["actif"] and int(piece) in m["pieces"]), None)

    # --- DC9 : sélections renommées ou supprimées ---------------------------------------

    def pivots(self):
        """Points actifs pilotant un seul corps rigide, sans liaison concurrente."""
        liens = {}
        for r in self.rigides:
            if r["actif"]:
                liens.setdefault(r["reference"].lower(), []).append(r["genre"])
        return [r["nom"] for r in self.references
                if r["actif"] and liens.get(r["nom"].lower()) == [RBODY]]

    def corps_des_points(self) -> dict[str, str]:
        """{point de référence en minuscules: nom de son /RBODY actif} (DC17)."""
        actifs = {r["nom"].lower() for r in self.references if r["actif"]}
        return {n.lower(): r["nom"] for r in self.rigides if r["actif"] and r["genre"] == RBODY
                for n in (r["reference"], *r.get("points", ())) if n.lower() in actifs}

    def points_entraines(self) -> list[str]:
        """Points de référence rattachés à un /RBODY actif sans en être le maître (DC17)."""
        return [n for r in self.rigides if r["actif"] and r["genre"] == RBODY for n in r.get("points", ())]

    def renommer_reference(self, ancien: str, nouveau: str) -> None:
        """Les lignes qui citaient ce point de référence suivent son nouveau nom.
        Un nouveau nom vide retire la citation : la ligne devient invalide, dite (DC9)."""
        a = ancien.lower()
        for c in self.conditions:
            if c["selection"].lower() == a:
                c["selection"] = nouveau
        for r in self.rigides:
            if r["reference"].lower() == a:
                r["reference"] = nouveau
            points = [nouveau if n.lower() == a else n for n in r.pop("points", ())]
            if any(points):
                r["points"] = [n for n in points if n]
        for l in self.articulations:
            for cote in ("a", "b"):
                if l[cote].lower() == a:
                    l[cote] = nouveau

    def _motifs_points(self) -> list[str]:
        """DC17 : points entraînés inconnus, partagés, ou hors d'un /RBODY."""
        motifs, tenus = [], {}
        actifs = {r["nom"].lower() for r in self.references if r["actif"]}
        actives = [r for r in self.rigides if r["actif"]]
        maitres = {r["reference"].lower(): r["nom"] for r in actives}
        for r in actives:
            points = r.get("points", ())
            if points and r["genre"] != RBODY:
                motifs.append(tr("{nom} : seul un corps rigide /RBODY entraîne des points de référence.").format(
                    nom=r["nom"]))
            for n in points:
                autre = maitres.get(n.lower()) or tenus.get(n.lower())
                if n.lower() not in actifs:
                    motifs.append(tr("{nom} : pas de point de référence actif « {ref} ».").format(nom=r["nom"], ref=n))
                elif autre:
                    motifs.append(tr("{nom} : le point « {ref} » appartient déjà à « {autre} ».").format(
                        nom=r["nom"], ref=n, autre=autre))
                tenus[n.lower()] = r["nom"]
        return motifs

    def _bloques_en_translation(self) -> list[str]:
        """Cibles des blocages actifs qui tiennent les trois translations (AR2)."""
        return [c["selection"] for c in self.conditions
                if c["actif"] and c["genre"] == BCS and c["selection"] and all(c["ddl"][:3])]

    def reference_nommee(self, nom: str) -> dict | None:
        """Le point de référence de ce nom (sans la casse), ou None."""
        return next((r for r in self.references if r["nom"].lower() == (nom or "").lower()), None)

    def renommer_selection(self, ancien: str, nouveau: str) -> bool:
        """Les lignes qui citaient `ancien` (sélection ou point de référence)
        citent `nouveau`. Rend True si une a changé (DC9)."""
        change = False
        a = ancien.lower()
        for c in self.conditions + self.references:
            if c["selection"] and c["selection"].lower() == a:
                c["selection"] = nouveau
                change = True
        for c in self.contacts:                                                  # DC16
            for role, nom in c.get("cibles", {}).items():
                if nom.lower() == a:
                    c["cibles"][role] = nouveau
                    change = True
        for r in self.rigides:
            if r["reference"].lower() == a:
                r["reference"] = nouveau
                change = True
            if any(n.lower() == a for n in r["selections"]):
                r["selections"] = [nouveau if n.lower() == a else n for n in r["selections"]]
                change = True
        return change

    def oublier_selection(self, nom: str) -> bool:
        """Les lignes qui citaient `nom` n'ont plus cette cible (dites invalides, DC9)."""
        change = False
        a = nom.lower()
        for c in self.conditions + self.references:
            if c["selection"] and c["selection"].lower() == a:
                c["selection"] = ""
                change = True
        for c in self.contacts:                                                  # DC16 : rôle vide, dit invalide
            for role in [r for r, nom in c.get("cibles", {}).items() if nom.lower() == a]:
                del c["cibles"][role]
                change = True
        for r in self.rigides:
            if r["reference"].lower() == a:
                r["reference"] = ""
                change = True
            if any(n.lower() == a for n in r["selections"]):
                r["selections"] = [n for n in r["selections"] if n.lower() != a]
                change = True
        return change

    def avertissements(self) -> list[str]:
        """DC12 : remarques non bloquantes."""
        cites = {r["reference"].lower() for r in self.rigides if r["actif"]}
        cites |= {c["selection"].lower() for c in self.conditions if c["actif"] and c["selection"]}
        cites |= {n.lower() for n in self.points_entraines()}
        cites |= {l[c].lower() for l in self.articulations if l["actif"] for c in ("a", "b")}
        return [tr("{nom} : ni liaison ni condition ; seul, un point de référence n'a pas de masse.").format(
                    nom=r["nom"]) for r in self.references if r["actif"] and r["nom"].lower() not in cites
                ] + [tr("{nom} : agit sur le point entraîné « {ref} ». Visez plutôt le point maître de son corps "
                        "rigide.").format(nom=c["nom"], ref=c["selection"]) for c in self.conditions
                     if c["actif"] and c["selection"].lower() in {n.lower() for n in self.points_entraines()}
                     ] + list(self.remarques)

    # --- DC3 --------------------------------------------------------------------------

    def problemes(self, pieces: set[int] | None = None, selections: list[str] | None = None,
                  types_par_piece: dict | None = None) -> list[str]:
        """Motifs de refus (DC3), un par ligne fautive ; vide = valide.
        `pieces` : volumes de la géométrie ; `selections` : noms existants."""
        motifs = hp.problemes(self.proprietes, pieces, types_par_piece)
        connues = {n.lower() for n in (selections or [])}
        actives_rp = {r["nom"].lower() for r in self.references if r["actif"]}
        cibles = connues | actives_rp                                    # DC10 : même champ
        porteurs: dict[int, str] = {}
        for m in self.materiaux:
            if not m["materiau"]:
                motifs.append(tr("{nom} : aucun matériau de la bibliothèque choisi.").format(nom=m["nom"]))
            if not m["pieces"]:
                motifs.append(tr("{nom} : aucune pièce.").format(nom=m["nom"]))
            if not m["actif"]:
                continue
            for p in m["pieces"]:
                if p in porteurs:
                    motifs.append(tr("Pièce {piece} : matériau de « {a} » et de « {b} ».").format(
                        piece=p, a=porteurs[p], b=m["nom"]))
                porteurs[p] = m["nom"]
        rotations = set()
        pivots = set(self.pivots())
        for c in self.conditions:
            if c["actif"] and c["genre"] == INIROT:
                if c["selection"] not in pivots:
                    motifs.append(tr("Choisissez le point de référence d’un corps rigide /RBODY actif."))
                elif c["selection"] in rotations:
                    motifs.append(tr("Vitesse angulaire initiale déjà définie sur {nom}.").format(nom=c["selection"]))
                rotations.add(c["selection"])
            if c["actif"]:
                try:
                    rp.base(c.get("repere"))
                except ValueError as exc:
                    motifs.append(f"{c['nom']} · {exc}")
            if c["genre"] not in GENRES_CONDITION:
                motifs.append(tr("{nom} : condition « {genre} » inconnue.").format(nom=c["nom"], genre=c["genre"]))
                continue
            if bool(c["pieces"]) == bool(c["selection"]):
                motifs.append(tr("{nom} : choisissez des pièces OU une sélection nommée.").format(nom=c["nom"]))
            elif c["selection"] and selections is not None and c["selection"].lower() not in cibles:
                motifs.append(tr("{nom} : pas de sélection « {selection} ».").format(
                    nom=c["nom"], selection=c["selection"]))
            if c["genre"] == BCS and not any(c["ddl"]):
                motifs.append(tr("{nom} : cochez au moins un degré de liberté.").format(nom=c["nom"]))
            if c["genre"] in (INIVEL, INIROT):
                try:
                    nombres = [float(v.replace(",", ".")) if v else 0.0 for v in c["vitesse"]]
                    if len(nombres) != 3 or not all(map(math.isfinite, nombres)):
                        raise ValueError
                except ValueError:
                    motifs.append(tr("{nom} : vitesse illisible ({valeurs}).").format(
                        nom=c["nom"], valeurs=", ".join(c["vitesse"])))
                else:
                    if not any(nombres):
                        motifs.append(tr("{nom} : au moins une composante de vitesse non nulle.").format(nom=c["nom"]))
        for c in self.contacts:
            if not c["recette"]:
                motifs.append(tr("{nom} : aucune recette choisie.").format(nom=c["nom"]))
            elif not c["roles"] or not all(v or c.get("cibles", {}).get(r) for r, v in c["roles"].items()):
                motifs.append(tr("{nom} : chaque rôle doit avoir au moins une pièce ou une sélection.").format(nom=c["nom"]))
            vues: dict[str, str] = {}
            for role, selection in c.get("cibles", {}).items():                  # DC16
                if c["roles"].get(role):
                    motifs.append(tr("{nom} : choisissez des pièces OU une sélection nommée.").format(nom=c["nom"]))
                if selections is not None and selection.lower() not in connues:
                    motifs.append(tr("{nom} : pas de sélection « {selection} ».").format(
                        nom=c["nom"], selection=selection))
                if selection.lower() in vues:
                    motifs.append(tr("{nom} : la sélection « {selection} » tient deux rôles.").format(
                        nom=c["nom"], selection=selection))
                vues[selection.lower()] = role
        noms_rp: set[str] = set()
        for r in self.references:                                                # DC10
            if r["nom"].lower() in connues or r["nom"].lower() in noms_rp:
                motifs.append(tr("{nom} : nom déjà pris par une sélection ou un autre point.").format(nom=r["nom"]))
            noms_rp.add(r["nom"].lower())
            if r["mode"] == CENTRE:
                if not r["selection"]:
                    motifs.append(tr("{nom} : choisissez la sélection dont il prend le centre.").format(nom=r["nom"]))
                elif selections is not None and r["selection"].lower() not in connues:
                    motifs.append(tr("{nom} : pas de sélection « {selection} ».").format(
                        nom=r["nom"], selection=r["selection"]))
            else:
                try:
                    [_nombre(v) for v in r["xyz"]]
                except ValueError:
                    motifs.append(tr("{nom} : coordonnées illisibles ({valeurs}).").format(
                        nom=r["nom"], valeurs=", ".join(r["xyz"])))
        deja: dict[str, str] = {}
        for r in self.rigides:                                                   # DC11, DC12
            if r["genre"] not in GENRES_RIGIDE:
                motifs.append(tr("{nom} : liaison « {genre} » inconnue.").format(nom=r["nom"], genre=r["genre"]))
            if not r["reference"]:
                motifs.append(tr("{nom} : choisissez le point de référence.").format(nom=r["nom"]))
            elif r["actif"] and r["reference"].lower() not in actives_rp:
                motifs.append(tr("{nom} : pas de point de référence actif « {ref} ».").format(
                    nom=r["nom"], ref=r["reference"]))
            if not r["selections"]:
                motifs.append(tr("{nom} : choisissez au moins une sélection à lier.").format(nom=r["nom"]))
            for n in r["selections"]:
                if selections is not None and n.lower() not in connues:
                    motifs.append(tr("{nom} : pas de sélection « {selection} ».").format(nom=r["nom"], selection=n))
                if r["actif"]:
                    if n.lower() in deja:
                        motifs.append(tr("Sélection « {selection} » liée par « {a} » et « {b} » : un nœud ne peut "
                                         "appartenir qu'à un corps rigide.").format(
                                             selection=n, a=deja[n.lower()], b=r["nom"]))
                    deja[n.lower()] = r["nom"]
            if r["genre"] in (RBE2, RBE3) and not any(r["ddl"]):
                motifs.append(tr("{nom} : cochez au moins un degré de liberté.").format(nom=r["nom"]))
        motifs += self._motifs_points()                                          # DC17
        motifs += ha.problemes(self.articulations, self.corps_des_points(),      # DC18
                               self._bloques_en_translation(), self.points_entraines())
        if pieces is not None:
            citees = ({p for m in self.materiaux for p in m["pieces"]} | {p for c in self.conditions for p in c["pieces"]}
                      | {p for c in self.contacts for v in c["roles"].values() for p in v})
            for p in sorted(citees - set(pieces)):
                motifs.append(tr("Pièce {piece} : absente de la géométrie.").format(piece=p))
        return motifs


# =============================================================================
# Application au starter (DC4–DC8)
# =============================================================================

@dataclass
class Application:
    """Ce que l'application a fait : la liste d'attente écrite, ligne par ligne."""
    lignes: list[str] = field(default_factory=list)       # « Matériau 1 : /MAT/LAW2/2 sur 3 pièce(s) »
    sauvegarde: Path | None = None


def _par_titre(modele, famille: str, mot_cle: str = "") -> dict[str, int]:
    """Titre -> identifiant des cartes d'une famille du fichier principal (DC4)."""
    trouves: dict[str, int] = {}
    for carte in modele.cartes:
        if carte.famille == famille and carte.identifiant is not None and (
                not mot_cle or carte.mot_cle.upper().startswith(mot_cle)):
            trouves.setdefault(carte.titre.strip(), carte.identifiant)
    return trouves


def loi_par_defaut(schema, materiau_bib) -> str:
    """Première loi du type du matériau entièrement renseignée (comme la
    boîte de la page Modèle), ou "" s'il n'y en a aucune."""
    from radcoeur import rad_materiaux
    for loi in schema.modeles_du_genre("loi", materiau_bib.type):
        if not rad_materiaux.manquants(schema, materiau_bib, loi):
            return loi.nom
    return ""


def parametres_materiau(schema, bib, noms, exclusions=()):
    """DC6, DC15. Même liste de scalaires et options à la saisie et à l'export."""
    from radcoeur import rad_materiaux
    disponibles, options = {}, {}
    inactifs = set()
    for nom in noms:
        modele = schema.modeles.get(nom)
        if modele is None:
            continue
        for ligne in modele.lignes:
            for source in ligne.valeurs.values():
                _, cle = rad_materiaux.decomposer_source(source)
                if cle in schema.parametres:
                    disponibles[cle] = schema.parametres[cle]
        for option in modele.options:
            cle = f"{nom}.{option.nom}"
            if rad_materiaux.option_disponible(bib, option):
                options[cle] = option
            if cle not in options or cle in exclusions:
                inactifs.update(option.elements)
    for cle in inactifs:
        disponibles.pop(cle, None)
    return disponibles, options


def valeurs_locales(parametres, disponibles, schema=None):
    """DC15. Refuse les valeurs périmées, non finies ou de type incorrect."""
    resultat = {}
    for cle, saisie in parametres.items():
        spec = disponibles.get(cle)
        if spec is None or spec.unite != saisie["unite"]:
            raise ErreurDefinitions(tr("Paramètre ou unité modifié dans la bibliothèque · {cle}").format(cle=cle))
        try:
            valeur = nombre(saisie["valeur"])
        except ValueError as exc:
            raise ErreurDefinitions(f"{spec.libelle} · {exc}") from exc
        if spec.type == "entier" and not valeur.is_integer():
            raise ErreurDefinitions(tr("{nom} attend un entier.").format(nom=spec.libelle))
        if schema is not None:
            from radcoeur import rad_materiaux
            motif = rad_materiaux.controler_valeur(schema, cle, valeur)
            if motif:
                raise ErreurDefinitions(motif)
        resultat[cle] = valeur
    return resultat


def materiau_local(schema, bib, ligne, loi):
    """Copie des scalaires de l'étude. Les courbes de bibliothèque restent partagées en lecture."""
    from dataclasses import replace
    from radcoeur import rad_materiaux
    noms = (loi, ligne["rupture"], ligne["viscosite"])
    exclusions = set(ligne.get("exclusions", []))
    disponibles, options = parametres_materiau(schema, bib, noms, exclusions)
    if exclusions - options.keys():
        raise ErreurDefinitions(tr("Option de matériau indisponible · {cles}").format(
            cles=", ".join(sorted(exclusions - options.keys()))))
    valeurs = valeurs_locales(ligne.get("parametres", {}), disponibles, schema)
    copie = dict(bib.valeurs)
    for cle, valeur in valeurs.items():
        copie[cle] = rad_materiaux.Valeur(valeur, disponibles[cle].unite)
    return replace(bib, valeurs=copie), frozenset(options.keys() - exclusions)


def preparer_materiau(schema, bib, ligne):
    """Résolution commune de la loi et des paramètres locaux, sans modifier la bibliothèque."""
    loi = ligne["loi"] or loi_par_defaut(schema, bib)
    local, options = materiau_local(schema, bib, ligne, loi)
    return local, loi, options


def controler_materiau(schema, catalogue, bib, ligne, unites):
    """Compose à blanc une affectation dans les unités du Starter natif.

    Les identifiants fictifs ne sont pas publiés. Le compositeur réel contrôle
    les champs CFG, les courbes et les combinaisons de modèles ; l'export
    vérifiera encore les identifiants et les groupes du document complet.
    """
    from radcoeur import rad_materiaux
    local, loi, options = preparer_materiau(schema, bib, ligne)
    rad_materiaux.composer_insertion(
        schema, catalogue, local, loi, unites, 1,
        nom_rupture=ligne["rupture"], nom_viscosite=ligne["viscosite"],
        options_actives=options, id_premiere_courbe=schema.fonction.premier_id)


def composer(modele, definitions: Definitions, noms_inp: dict, ressources, reperes=None, *,
             interfaces_sorties=None) -> tuple[list, list[str]]:
    """Liste d'attente (rad_edition) qui applique les lignes ACTIVES au
    starter ouvert `modele` (ModeleEditable), et le récit ligne par ligne.

    `noms_inp` : {"pieces": {volume: Elset}, "selections": {nom: Nset}}
    (MC19). `ressources` : rad_ressources.Ressources (schéma, catalogue,
    bibliothèques). Raises: ErreurDefinitions (DC3, DC4), avec la ligne.
    """
    from radcoeur import rad_edition
    from radcoeur.rad_cartes import ErreurRadEdit

    # RS6 : une bibliothèque importée peut être consultable sans les CFG.
    if any(ligne["actif"] for ligne in definitions.materiaux + definitions.contacts):
        if getattr(ressources, "catalogue", None) is None:
            raise ErreurDefinitions(getattr(ressources, "motif_catalogue", "")
                                    or getattr(ressources, "motif_materiaux", "")
                                    or tr("Catalogue des cartes indisponible. Vérifiez cfg_radioss dans rad_config.ini."))
    parts = {p.titre.strip(): n for n, p in modele.pieces.items()}
    grnod = _par_titre(modele, "GRNOD", "/GRNOD/NODE")
    # DC16 : cartes que l'export natif écrit pour une sélection, par famille.
    groupes_selection = {"GRNOD": grnod, "SURF": _par_titre(modele, "SURF", "/SURF/SEG"),
                         "GRBRIC": _par_titre(modele, "GRBRIC", "/GRBRIC/BRIC")}

    def piece_rad(volume: int, ligne: str) -> int:
        nom = noms_inp.get("pieces", {}).get(int(volume))
        if nom is None or nom not in parts:
            raise ErreurDefinitions(tr("{ligne} : pièce {piece} absente du starter (pas maillée ?).").format(
                ligne=ligne, piece=volume))
        return parts[nom]

    if reperes is None and (any(l["actif"] for l in definitions.articulations) or definitions.points_entraines()):
        raise ErreurDefinitions(tr("Utilisez la génération native des deux .rad pour les articulations."))   # DC18
    attente: list = []
    recit: list[str] = []
    for m in (m for m in definitions.materiaux if m["actif"]):
        bib = next((x for x in getattr(ressources, "materiaux", []) if x.nom == m["materiau"]), None)
        if bib is None:
            raise ErreurDefinitions(tr("{ligne} : « {materiau} » n'est pas dans la bibliothèque.").format(
                ligne=m["nom"], materiau=m["materiau"]))
        try:
            bib, loi, options = preparer_materiau(ressources.schema, bib, m)
            ajout = rad_edition.composer_materiau(
                modele, attente, ressources.schema, ressources.catalogue, bib, loi,
                nom_rupture=m["rupture"], nom_viscosite=m["viscosite"],
                options_actives=options)
            attente = modele.ajouter(attente, ajout)
            for volume in m["pieces"]:
                attente = modele.ajouter(attente, rad_edition.Changement(
                    piece_rad(volume, m["nom"]), "materiau", ajout.id_materiau))
        except (ErreurRadEdit, ErreurDefinitions) as erreur:
            raise ErreurDefinitions(f"{m['nom']} : {erreur}") from erreur
        recit.append(tr("{ligne} : /MAT/{loi}/{id} sur {n} pièce(s)").format(
            ligne=m["nom"], loi=ajout.genre, id=ajout.id_materiau, n=len(m["pieces"])))
    for c in (c for c in definitions.conditions if c["actif"]):
        cible: dict = {}
        if c.get("repere") is not None:
            if reperes is None:
                raise ErreurDefinitions(tr("Les repères locaux nécessitent la génération native des deux .rad."))
            cible["skew"] = reperes.identifiant(c)
        if c["selection"]:
            nset = next((v for k, v in noms_inp.get("selections", {}).items()
                         if k.lower() == c["selection"].lower()), None)
            if nset is None:                                             # DC10 : un point de référence
                nset = next((v["nset"] for k, v in noms_inp.get("references", {}).items()
                             if k.lower() == c["selection"].lower()), None)
            if nset is None or nset not in grnod:
                raise ErreurDefinitions(tr("{ligne} : groupe de la sélection « {selection} » absent du "
                                           "starter (sélection sans nœud ?).").format(
                                               ligne=c["nom"], selection=c["selection"]))
            cible["groupe"] = grnod[nset]
        else:
            cible["pieces"] = [piece_rad(v, c["nom"]) for v in c["pieces"]]
        try:
            ajout = rad_edition.composer_condition(
                modele, attente, INIVEL if c["genre"] == INIROT else c["genre"],
                rotation=c["genre"] == INIROT, titre=c["nom"], ddl=tuple(c["ddl"]),
                vitesse=tuple(v.replace(",", ".") for v in c["vitesse"]), **cible)
            attente = modele.ajouter(attente, ajout)
        except (ErreurRadEdit, ErreurDefinitions) as erreur:
            raise ErreurDefinitions(f"{c['nom']} : {erreur}") from erreur
        carte = {BCS: "/BCS/", INIVEL: "/INIVEL/TRA/", INIROT: "/INIVEL/ROT/"}[c["genre"]]
        recit.append(f"{c['nom']} : {carte}{ajout.ids_de(ajout.genre)[0]} ({ajout.cible})")
    for c in (c for c in definitions.contacts if c["actif"]):
        bibliotheque = getattr(ressources, "contacts", None)
        recette = next((x for x in (bibliotheque.contacts if bibliotheque else []) if x.nom == c["recette"]), None)
        if recette is None:
            raise ErreurDefinitions(tr("{ligne} : recette « {recette} » absente de la bibliothèque.").format(
                ligne=c["nom"], recette=c["recette"]))
        cibles = c.get("cibles", {})
        existants = {}
        for groupe in getattr(recette, "groupes", ()):
            if groupe.role in cibles:
                titre = next((v for k, v in noms_inp.get("selections", {}).items()
                              if k.lower() == cibles[groupe.role].lower()), None)
                numero = groupes_selection.get(groupe.famille, {}).get(titre)
                if numero is None:
                    raise ErreurDefinitions(tr("{ligne} : la sélection « {selection} » n'a pas de carte /{famille} "
                                               "dans le starter.").format(
                                                   ligne=c["nom"], selection=cibles[groupe.role], famille=groupe.famille))
                existants[groupe.nom] = numero
        try:
            ajout = rad_edition.composer_contact(
                modele, attente, ressources.catalogue, ressources.schema.unites, ressources.reglages.contacts,
                recette, {r: [piece_rad(v, c["nom"]) for v in vols] for r, vols in c["roles"].items() if r not in cibles},
                existants=existants,
                valeurs=valeurs_locales(c.get("parametres", {}), {p.nom: p for p in getattr(recette, "parametres", ())}))
            attente = modele.ajouter(attente, ajout)
        except (ErreurRadEdit, ErreurDefinitions) as erreur:
            raise ErreurDefinitions(f"{c['nom']} : {erreur}") from erreur
        # M7 : fournir les IDs réellement alloués sans modifier les recettes ni RadEdit.
        if interfaces_sorties is not None:
            interfaces_sorties[c["nom"]] = tuple(ajout.ids_de("INTER"))
        recit.append(tr("{ligne} : recette « {recette} », /INTER {ids}").format(
            ligne=c["nom"], recette=c["recette"], ids=", ".join(map(str, ajout.ids_de("INTER")))))
    for r in (r for r in definitions.rigides if r["actif"]):                       # DC11
        ref = next((v for k, v in noms_inp.get("references", {}).items()
                    if k.lower() == r["reference"].lower()), None)
        nset = next((v for k, v in noms_inp.get("rigides", {}).items() if k.lower() == r["nom"].lower()), None)
        if ref is None:
            raise ErreurDefinitions(tr("{ligne} : point de référence « {ref} » absent du .inp.").format(
                ligne=r["nom"], ref=r["reference"]))
        if nset is None or nset not in grnod:
            raise ErreurDefinitions(tr("{ligne} : groupe des nœuds liés absent du starter (sélections "
                                       "sans nœud ?).").format(ligne=r["nom"]))
        try:
            ajout = rad_edition.composer_liaison(modele, attente, r["genre"], r["nom"], ref["noeud"],
                                                 grnod[nset], ddl=tuple(r["ddl"]))
            attente = modele.ajouter(attente, ajout)
        except ErreurRadEdit as erreur:
            raise ErreurDefinitions(f"{r['nom']} : {erreur}") from erreur
        recit.append(f"{r['nom']} : /{ajout.genre}/{ajout.ids_de(ajout.genre)[0]} ({ajout.cible})")
    noeuds_rp = {k.lower(): v["noeud"] for k, v in noms_inp.get("references", {}).items()}
    for l in (l for l in definitions.articulations if l["actif"]):                 # DC18
        # AR6 : jamais sur le nœud maître d'un /RBODY, sauf pour un ressort.
        noeuds = {**noeuds_rp, **(noms_inp.get("articules", {}) if l["genre"] != ha.RESSORT else {})}
        try:
            propriete, lignes = ha.cartes(l, reperes)
            ajout = rad_edition.composer_ressort(
                modele, attente, l["nom"], (noeuds[l["a"].lower()], noeuds[l["b"].lower()]), propriete, lignes)
            attente = modele.ajouter(attente, ajout)
        except KeyError as erreur:
            raise ErreurDefinitions(tr("{nom} : pas de point de référence actif « {ref} ».").format(
                nom=l["nom"], ref=erreur.args[0])) from erreur
        except (ErreurRadEdit, ValueError) as erreur:
            raise ErreurDefinitions(f"{l['nom']} : {erreur}") from erreur
        recit.append(f"{l['nom']} : /PROP/{propriete}/{ajout.ids_de('PROP')[0]}, "
                     f"/SPRING/{ajout.ids_de('SPRING')[0]} ({ajout.cible})")
    return attente, recit


def pour_inp(definitions: Definitions, selections: dict, maillage) -> tuple[list, list]:
    """Ce que le .inp doit contenir en plus (DC10, DC11, MC21) :
    ([(nom, (x, y, z))] des points de référence actifs, [(nom, [sélections])]
    des liaisons actives).

    `selections` : {nom en minuscules: (faces, coordonnées des points,
    pièces)} ; `maillage` : MaillageCAO (centre d'une sélection).
    Raises: ErreurDefinitions (sélection sans nœud pour un centre)."""
    references = []
    for r in (r for r in definitions.references if r["actif"]):
        if r["mode"] == CENTRE:
            contenu = selections.get(r["selection"].lower())
            rangs = maillage.noeuds_de_selection(*contenu)[0] if contenu is not None else []
            if not len(rangs):
                raise ErreurDefinitions(tr("{nom} : la sélection « {selection} » n'a aucun nœud.").format(
                    nom=r["nom"], selection=r["selection"]))
            points = maillage.noeuds[rangs]
            xyz = tuple(float(v) for v in (points.min(axis=0) + points.max(axis=0)) / 2)
        else:
            xyz = tuple(_nombre(v) for v in r["xyz"])
        references.append((r["nom"], xyz))
    rigides = [(r["nom"], list(r["selections"])) for r in definitions.rigides if r["actif"]]
    return references, rigides


# --- DC8 : la copie de travail ----------------------------------------------------------

def _empreinte(chemin: Path) -> str:
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()


def fichier_empreinte(copie: str | Path) -> Path:
    """`_inp2rad/<nom>.simulhub` : empreinte de la copie écrite par SimulHub (DC8)."""
    from radcoeur import rad_edition
    copie = Path(copie)
    return copie.parent / rad_edition.DOSSIER_ORIGINAL / (copie.name + SUFFIXE_EMPREINTE)


def etat_starter(copie: str | Path) -> str:
    """ABSENT, GENERE (copie telle que SimulHub l'a écrite, ou identique à
    l'original) ou RETOUCHE (modifiée depuis, à la main ou par la page
    Modèle du .rad) — DC8."""
    from radcoeur import rad_edition
    copie = Path(copie)
    if not copie.is_file():
        return ABSENT
    marque = fichier_empreinte(copie)
    if marque.is_file() and marque.read_text(encoding="ascii").strip() == _empreinte(copie):
        return GENERE
    original = rad_edition.chemin_original(copie)
    if original.is_file() and _empreinte(original) == _empreinte(copie):
        return GENERE
    return RETOUCHE


def appliquer(copie: str | Path, definitions: Definitions, noms_inp: dict, ressources) -> Application:
    """Refait la copie de travail `copie` depuis l'original de la conversion
    (`_inp2rad/`), puis y écrit les définitions actives (DC4–DC8).

    L'appelant a déjà demandé si la copie était RETOUCHE (DC8). Sans ligne
    active, la copie est seulement remise à l'original. Raises:
    ErreurDefinitions (rien n'est écrit si la composition échoue).
    """
    from radcoeur import rad_edition
    from radcoeur.rad_cartes import ErreurRadEdit
    if any(p["actif"] for p in definitions.proprietes):
        raise ErreurDefinitions(tr("Utilisez la génération native des deux .rad pour les propriétés solides."))
    if any(c["actif"] and c.get("cibles") for c in definitions.contacts):                      # DC16
        raise ErreurDefinitions(tr("Utilisez la génération native des deux .rad pour les contacts sur des sélections."))
    copie = Path(copie)
    original = rad_edition.chemin_original(copie)
    if not original.is_file():
        raise ErreurDefinitions(tr("Pas d'original de la conversion : {chemin}").format(chemin=original))
    # Composition sur l'ORIGINAL ouvert en lecture (jamais écrit, ED6) : une
    # erreur arrête tout avant d'avoir touché la copie.
    try:
        source = rad_edition.ModeleEditable.ouvrir(original)
        attente, recit = composer(source, definitions, noms_inp, ressources)
        texte = source.texte_modifie(attente)
    except ErreurRadEdit as erreur:
        raise ErreurDefinitions(str(erreur)) from erreur
    rendu = Application(lignes=recit)
    try:
        if copie.is_file() and _empreinte(copie) != _empreinte(original):
            rendu.sauvegarde = rad_edition.reprendre_original(copie)          # F4 : _radedit/
        elif not copie.is_file():
            copie.write_bytes(original.read_bytes())
        if attente:
            travail = rad_edition.ModeleEditable.ouvrir(copie)
            attente, _recit = composer(travail, definitions, noms_inp, ressources)
            travail.enregistrer(attente)
            if travail.document.texte != texte:                              # même composition, deux fois
                raise ErreurDefinitions(tr("Composition instable entre l'original et la copie."))
    except (ErreurRadEdit, OSError) as erreur:
        raise ErreurDefinitions(str(erreur)) from erreur
    fichier_empreinte(copie).write_text(_empreinte(copie), encoding="ascii")
    return rendu
