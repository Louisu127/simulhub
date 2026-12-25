# -*- coding: utf-8 -*-
"""SimulHub — test_hub_articulations.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-25, nœuds secondaires, AR6) ; 1.0 (2026-12-22, M6 : articulations, ressorts, jeux et cumuls)

Cartes relues colonne par colonne, contrôles AR1–AR5, DC17–DC18, LI7–LI8 et
JX1–JX5, sans Qt ni Gmsh. Les formats viennent de la documentation Radioss :
ces tests ne prouvent pas qu'un Starter les accepte.
"""
import json
import math
from types import SimpleNamespace

import numpy as np
import pytest

from mailleur import hub_articulations as ha, hub_calcul as ca, hub_definitions_cao as dc
from mailleur import hub_fichier_modele as fm, hub_jeux as hj, hub_liaisons as hl
from test_hub_liaisons import Cas, bloc

__version__ = "1.1"


def mecanisme(dossier, genre=ha.PIVOT, b=("1", "0", "0"), points=(), **reglages):
    """Deux blocs, chacun dans un corps rigide, reliés par une articulation entre P1 et P2."""
    cas = Cas(dossier, "TYPE24")
    cas.defs = dc.Definitions(
        references=[dc.reference("P1", xyz=("1", "0", "0")), dc.reference("P2", xyz=b),
                    *[dc.reference(n, xyz=xyz) for n, xyz in points]],
        rigides=[dc.rigide("Corps A", dc.RBODY, "P1", ["Face A"]), dc.rigide("Corps B", dc.RBODY, "P2", ["Face B"])],
        articulations=[ha.articulation("Charnière", genre, "P1", "P2", **reglages)])
    return cas


def champs(ligne, largeurs):
    rendu, i = [], 0
    for largeur in largeurs:
        rendu.append(ligne[i:i + largeur].strip())
        i += largeur
    return rendu


def donnees(texte, carte):
    """Lignes de la carte sans titre ni commentaires."""
    return [l for l in bloc(texte, carte)[1:] if not l.startswith("#")]


def test_pivot_complet(tmp_path):
    """AR1, AR3 : pièce, propriété, élément et repère ; angles écrits en radians."""
    cas = mecanisme(tmp_path, axe="Y", reglages={"Rx": {
        "raideur": "100", "amortissement": "0,5", "min": "-30", "max": "45", "raideur_butee": "1e6",
        "frottement": "12"}})
    texte = cas.generer().copie.read_text(encoding="latin-1")
    prop = donnees(texte, "/PROP/TYPE45/3")
    type_, kn, scf, cr, capteur, s1, s2 = champs(prop[0], (10, 20, 20, 20, 10, 10, 10))
    assert (type_, float(kn), float(scf), float(cr), capteur) == ("2", 0, 0, 0, "0") and s1 == s2 == "1"
    assert len(prop) == 4                                                   # un seul degré libre
    k, fct, mini, maxi, icomb = champs(prop[1], (20, 10, 20, 20, 10))
    assert float(k) == 100 and (fct, icomb) == ("0", "0")
    assert (float(mini), float(maxi)) == pytest.approx((math.radians(-30), math.radians(45)))
    assert float(champs(prop[2], (20, 10))[0]) == .5
    assert [float(v) for v in champs(prop[3], (20, 20, 10))] == [1e6, 12, 0]
    assert bloc(texte, "/PART/3")[1].split() == ["3", "0", "0"]
    numero, a, b = donnees("x/SPRING/3\n\n" + texte.split("/SPRING/3\n")[1], "/SPRING/3")[0].split()
    assert numero == "3" and a != b
    noeuds = {l.split()[0]: l for l in bloc(texte, "/NODE") if l.strip()}
    assert a in noeuds and b in noeuds
    # /SKEW/FIX : X = Y' × Z' doit être l'axe Y demandé.
    y, z = [np.array([float(v) for v in l.split()]) for l in bloc(texte, "/SKEW/FIX/1")[2:4]]
    assert np.allclose(np.cross(y, z), [0, 1, 0])



def _corps_et_ressort(texte):
    """{nœud maître: nœuds secondaires} et les deux nœuds du /SPRING."""
    groupes = {}
    for b in texte.split("/GRNOD/NODE/")[1:]:
        lignes = b.split("\n/")[0].splitlines()
        groupes[lignes[0]] = {n for l in lignes[2:] for n in l.split()}
    corps = {}
    for b in texte.split("/RBODY/")[1:]:
        ligne = next(l for l in b.splitlines()[2:] if not l.startswith("#"))
        corps[ligne[:10].strip()] = groupes[ligne[60:70].strip()]
    return corps, next(l for l in texte.split("/SPRING/")[1].splitlines()[1:] if not l.startswith("#")).split()[1:]


def test_articulation_sur_noeuds_secondaires(tmp_path):
    """AR6 : le Starter refuse un nœud maître (erreur 1768, essai du 2026-12-25)."""
    cas = mecanisme(tmp_path)
    texte = cas.generer().copie.read_text(encoding="latin-1")
    corps, bouts = _corps_et_ressort(texte)
    assert len(corps) == 2 and not set(bouts) & set(corps)
    assert [sum(n in g for n in bouts) for g in corps.values()] == [1, 1]            # un bout par corps
    position = {l.split()[0]: l.split()[1:] for l in bloc(texte, "/NODE") if l.strip()}
    assert [position[m] for m in corps] == [position[n] for n in bouts]              # au même endroit
    # Deux articulations sur le même maître partagent son nœud secondaire.
    cas.defs.articulations.append(ha.articulation("Seconde", ha.ROTULE, "P2", "P1"))
    texte = cas.generer().copie.read_text(encoding="latin-1")
    assert len([l for l in bloc(texte, "/NODE") if l.strip()]) == len(position)


def test_ressort_reste_sur_le_maitre(tmp_path):
    """AR6 : /PROP/TYPE4 n'est pas concerné, aucun nœud n'est ajouté."""
    cas = mecanisme(tmp_path, ha.RESSORT, b=("5", "0", "0"), reglages={"ressort": {"masse": "1e-6", "raideur": "2"}})
    corps, bouts = _corps_et_ressort(cas.generer().copie.read_text(encoding="latin-1"))
    assert set(bouts) == set(corps)


@pytest.mark.parametrize("genre", [g for g in ha.GENRES if g not in (ha.RESSORT, ha.ELASTIQUE)])
def test_seuls_les_degres_libres_ont_des_lignes(tmp_path, genre):
    texte = mecanisme(tmp_path, genre).generer().copie.read_text(encoding="latin-1")
    lignes = donnees(texte, "/PROP/TYPE45/3")
    numero, libres = ha.LIBRES[genre]
    assert int(lignes[0][:10]) == numero and len(lignes) == 1 + 3 * len(libres)
    assert all(not float(l[:20]) for l in lignes[1:])                       # AR4 : rien d'activé


def test_repere_local_de_l_axe():
    """L'axe Z d'un repère tourné devient X local, trièdre direct."""
    l = ha.articulation("J", axe="Z", repere=[[1, 1, 1], [0, 1, 1], [1, 1, 5]])
    axes = ha.axes_locaux(l)
    assert np.allclose(axes[0], [0, 0, 1]) and np.isclose(np.linalg.det(axes), 1)


def test_ressort(tmp_path):
    cas = mecanisme(tmp_path, ha.RESSORT, b=("5", "0", "0"),
                    reglages={"ressort": {"masse": "1e-6", "raideur": "200", "amortissement": "3"}})
    texte = cas.generer().copie.read_text(encoding="latin-1")
    lignes = donnees(texte, "/PROP/TYPE4/3")
    assert len(lignes) == 4 and float(lignes[0][:20]) == 1e-6 and lignes[0][50:].split() == ["0"] * 3
    assert [float(v) for v in lignes[1].split()] == [200, 3, 0, 0, 0]
    assert "/SKEW/" not in texte
    # Points confondus : pas de direction.
    cas.defs.references[1]["xyz"] = ["1", "0", "0"]
    with pytest.raises(ValueError, match="confondus"):
        cas.generer()


def test_ressort_vers_un_point_bloque(tmp_path):
    """AR2 : un ressort peut être tenu au bâti, une articulation non."""
    cas = mecanisme(tmp_path, ha.RESSORT, b=("5", "0", "0"), reglages={"ressort": {"masse": "1e-6", "raideur": "2"}})
    cas.defs.rigides.pop()
    assert any("n'est pas" in p for p in cas.defs.problemes())
    cas.defs.conditions = [dc.condition(dc.BCS, "Bâti", selection="P2", ddl=(True,) * 6)]
    assert not cas.defs.problemes() and "/PROP/TYPE4/" in cas.generer().copie.read_text(encoding="latin-1")
    cas.defs.articulations[0]["genre"] = ha.PIVOT
    assert any("bâti" in p for p in cas.defs.problemes())


@pytest.mark.parametrize("changement, motif", [
    ({"b": "P1"}, "deux points différents"), ({"b": ""}, "deux points différents"), ({"axe": "W"}, "axe"),
    ({"genre": "VIS"}, "inconnue"), ({"blocage": "-1"}, "négative"), ({"blocage": "abc"}, "invalide"),
    ({"reglages": {"Rx": {"raideur": "-1"}}}, "négatifs"), ({"reglages": {"Rx": {"max": "10"}}}, "raideur de butée"),
    ({"reglages": {"Rx": {"min": "5", "raideur_butee": "1"}}}, "butée basse"),
    ({"genre": ha.ELASTIQUE}, "au moins une raideur"), ({"genre": ha.RESSORT}, "masse"),
    ({"repere": [[0, 0, 0], [0, 0, 1], [0, 0, 2]]}, "Repère local")])
def test_refus(tmp_path, changement, motif):
    cas = mecanisme(tmp_path)
    assert not cas.defs.problemes()
    cas.defs.articulations[0].update(changement)
    assert any(motif in p for p in cas.defs.problemes())
    cas.defs.articulations[0]["actif"] = False
    assert not [p for p in cas.defs.problemes() if motif in p and "inconnue" not in p]


def test_points_entraines(tmp_path):
    """DC17 : le point rejoint le groupe du corps ; sans masse, la raideur de blocage est exigée (AR4)."""
    cas = mecanisme(tmp_path, points=[("Axe A", ("1", "1", "0"))])
    cas.defs.rigides[0]["points"] = ["Axe A"]
    cas.defs.articulations[0]["a"] = "Axe A"
    assert any("raideur de blocage" in p for p in cas.defs.problemes())
    cas.defs.articulations[0]["blocage"] = "1e5"
    texte = cas.generer().copie.read_text(encoding="latin-1")
    numero = next(l.split()[0] for l in bloc(texte, "/NODE") if l.split()[1:] and
                  [float(v) for v in l.split()[1:]] == [1, 1, 0] and int(l.split()[0]) > 26)
    groupe = next(b for b in texte.split("/GRNOD/NODE/")[1:] if b.splitlines()[1] == "Corps_A").split("\n/")[0]
    assert numero in groupe.split()
    assert float(champs(donnees(texte, "/PROP/TYPE45/3")[0], (10, 20))[1]) == 1e5
    # Le point décalé hors de l'axe est signalé, pas refusé.
    _, remarques = hl.interactions(cas.defs, cas.m, cas.selections)
    assert any("hors de l'axe" in r for r in remarques)
    # Un point ne suit qu'un corps, et le même corps des deux côtés n'a pas de sens.
    cas.defs.rigides[1]["points"] = ["Axe A"]
    assert any("appartient déjà" in p for p in cas.defs.problemes())
    del cas.defs.rigides[1]["points"]
    cas.defs.articulations[0]["b"] = "P1"
    assert any("même corps" in p for p in cas.defs.problemes())


def test_shm_format_et_noms(tmp_path):
    """DC18, MF16 : format 8 seulement si besoin, aller-retour, renommage et suppression suivis."""
    cas = mecanisme(tmp_path, points=[("Axe A", ("1", "1", "0"))])
    cas.defs.rigides[0]["points"] = ["Axe A"]
    m = fm.ModeleSimulHub(chemin=tmp_path / "x.shm", cao=tmp_path / "x.step")
    m.definitions = dc.Definitions().en_dict()
    assert m.en_dict()["version_format"] == 1 and "articulations" not in m.definitions
    m.definitions = cas.defs.en_dict()
    fm.ecrire(m)
    assert json.loads(m.chemin.read_text(encoding="utf-8"))["version_format"] == 8
    relu = dc.Definitions.de_dict(fm.lire(m.chemin).definitions)
    assert relu.articulations == cas.defs.articulations and relu.rigides == cas.defs.rigides
    relu.renommer_reference("p1", "Moyeu")
    relu.renommer_reference("Axe A", "Axe")
    assert relu.articulations[0]["a"] == "Moyeu" and relu.rigides[0]["points"] == ["Axe"]
    relu.renommer_reference("Axe", "")
    assert "points" not in relu.rigides[0]
    with pytest.raises(dc.ErreurDefinitions):
        dc.Definitions.de_dict({"articulations": [{"nom": "J", "reglages": {"Rx": 3}}]})


def test_ancienne_chaine_refuse():
    defs = dc.Definitions(articulations=[ha.articulation("J")])
    with pytest.raises(dc.ErreurDefinitions, match="native"):
        dc.composer(SimpleNamespace(pieces={}, cartes=[]), defs, {}, None)


def test_mouvement_impose_sur_des_noeuds_lies(tmp_path):
    """LI7 : signalé sur les nœuds esclaves, pas sur le point maître."""
    cas = mecanisme(tmp_path)
    charge = {"nom": "Vérin", "actif": True, "genre": "IMPVEL", "selection": "Face A"}
    dits = hl.interactions(cas.defs, cas.m, cas.selections, charges=[charge])[1]
    assert any("Vérin" in r and "Corps A" in r for r in dits)
    assert not hl.interactions(cas.defs, cas.m, cas.selections, charges=[dict(charge, selection="P1")])[1]


def test_chaine_et_boucle_de_type2():
    """LI7, par ensembles de nœuds."""
    un, deux, trois = np.array([1, 2]), np.array([3, 4]), np.array([5, 6])
    assert not hl._cumuls_type2([("A", un, deux), ("B", trois, deux)])
    assert "chaîne" in hl._cumuls_type2([("A", un, deux), ("B", deux, trois)])[0]
    assert "boucle" in hl._cumuls_type2([("A", un, deux), ("B", deux, un)])[0]
    assert "communs" in hl._cumuls_type2([("A", un, deux), ("B", un, trois)])[0]


def ecarter(cas, x):
    """Place le second bloc à l'abscisse `x` de son origine (blocs unitaires)."""
    n = len(cas.m.noeuds) // 2
    cas.m.noeuds[n:] = cas.m.noeuds[:n] + [x, .1, .1]


@pytest.mark.parametrize("k", [4, 6, 8, 10, 15, 20])
def test_peau_tournee_vers_l_exterieur(tmp_path, k):
    m = Cas(tmp_path, "TYPE24", k).m
    facettes = hj.peau(m, pieces=[1])
    t = hj._triangles(facettes)
    volume = np.einsum("ij,ij->i", m.noeuds[t[:, 0]], np.cross(m.noeuds[t[:, 1]], m.noeuds[t[:, 2]])).sum() / 6
    assert volume > 0 and len(hj.peau(m, faces=[1])) == 1


def test_jeu_et_penetration(tmp_path):
    cas = Cas(tmp_path, "TYPE24")
    cas.selections.pop()                                  # liée au maillage d'avant le déplacement
    cas.defs.contacts = [dc.contact("Choc", "TYPE24", {"secondaire": [1], "principal": [2]})]
    mesurer = lambda: hj.mesurer(cas.defs, cas.m, cas.selections, cas.res.contacts.contacts)[0]
    assert (mesurer().etat, mesurer().jeu) == (hj.JEU, None) and "supérieur" in mesurer().phrase()
    ecarter(cas, 1.25)
    assert mesurer().jeu == pytest.approx(.25) and not mesurer().anormale
    ecarter(cas, .8)
    mesure = mesurer()
    assert mesure.etat == hj.PENETRATION and mesure.anormale and mesure.profondeur == pytest.approx(.1)
    assert set(mesure.noeuds) <= set(cas.m.noeuds_ids.tolist())
    assert any("dans la matière" in l for l in cas.generer().lignes)         # dit, sans bloquer
    cas.defs.contacts[0]["actif"] = False
    assert not hj.mesurer(cas.defs, cas.m, cas.selections, cas.res.contacts.contacts)


def test_jeu_non_applicable(tmp_path):
    """JX4 : collage, côté sans surface."""
    for genre, motif in (("TYPE2", "collage"), ("TYPE16", "surface")):
        cas = Cas(tmp_path, genre)
        mesure = hj.mesurer(cas.defs, cas.m, cas.selections, cas.res.contacts.contacts)[0]
        assert mesure.etat == hj.NON_APPLICABLE and motif in mesure.motif and not mesure.anormale


def test_peau_ouverte_ne_compte_que_derriere_la_face():
    """JX3 : un nœud à côté du bord n'est pas une pénétration."""
    noeuds = np.array([[0., 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]])
    triangles = np.array([[0, 1, 2], [0, 2, 3]])                             # normale +Z
    points = np.array([[.5, .5, -.2], [1.4, .5, -.2], [.5, .5, .3], [.5, .5, -50]])
    d, portee = hj._penetrations(points, triangles, noeuds)
    assert portee == 2 and d[0] == pytest.approx(-.2) and np.isnan(d[1]) and d[2] == pytest.approx(.3)
    assert np.isnan(d[3])


def test_gapmin_compare_au_jeu():
    """JX5 : seulement un paramètre de longueur."""
    recette = SimpleNamespace(parametres=[SimpleNamespace(nom="g", unite="mm")])
    interface = SimpleNamespace(lignes=[SimpleNamespace(champs=("GAP",), sources=("@parametre:g",))])
    assert hj._gapmin(recette, interface, {"g": .5}) == .5 and hj._gapmin(recette, interface, {"g": None}) is None
    mesure = hj.Mesure("C", "I", hj.JEU, jeu=.2, gapmin=.5)
    assert mesure.anormale and "Gapmin" in mesure.phrase()
