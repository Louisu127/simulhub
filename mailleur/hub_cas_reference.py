# -*- coding: utf-8 -*-
"""SimulHub — cas de référence explicites (VR2).
VERSION : 1.0 (2026-12-21). Maillages analytiques, sans Qt/Gmsh.
Les matériaux et la recette sont instanciés en mémoire, jamais enregistrés
dans les bibliothèques de l'utilisateur. Unités Mg, mm, s, N, MPa.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from mailleur import hub_calcul as ca, hub_definitions_cao as dc
from mailleur import hub_export_rad as ex, hub_fichier_modele as fm, hub_maillage_cao as mc
from mailleur.hub_force_distribuee import DISTRIBUEE
from radcoeur import rad_contacts as rk, rad_materiaux as rm

__version__ = "1.0"
CAS = ("traction", "compression", "quadratique", "rigide", "contact", "hyperelastique")


@dataclass(frozen=True)
class Mesure:
    nom: str
    variable: str
    noeuds: tuple[int, ...]
    minimum: float
    maximum: float
    unite: str
    reduction: str = "chaque"  # ou somme (réactions), valeur absolue de la somme


@dataclass
class Cas:
    nom: str
    maillage: mc.MaillageCAO
    pieces: dict
    selections: list
    definitions: dc.Definitions
    calcul: ca.Calcul
    mesures: list[Mesure]
    ressources: object

    def generer(self, dossier: Path):
        projet = dossier / (self.nom + ".shm")
        return ex.generer(projet, self.maillage, self.pieces, self.selections,
                          self.definitions, self.ressources, self.calcul, ex.empreintes(projet))


def blocs(hauteurs, quadratique=False):
    """Un ou plusieurs BRICK (ou BRIC20), sans nœud partagé entre pièces.

    Faces 1/2 = base/sommet du premier bloc, 7/8 du deuxième. Le rang
    des milieux d'arêtes suit Gmsh, comme le maillage réel de SimulHub.
    """
    xyz, elements, peau, tags, faces, debuts = [], [], [], [], [], [0]
    k = 20 if quadratique else 8
    aretes = [(0, 1), (0, 3), (0, 4), (1, 2), (1, 5), (2, 3),
              (2, 6), (3, 7), (4, 5), (4, 7), (5, 6), (6, 7)]
    for i, (z0, z1) in enumerate(hauteurs):
        points = [(x, y, z) for z in (z0, z1) for x, y in ((0, 0), (2, 0), (2, 2), (0, 2))]
        if quadratique:
            points += [tuple(np.mean([points[a], points[b]], axis=0)) for a, b in aretes]
        offset = len(xyz)
        xyz.extend(points)
        elements.append(list(range(offset, offset+k)))
        for j, coins in enumerate(mc.FACES_ABAQUS[k].values(), 1):
            tag = 6*i+j
            tags.append(tag)
            peau.append([offset+n for n in coins])
            rangs = list(coins)
            if quadratique:
                rangs += [8+n for n, (a, b) in enumerate(aretes) if a in coins and b in coins]
            faces.extend(offset+n for n in rangs)
            debuts.append(len(faces))
    n = len(elements)
    return mc.MaillageCAO(ordre=2 if quadratique else 1, noeuds_ids=np.arange(1, len(xyz)+1),
                          noeuds=np.array(xyz, float), elements_ids=np.arange(1, n+1),
                          elements=np.array(elements), elements_pieces=np.arange(1, n+1),
                          elements_types=np.full(n, k), faces_tags=np.array(tags),
                          faces_debuts=np.array(debuts), faces_noeuds=np.array(faces),
                          peau=np.array(peau), peau_faces=np.array(tags))


def recette_contact(catalogue):
    """TYPE19, deux peaux distinctes, gap minimal 0,05 mm.

    Les noms de champs sont ceux des CFG et vérifiés avant utilisation.
    Pas de devinette si une version propose un autre gabarit.
    """
    a = rk.GroupeContact("mobile", "/SURF/PART/EXT")
    b = rk.GroupeContact("fixe", "/SURF/PART/EXT")
    carte = rk.carte_de(catalogue, "/INTER/TYPE19")
    if carte is None:
        raise ValueError("TYPE19 absent du catalogue.")
    lignes, _ = rk.lignes_par_defaut(carte)
    sources = {"secondaryentityids": "@groupe:" + a.nom, "mainentityids": "@groupe:" + b.nom,
               "GAP": "@parametre:gap", "Igap": "=0", "type7_Istf": "=4"}
    trouves = set()
    for ligne in lignes:
        for i, champ in enumerate(ligne.champs):
            if champ in sources:
                if champ in trouves:
                    raise ValueError(f"Gabarit TYPE19 ambigu : {champ}.")
                ligne.sources[i] = sources[champ]
                trouves.add(champ)
    if trouves != set(sources):
        raise ValueError(f"Champs TYPE19 absents : {sorted(set(sources)-trouves)}")
    return rk.Contact("Reference TYPE19", roles=[rk.Role("mobile", "Mobile"), rk.Role("fixe", "Fixe")],
                      groupes=[a, b], parametres=[rk.ParametreContact("gap", "Gap minimal", "mm", defaut=.05)],
                      interfaces=[rk.InterfaceContact("Contact", "/INTER/TYPE19", lignes)])


def ressources_reference(ressources, hyper=False, contact=False):
    if ressources.catalogue is None or ressources.schema is None:
        raise ValueError(ressources.motif_catalogue or ressources.motif_materiaux or "Catalogue RadEdit absent.")
    donnees = {"masse_volumique": (1100, "kg/m3"), "coefficient_poisson": (.495, "-"),
               "mr_c10": (.5, "MPa"), "mr_c01": (.2, "MPa")} if hyper else {
                   "masse_volumique": (7850, "kg/m3"), "coefficient_poisson": (.3, "-"), "module_young": (210, "GPa")}
    mat = rm.Materiau("Materiau de reference", "elastomere" if hyper else "elasto_plastique",
                      valeurs={k: rm.Valeur(*v) for k, v in donnees.items()})
    return replace(ressources, materiaux=[mat], contacts=rk.Bibliotheque(
        contacts=[recette_contact(ressources.catalogue)] if contact else []))


def construire(nom, ressources):
    if nom not in CAS:
        raise ValueError(nom)
    hyper, contact, rigide = nom == "hyperelastique", nom == "contact", nom == "rigide"
    m = blocs([(0., 1.), (1.15, 2.15)] if contact else [(0., 10.)], nom == "quadratique")
    pieces = {1: "Bloc fixe" if contact else "Eprouvette"}
    if contact:
        pieces[2] = "Bloc mobile"
    res = ressources_reference(ressources, hyper, contact)
    d = dc.Definitions(materiaux=[dc.materiau("Materiau", res.materiaux[0].nom,
                                               "mooney_rivlin" if hyper else "elastique", pieces)])
    fin = .03 if hyper else .001
    c = ca.Calcul(fin=str(fin), historique=str(fin/200), sorties=[])
    selections, mesures = [], []

    def face(nom, tag):
        selections.append(fm.SelectionNommee(nom, [fm.FaceRetenue(tag)]))
        return tuple(int(m.noeuds_ids[i]) for i in m.noeuds_de_faces([tag])[0])

    def noeuds(nom, ids):
        s = fm.SelectionNommee(nom)
        s.definir_maillage(list(ids), [], m.empreinte())
        selections.append(s)
        return tuple(ids)

    def bcs(nom, cible, ddl):
        d.conditions.append(dc.condition(dc.BCS, nom, selection=cible, ddl=ddl))

    def charge(genre, valeur, cible):
        c.charges.append(dict(nom="Rampe", genre=genre, axe="Z", selection=cible,
                             courbe=f"0 0\n{.8*fin:.12g} {valeur}\n{fin:.12g} {valeur}", repartition="aire"))

    def suivi(genre, cible):
        c.suivis.append(dict(genre=genre, selection=cible))

    if rigide:
        ids = noeuds("Bloc", tuple(map(int, m.noeuds_ids)))
        d.references = [dc.reference("Reference", xyz=("1", "1", "5"))]
        d.rigides = [dc.rigide("Corps", dc.RBODY, "Reference", ["Bloc"])]
        bcs("Guidage", "Reference", [True, True, False, True, True, True])
        charge("IMPDISP", .1, "Reference")
        suivi("D", "Bloc")
        suivi("D", "Reference")
        mesures.append(Mesure("Translation rigide", "DZ", (*ids, int(m.noeuds_ids.max())+1), .099, .101, "mm"))
    elif contact:
        fixe = noeuds("Fixe", tuple(range(1, 9)))
        haut = face("Haut", 8)
        bas_mobile = face("Bas_mobile", 7)
        noeuds("Ancre", (13,))
        noeuds("Guide", (14,))
        bcs("Support", "Fixe", [True]*3+[False]*3)
        bcs("Ancrage", "Ancre", [True, True, False, False, False, False])
        bcs("Guidage", "Guide", [False, True, False, False, False, False])
        d.contacts = [dc.contact("Contact", res.contacts.contacts[0].nom, {"fixe": [1], "mobile": [2]})]
        charge("IMPDISP", -.17, "Haut")
        suivi("D", "Haut")
        suivi("D", "Bas_mobile")
        suivi("REAC", "Fixe")
        mesures.extend([Mesure("Déplacement commandé", "DZ", haut, -.171, -.169, "mm"),
                        Mesure("Non traversée et fermeture", "DZ", bas_mobile, -.155, -.07, "mm"),
                        Mesure("Réaction transmise", "REACZ", fixe, 1., 1e6, "N", "somme_absolue")])
    else:
        base, haut = face("Base", 1), face("Haut", 2)
        noeuds("Ancre", (1,))
        noeuds("Guide", (2,))
        bcs("Appui axial", "Base", [False, False, True, False, False, False])
        bcs("Ancrage", "Ancre", [True, True, False, False, False, False])
        bcs("Guidage", "Guide", [False, True, False, False, False, False])
        valeur = .01 if nom == "traction" else (1. if hyper else -.01)
        force = 840.  # EA/L * 0,01, E = 210000 MPa, A = 4 mm², L = 10 mm
        if nom == "traction":
            charge(DISTRIBUEE, force, "Haut")
        else:
            charge("IMPDISP", valeur, "Haut")
        suivi("D", "Haut")
        suivi("REAC", "Base")
        if hyper:
            # Incompressible Mooney-Rivlin : force nominale A*2*(C10+C01/lambda)*(lambda-lambda^-2).
            lam = 1.1
            force = 4*2*(.5+.2/lam)*(lam-lam**-2)
        # Tolérances initiales à confronter au solveur (dynamique résiduelle,
        # compressibilité de LAW42 et intégration des solides).
        tol = .12 if hyper else .05
        mesures.extend([Mesure("Déplacement axial", "DZ", haut, valeur-abs(valeur)*.03, valeur+abs(valeur)*.03, "mm"),
                        Mesure("Réaction totale", "REACZ", base, force*(1-tol), force*(1+tol), "N", "somme_absolue")])
    return Cas(nom, m, pieces, selections, d, c, mesures, res)
