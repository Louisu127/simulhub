# -*- coding: utf-8 -*-
"""SimulHub — test_hub_liaisons.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-22, lot M6 : contacts et liaisons)

Contacts sur sélections nommées (DC16), contrôles LI1–LI4 et cartes du
Starter relues, sans Qt ni Gmsh. Le catalogue est écrit à la main : ces tests
ne prouvent rien sur les .cfg réels, ni sur le comportement du solveur.
"""
import copy
from types import SimpleNamespace

import numpy as np
import pytest

from mailleur import hub_calcul as ca, hub_definitions_cao as dc, hub_export_rad as ex
from mailleur import hub_fichier_modele as fm, hub_liaisons as hl, hub_maillage_cao as mc
from radcoeur import rad_contacts as rk, rad_materiaux
from test_hub_contacts_quadratiques import catalogue as catalogue_16, gabarit
from test_hub_definitions_cao import _avec_begin
from test_hub_export_rad import solide
from radcoeur.rad_cartes import Carte, analyser_format, Gabarit, nommer_champs

__version__ = "1.0"

FMT2 = "%10d%10d%10d%10d"
ENTETES = {"TYPE2": "# grnd_IDs  surf_IDm    Ignore  Spotflag", "TYPE24": "# surf_ID1  surf_ID2      Istf    Irem_i"}


def catalogue():
    """TYPE16 (nœuds / solides), TYPE2 (nœuds / surface), TYPE24 (surface / surface)."""
    cat = _avec_begin(catalogue_16())
    titre = gabarit("%-100s", ["TITLE"])
    champs = nommer_champs(analyser_format(FMT2), ["cote_a", "cote_b", "option", "Spotflag"], ENTETES["TYPE2"])
    champs24 = nommer_champs(analyser_format(FMT2), ["cote_a", "cote_b", "option", "Spotflag"], ENTETES["TYPE24"])
    liste = cat.cartes["NODES"].listes
    for cle, famille, alias, gabarits, listes in (
            ("TYPE2", "INTER", "TYPE2", (titre, Gabarit(format=FMT2, champs=champs, commentaire=ENTETES["TYPE2"])), ()),
            ("TYPE24", "INTER", "TYPE24", (titre, Gabarit(format=FMT2, champs=champs24, commentaire=ENTETES["TYPE24"])), ()),
            ("SURF_EXT", "SETS", "SURF_PART_EXT", (titre,), liste)):
        carte = Carte(cle=cle, famille=famille, alias=(alias,), gabarits=gabarits, listes=listes)
        cat.cartes[cle] = carte
        cat._par_alias[alias] = carte
        cat._par_famille[(famille, alias)] = carte
    return cat


CATALOGUE = catalogue()


def recette(genre):
    """Recette proposée depuis le catalogue (K14), ou TYPE16 écrite à la main."""
    if genre == "TYPE16":
        from test_hub_contacts_quadratiques import recette as r16
        r = r16()
        r.nom = "TYPE16"
        r.roles = [rk.Role("secondaire", "Secondaire"), rk.Role("principal", "Principal")]
        noms = {"a": "secondaire", "b": "principal"}
        r.groupes = [rk.GroupeContact(noms[g.role], g.mot_cle) for g in r.groupes]
        r.interfaces[0].lignes[1].sources = ["@groupe:" + g.nom for g in r.groupes]
        return r
    return rk.proposer_recette(CATALOGUE, "/INTER/" + genre, genre)[0]


def ressources(*genres):
    bases = SimpleNamespace(base_id_surf=100, base_id_grnod=1000, base_id_inter=200, base_id_grbric=3000)
    return SimpleNamespace(schema=rad_materiaux.charger_schema(), catalogue=CATALOGUE, materiaux=[],
                           contacts=SimpleNamespace(contacts=[recette(g) for g in genres]),
                           reglages=SimpleNamespace(contacts=bases))


def deux_blocs(k=8):
    """Pièces 1 et 2 disjointes ; face CAO 1 sur la première, 2 sur la seconde."""
    a, b = solide(k), solide(k)
    n = len(a.noeuds)
    return mc.MaillageCAO(
        noeuds_ids=np.arange(11, 11 + 2 * n), noeuds=np.vstack([a.noeuds, b.noeuds + [5, 0, 0]]),
        elements_ids=np.array([101, 102]), elements=np.vstack([a.elements, b.elements + n]),
        elements_pieces=np.array([1, 2]), elements_types=np.array([k, k]),
        faces_tags=np.array([1, 2]), faces_debuts=np.array([0, len(a.faces_noeuds), 2 * len(a.faces_noeuds)]),
        faces_noeuds=np.concatenate([a.faces_noeuds, b.faces_noeuds + n]),
        peau=np.vstack([a.peau, np.where(a.peau >= 0, a.peau + n, -1)]),
        peau_faces=np.array([1, 2]), qualites=np.array([.8, .8]))


class Cas:
    def __init__(self, dossier, genre, k=8):
        self.projet = dossier / "cas.shm"
        self.m = deux_blocs(k)
        self.selections = [fm.SelectionNommee("Face A", [fm.FaceRetenue(1)]),
                           fm.SelectionNommee("Face B", [fm.FaceRetenue(2)])]
        solides = fm.SelectionNommee("Solides B", [])
        solides.definir_maillage([], [102], self.m.empreinte())
        self.selections.append(solides)
        self.res = ressources(genre)
        self.defs = dc.Definitions(contacts=[dc.contact("Liaison", genre, cibles={
            "secondaire": "Face A", "principal": "Solides B" if genre == "TYPE16" else "Face B"})])

    def generer(self):
        return ex.generer(self.projet, self.m, {1: "A", 2: "B"}, self.selections, self.defs, self.res,
                          ca.Calcul(provisoire=True), attendus=ex.empreintes(self.projet))


def bloc(texte, carte):
    return texte.split(carte + "\n")[1].split("\n/")[0].splitlines()


@pytest.mark.parametrize("genre, familles", [
    ("TYPE2", ("/GRNOD/NODE", "/SURF/SEG")), ("TYPE24", ("/SURF/SEG", "/SURF/SEG")),
    ("TYPE16", ("/GRNOD/NODE", "/GRBRIC/BRIC"))])
@pytest.mark.parametrize("k", [4, 6, 8, 10, 15, 20])
def test_cartes_du_starter_referencent_les_selections(tmp_path, genre, familles, k):
    """LI1 : l'interface cite les cartes des sélections, sans en créer d'autres."""
    cas = Cas(tmp_path, genre, k)
    texte = cas.generer().copie.read_text(encoding="latin-1")
    mot = "/INTER/LAGMUL/TYPE16" if genre == "TYPE16" else "/INTER/" + genre
    champs = bloc(texte, mot + "/200" if f"{mot}/200\n" in texte else mot + "/201")[-1].split()
    titres = [bloc(texte, f"{famille}/{numero}")[0] for famille, numero in zip(familles, champs)]
    assert titres == ["Face_A", "Solides_B" if genre == "TYPE16" else "Face_B"]
    for absent in ("/SURF/PART", "/GRNOD/PART", "/GRBRIC/PART"):
        assert absent not in texte
    assert not mc.faces_d_elements(cas.m, [1])[1]


def test_pieces_et_selection_dans_un_meme_contact(tmp_path):
    cas = Cas(tmp_path, "TYPE24")
    cas.defs.contacts = [dc.contact("Mixte", "TYPE24", {"principal": [2]}, cibles={"secondaire": "Face A"})]
    texte = cas.generer().copie.read_text(encoding="latin-1")
    assert texte.count("/SURF/PART/EXT/") == 1
    a, b = texte.split("/INTER/TYPE24/")[1].split("\n/")[0].splitlines()[-1].split()[:2]
    assert bloc(texte, f"/SURF/SEG/{a}")[0] == "Face_A"
    assert f"/SURF/PART/EXT/{b}\n" in texte


def test_shm_aller_retour_et_lecteur_ancien():
    """DC16 : clé absente si vide ; rôle vide pour un ancien lecteur, donc refus."""
    ancien = dc.contact("C", "R", {"a": [1], "b": [2]})
    assert "cibles" not in ancien
    d = dc.Definitions(contacts=[dc.contact("C", "R", {"b": [2]}, cibles={"a": "Face A", "x": ""})])
    relu = dc.Definitions.de_dict(copy.deepcopy(d.en_dict()))
    assert relu.contacts == d.contacts
    assert relu.contacts[0]["cibles"] == {"a": "Face A"}
    assert relu.contacts[0]["roles"] == {"a": [], "b": [2]}
    assert not relu.problemes({2}, ["Face A"])
    assert relu.renommer_selection("face a", "Dessus") and relu.contacts[0]["cibles"] == {"a": "Dessus"}
    assert relu.oublier_selection("Dessus")
    assert any("rôle" in m for m in relu.problemes({2}, []))
    with pytest.raises(dc.ErreurDefinitions):
        dc.contact("C", "R", cibles=["Face A"])


@pytest.mark.parametrize("roles, cibles, motif", [
    ({"a": [1], "b": [2]}, {"a": "Face A"}, "OU"),
    ({"b": [2]}, {"a": "Perdue"}, "pas de sélection"),
    ({}, {"a": "Face A", "b": "face a"}, "deux rôles")])
def test_cibles_invalides(roles, cibles, motif):
    d = dc.Definitions(contacts=[dc.contact("C", "R", roles, cibles=cibles)])
    assert any(motif in m for m in d.problemes({1, 2}, ["Face A"]))


@pytest.mark.parametrize("genre, role, nom, motif", [
    ("TYPE24", "principal", "Solides B", "uniquement des faces"),
    ("TYPE16", "principal", "Face B", "éléments du maillage"),
    ("TYPE2", "secondaire", "Vide", "est vide"),
    ("TYPE2", "autre", "Face A", "absent de la recette")])
def test_cible_incompatible_avec_le_role(tmp_path, genre, role, nom, motif):
    cas = Cas(tmp_path, genre)
    cas.selections.append(fm.SelectionNommee("Vide", []))
    cas.defs.contacts[0]["cibles"][role] = nom
    problemes = ex.problemes_affectations(cas.defs, {1: {8}, 2: {8}}, cas.res, True, selections=cas.selections)
    assert any(motif in p for p in problemes), problemes


def test_composition_a_blanc_nomme_la_ligne(tmp_path):
    """LI2 : une carte absente du catalogue est refusée avant la génération."""
    cas = Cas(tmp_path, "TYPE2")
    args = (cas.defs, {1: {8}, 2: {8}}, cas.res, True)
    assert ex.problemes_affectations(*args, selections=cas.selections) == []
    cas.res.contacts.contacts[0].interfaces[0].mot_cle = "/INTER/TYPE99"
    problemes = ex.problemes_affectations(*args, selections=cas.selections)
    assert problemes and problemes[0].startswith("Liaison :")


def test_refus_ne_touche_pas_la_paire(tmp_path):
    cas = Cas(tmp_path, "TYPE2")
    cas.generer()
    avant = ex.empreintes(cas.projet)
    cas.selections[0].faces_perdues.append(fm.FaceRetenue(1))
    with pytest.raises(ValueError):
        cas.generer()
    assert ex.empreintes(cas.projet) == avant


def test_selection_d_un_autre_maillage_refusee(tmp_path):
    cas = Cas(tmp_path, "TYPE16")
    cas.selections[2].empreinte_maillage = "ancienne"
    with pytest.raises(ValueError, match="Solides B"):
        cas.generer()
    assert not cas.projet.with_name("cas_0000.rad").exists()


def test_surface_a_deux_cotes_refusee(tmp_path):
    cas = Cas(tmp_path, "TYPE24")
    cas.m.elements[1, :4] = cas.m.elements[0, :4]          # la face 1 touche les deux solides
    refus, _ = hl.interactions(cas.defs, cas.m, cas.selections[:2], cas.res.contacts.contacts)
    assert any("Face A" in r and "un seul côté" in r for r in refus)
    assert not hl.interactions(cas.defs, cas.m, cas.selections[:2], cas.res.contacts.contacts, {1: (1,), 2: (2,)})[0]


def test_ancienne_chaine_refuse_les_selections(tmp_path):
    cas = Cas(tmp_path, "TYPE2")
    copie = tmp_path / "x_0000.rad"
    from test_hub_definitions_cao import STARTER, NOMS
    from radcoeur import rad_edition as ed
    copie.write_text(STARTER, encoding="latin-1")
    ed.garder_original(copie)
    with pytest.raises(dc.ErreurDefinitions, match="génération native"):
        dc.appliquer(copie, cas.defs, NOMS, cas.res)
    assert copie.read_text(encoding="latin-1") == STARTER


# --- nœuds partagés (LI3, LI4) -------------------------------------------------------------

def _rigides(genre_a, genre_b, ddl_a=(True,) * 6, ddl_b=(True,) * 6):
    return [dc.rigide("R1", genre_a, "P1", ["Face A"], ddl=ddl_a), dc.rigide("R2", genre_b, "P2", ["Face A bis"], ddl=ddl_b)]


@pytest.mark.parametrize("a, b, ddl_b, refuse", [
    (dc.RBODY, dc.RBODY, (True,) * 6, True), (dc.RBODY, dc.RBE2, (True,) * 6, True),
    (dc.RBE2, dc.RBE2, (True,) * 6, True), (dc.RBE2, dc.RBE2, (False,) * 3 + (True,) * 3, False),
    (dc.RBODY, dc.RBE3, (True,) * 6, False)])
def test_noeuds_de_deux_liaisons_rigides(tmp_path, a, b, ddl_b, refuse):
    cas = Cas(tmp_path, "TYPE2")
    cas.selections.append(fm.SelectionNommee("Face A bis", [fm.FaceRetenue(1)]))
    ddl_a = (True,) * 3 + (False,) * 3 if a == dc.RBE2 and not refuse else (True,) * 6
    cas.defs = dc.Definitions(rigides=_rigides(a, b, ddl_a, ddl_b))
    refus, _ = hl.interactions(cas.defs, cas.m, cas.selections)
    assert bool(refus) is refuse
    cas.defs.rigides[1]["actif"] = False
    assert hl.interactions(cas.defs, cas.m, cas.selections) == ([], [])


def test_type2_cumuls_et_noeuds_communs(tmp_path):
    cas = Cas(tmp_path, "TYPE2")
    cas.defs.conditions = [dc.condition(dc.BCS, "Fixe", selection="Face A", ddl=[1] * 6)]
    recettes = cas.res.contacts.contacts
    refus, remarques = hl.interactions(cas.defs, cas.m, cas.selections, recettes)
    assert not refus and any("Fixe" in r and "Spotflag" in r for r in remarques)
    assert any("Spotflag" in l for l in cas.generer().lignes)            # dite aussi dans le rapport
    recettes[0].interfaces[0].lignes[1].sources[3] = "=28"
    assert hl.interactions(cas.defs, cas.m, cas.selections, recettes) == ([], [])
    cas.defs.conditions = []
    cas.m.elements[1, 0] = cas.m.elements[0, 0]
    cas.defs.contacts = [dc.contact("Collée", "TYPE2", {"secondaire": [1], "principal": [2]})]
    assert any("nœuds communs" in r for r in hl.interactions(cas.defs, cas.m, cas.selections, recettes)[1])


def test_blocage_sur_esclaves_et_second_ordre(tmp_path):
    cas = Cas(tmp_path, "TYPE24", 20)
    cas.defs.rigides = [dc.rigide("R1", dc.RBODY, "P1", ["Face A"])]
    cas.defs.conditions = [dc.condition(dc.BCS, "Fixe", pieces=[1], ddl=[1, 0, 0, 0, 0, 0])]
    _, remarques = hl.interactions(cas.defs, cas.m, cas.selections, cas.res.contacts.contacts)
    assert any("point de référence" in r for r in remarques)
    assert sum("second ordre" in r for r in remarques) == 2
