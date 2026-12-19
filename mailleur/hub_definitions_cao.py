# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_definitions_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-19 : onglet Modèle de l'onglet CAO, DC1–DC9)
================================================================================

ROLE DU MODULE
--------------
Les DÉFINITIONS DU MODÈLE posées sur la CAO (onglet « Modèle » de l'onglet
CAO, choix de Louis du 2026-12-19 : comme PrePoMax, elles vivent dans le
fichier modèle .shm et survivent au remaillage) :
  - matériaux de la bibliothèque (celle de RadEdit), affectés à des pièces ;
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
     "contacts":   [{"nom", "actif", "recette", "roles": {rôle: [volumes]}}]}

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
DC6 OPTIONS D'UN MATÉRIAU : toutes celles que la bibliothèque permet (comme
    la boîte de la page Modèle, cochées d'office) ; pas de choix ici.
DC7 PARAMÈTRES D'UN CONTACT : ceux par défaut de la recette.
DC8 LE .shm FAIT FOI (choix de Louis, carte du 2026-12-19) : le starter
    est REFAIT depuis l'original de la conversion (`_inp2rad/`, ED6) à
    chaque « Écrire le starter ». `etat_starter` dit si la copie de travail
    a été retouchée depuis la dernière écriture par SimulHub (empreinte
    SHA-256 rangée dans `_inp2rad/<nom>.simulhub`) ; l'interface demande
    alors avant de la remplacer. La copie remplacée est sauvegardée dans
    `_radedit/` (F4 de rad_fichier, par reprendre_original).
DC9 RECALAGE DES NOMS : renommer une sélection renomme ses citations ;
    la supprimer retire la cible des conditions qui la citaient (elles
    deviennent invalides, dites, jamais effacées).
================================================================================
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from coeur.hub_langue import marquer, tr

__version__ = "1.0"

BCS, INIVEL = "BCS", "INIVEL"
GENRES_CONDITION = (BCS, INIVEL)
NOMS_PAR_DEFAUT = {"materiaux": marquer("Matériau {numero}"), BCS: marquer("Blocage {numero}"),
                   INIVEL: marquer("Vitesse initiale {numero}"), "contacts": marquer("Contact {numero}")}
SUFFIXE_EMPREINTE = ".simulhub"                  # DC8 : _inp2rad/<nom>.simulhub

# États de la copie de travail (DC8).
ABSENT, GENERE, RETOUCHE = "absent", "genere", "retouche"


class ErreurDefinitions(Exception):
    """Définition invalide ou application impossible (message présentable)."""


# =============================================================================
# Lignes (DC1, DC2)
# =============================================================================

def materiau(nom: str, materiau_bib: str = "", loi: str = "", pieces=(), viscosite: str = "",
             rupture: str = "", actif: bool = True) -> dict:
    """Une ligne « matériau » : matériau de la bibliothèque et sa loi, sur des pièces."""
    return {"nom": str(nom), "actif": bool(actif), "materiau": str(materiau_bib), "loi": str(loi),
            "viscosite": str(viscosite), "rupture": str(rupture), "pieces": sorted({int(p) for p in pieces})}


def condition(genre: str, nom: str, pieces=(), selection: str = "", ddl=(False,) * 6,
              vitesse=("", "", ""), actif: bool = True) -> dict:
    """Une ligne « condition » : blocage (BCS) ou vitesse initiale (INIVEL)."""
    return {"nom": str(nom), "actif": bool(actif), "genre": str(genre),
            "pieces": sorted({int(p) for p in pieces}), "selection": str(selection),
            "ddl": [bool(d) for d in ddl], "vitesse": [str(v).strip() for v in vitesse]}


def contact(nom: str, recette: str = "", roles: dict | None = None, actif: bool = True) -> dict:
    """Une ligne « contact » : recette de la bibliothèque, pièces par rôle."""
    return {"nom": str(nom), "actif": bool(actif), "recette": str(recette),
            "roles": {str(r): sorted({int(p) for p in v}) for r, v in (roles or {}).items()}}


@dataclass
class Definitions:
    """Le contenu de la clé « definitions » (voir FORMAT)."""
    materiaux: list[dict] = field(default_factory=list)
    conditions: list[dict] = field(default_factory=list)
    contacts: list[dict] = field(default_factory=list)

    @classmethod
    def de_dict(cls, donnees: dict | None) -> "Definitions":
        """Lu dans le .shm ; ErreurDefinitions si une ligne est abîmée."""
        donnees = donnees or {}
        try:
            return cls(
                materiaux=[materiau(m["nom"], m.get("materiau", ""), m.get("loi", ""), m.get("pieces", ()),
                                    m.get("viscosite", ""), m.get("rupture", ""), m.get("actif", True))
                           for m in donnees.get("materiaux", [])],
                conditions=[condition(c["genre"], c["nom"], c.get("pieces", ()), c.get("selection", ""),
                                      c.get("ddl", (False,) * 6), c.get("vitesse", ("", "", "")),
                                      c.get("actif", True))
                            for c in donnees.get("conditions", [])],
                contacts=[contact(c["nom"], c.get("recette", ""), c.get("roles", {}), c.get("actif", True))
                          for c in donnees.get("contacts", [])])
        except (KeyError, TypeError, ValueError) as erreur:
            raise ErreurDefinitions(tr("Définitions du modèle abîmées : {erreur}").format(erreur=erreur)) from erreur

    def en_dict(self) -> dict:
        """Pour la clé « definitions » du .shm."""
        return {"materiaux": [materiau(m["nom"], m["materiau"], m["loi"], m["pieces"], m["viscosite"],
                                       m["rupture"], m["actif"]) for m in self.materiaux],
                "conditions": [condition(c["genre"], c["nom"], c["pieces"], c["selection"], c["ddl"],
                                         c["vitesse"], c["actif"]) for c in self.conditions],
                "contacts": [contact(c["nom"], c["recette"], c["roles"], c["actif"]) for c in self.contacts]}

    def vide(self) -> bool:
        """Aucune ligne."""
        return not (self.materiaux or self.conditions or self.contacts)

    def nom_libre(self, cle: str) -> str:
        """Premier « Matériau n », « Blocage n »… pas encore pris (cle : materiaux, BCS, INIVEL, contacts)."""
        pris = {l["nom"] for l in self.materiaux + self.conditions + self.contacts}
        numero = 1
        while tr(NOMS_PAR_DEFAUT[cle]).format(numero=numero) in pris:  # LG8-ok : marquer()
            numero += 1
        return tr(NOMS_PAR_DEFAUT[cle]).format(numero=numero)  # LG8-ok : marquer()

    def materiau_de_piece(self, piece: int) -> dict | None:
        """La ligne matériau ACTIVE qui porte la pièce, ou None."""
        return next((m for m in self.materiaux if m["actif"] and int(piece) in m["pieces"]), None)

    # --- DC9 : sélections renommées ou supprimées ---------------------------------------

    def renommer_selection(self, ancien: str, nouveau: str) -> bool:
        """Les conditions qui citaient `ancien` citent `nouveau`. Rend True si une a changé."""
        change = False
        for c in self.conditions:
            if c["selection"] and c["selection"].lower() == ancien.lower():
                c["selection"] = nouveau
                change = True
        return change

    def oublier_selection(self, nom: str) -> bool:
        """Les conditions qui citaient la sélection `nom` n'ont plus de cible (dites invalides)."""
        change = False
        for c in self.conditions:
            if c["selection"] and c["selection"].lower() == nom.lower():
                c["selection"] = ""
                change = True
        return change

    # --- DC3 --------------------------------------------------------------------------

    def problemes(self, pieces: set[int] | None = None, selections: list[str] | None = None) -> list[str]:
        """Motifs de refus (DC3), un par ligne fautive ; vide = valide.
        `pieces` : volumes de la géométrie ; `selections` : noms existants."""
        motifs: list[str] = []
        connues = {n.lower() for n in (selections or [])}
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
        for c in self.conditions:
            if c["genre"] not in GENRES_CONDITION:
                motifs.append(tr("{nom} : condition « {genre} » inconnue.").format(nom=c["nom"], genre=c["genre"]))
                continue
            if bool(c["pieces"]) == bool(c["selection"]):
                motifs.append(tr("{nom} : choisissez des pièces OU une sélection nommée.").format(nom=c["nom"]))
            elif c["selection"] and selections is not None and c["selection"].lower() not in connues:
                motifs.append(tr("{nom} : pas de sélection « {selection} ».").format(
                    nom=c["nom"], selection=c["selection"]))
            if c["genre"] == BCS and not any(c["ddl"]):
                motifs.append(tr("{nom} : cochez au moins un degré de liberté.").format(nom=c["nom"]))
            if c["genre"] == INIVEL:
                try:
                    nombres = [float(v.replace(",", ".")) if v else 0.0 for v in c["vitesse"]]
                except ValueError:
                    motifs.append(tr("{nom} : vitesse illisible ({valeurs}).").format(
                        nom=c["nom"], valeurs=", ".join(c["vitesse"])))
                else:
                    if not any(nombres):
                        motifs.append(tr("{nom} : au moins une composante de vitesse non nulle.").format(nom=c["nom"]))
        for c in self.contacts:
            if not c["recette"]:
                motifs.append(tr("{nom} : aucune recette choisie.").format(nom=c["nom"]))
            elif not c["roles"] or not all(c["roles"].values()):
                motifs.append(tr("{nom} : chaque rôle doit avoir au moins une pièce.").format(nom=c["nom"]))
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


def _options(schema, materiau_bib, noms) -> frozenset[str]:
    """DC6 : toutes les options que la bibliothèque permet."""
    from radcoeur import rad_materiaux
    actives = set()
    for nom in noms:
        modele = schema.modeles.get(nom or "")
        for option in (modele.options if modele is not None else []):
            if rad_materiaux.option_disponible(materiau_bib, option):
                actives.add(f"{modele.nom}.{option.nom}")
    return frozenset(actives)


def loi_par_defaut(schema, materiau_bib) -> str:
    """Première loi du type du matériau entièrement renseignée (comme la
    boîte de la page Modèle), ou "" s'il n'y en a aucune."""
    from radcoeur import rad_materiaux
    for loi in schema.modeles_du_genre("loi", materiau_bib.type):
        if not rad_materiaux.manquants(schema, materiau_bib, loi):
            return loi.nom
    return ""


def composer(modele, definitions: Definitions, noms_inp: dict, ressources) -> tuple[list, list[str]]:
    """Liste d'attente (rad_edition) qui applique les lignes ACTIVES au
    starter ouvert `modele` (ModeleEditable), et le récit ligne par ligne.

    `noms_inp` : {"pieces": {volume: Elset}, "selections": {nom: Nset}}
    (MC19). `ressources` : rad_ressources.Ressources (schéma, catalogue,
    bibliothèques). Raises: ErreurDefinitions (DC3, DC4), avec la ligne.
    """
    from radcoeur import rad_edition
    from radcoeur.rad_cartes import ErreurRadEdit

    parts = {p.titre.strip(): n for n, p in modele.pieces.items()}
    grnod = _par_titre(modele, "GRNOD", "/GRNOD/NODE")

    def piece_rad(volume: int, ligne: str) -> int:
        nom = noms_inp.get("pieces", {}).get(int(volume))
        if nom is None or nom not in parts:
            raise ErreurDefinitions(tr("{ligne} : pièce {piece} absente du starter (pas maillée ?).").format(
                ligne=ligne, piece=volume))
        return parts[nom]

    attente: list = []
    recit: list[str] = []
    for m in (m for m in definitions.materiaux if m["actif"]):
        bib = next((x for x in getattr(ressources, "materiaux", []) if x.nom == m["materiau"]), None)
        if bib is None:
            raise ErreurDefinitions(tr("{ligne} : « {materiau} » n'est pas dans la bibliothèque.").format(
                ligne=m["nom"], materiau=m["materiau"]))
        loi = m["loi"] or loi_par_defaut(ressources.schema, bib)
        try:
            ajout = rad_edition.composer_materiau(
                modele, attente, ressources.schema, ressources.catalogue, bib, loi,
                nom_rupture=m["rupture"], nom_viscosite=m["viscosite"],
                options_actives=_options(ressources.schema, bib, (loi, m["rupture"])))
            attente = modele.ajouter(attente, ajout)
            for volume in m["pieces"]:
                attente = modele.ajouter(attente, rad_edition.Changement(
                    piece_rad(volume, m["nom"]), "materiau", ajout.id_materiau))
        except ErreurRadEdit as erreur:
            raise ErreurDefinitions(f"{m['nom']} : {erreur}") from erreur
        recit.append(tr("{ligne} : /MAT/{loi}/{id} sur {n} pièce(s)").format(
            ligne=m["nom"], loi=ajout.genre, id=ajout.id_materiau, n=len(m["pieces"])))
    for c in (c for c in definitions.conditions if c["actif"]):
        cible: dict = {}
        if c["selection"]:
            nset = next((v for k, v in noms_inp.get("selections", {}).items()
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
                modele, attente, c["genre"], titre=c["nom"], ddl=tuple(c["ddl"]),
                vitesse=tuple(v.replace(",", ".") for v in c["vitesse"]), **cible)
            attente = modele.ajouter(attente, ajout)
        except ErreurRadEdit as erreur:
            raise ErreurDefinitions(f"{c['nom']} : {erreur}") from erreur
        carte = "/BCS/" if ajout.genre == BCS else "/INIVEL/TRA/"
        recit.append(f"{c['nom']} : {carte}{ajout.ids_de(ajout.genre)[0]} ({ajout.cible})")
    for c in (c for c in definitions.contacts if c["actif"]):
        bibliotheque = getattr(ressources, "contacts", None)
        recette = next((x for x in (bibliotheque.contacts if bibliotheque else []) if x.nom == c["recette"]), None)
        if recette is None:
            raise ErreurDefinitions(tr("{ligne} : recette « {recette} » absente de la bibliothèque.").format(
                ligne=c["nom"], recette=c["recette"]))
        try:
            ajout = rad_edition.composer_contact(
                modele, attente, ressources.catalogue, ressources.schema.unites, ressources.reglages.contacts,
                recette, {r: [piece_rad(v, c["nom"]) for v in vols] for r, vols in c["roles"].items()})
            attente = modele.ajouter(attente, ajout)
        except ErreurRadEdit as erreur:
            raise ErreurDefinitions(f"{c['nom']} : {erreur}") from erreur
        recit.append(tr("{ligne} : recette « {recette} », /INTER {ids}").format(
            ligne=c["nom"], recette=c["recette"], ids=", ".join(map(str, ajout.ids_de("INTER")))))
    return attente, recit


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
