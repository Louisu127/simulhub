# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_demonstrations.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.13 (2026-12-25 : avertissement de la traction) ; 1.12 (2026-12-25 : tube en Isolid 17) ; 1.11 (2026-12-25 : tube écrasé de 75 mm) ; 1.10 (2026-12-25 : écrasement de tube) ; 1.9 (2026-12-25 : traction, striction raffinée) ; 1.8 (2026-12-25 : traction jusqu'à rupture) ; 1.7 (2026-12-25 : levier sur pivot) ; 1.6 (2026-12-25 : contact de démonstration) ; 1.5 (2026-12-25 : élastomère entre deux plateaux, Istf 4) ; 1.4 (2026-12-24 : compression d'un élastomère) ; 1.3 (2026-12-24 : bibliothèques de départ, plaque plastique seule) ; 1.2 (2026-12-24 : loi des matériaux livrés) ; 1.1 (2026-12-24 : bille sur plaque) ; 1.0 (2026-12-24 : lot M10, poutre en flexion)
================================================================================

ROLE DU MODULE
--------------
Vérifie les études de démonstration LIVRÉES dans exemples/Demonstrations/, pas
une copie refabriquée : elles doivent s'ouvrir, se mailler et produire leurs
deux .rad comme dans le bureau. Aucun solveur n'est lancé ici.

INVARIANTS PROTÉGÉS
-------------------
DT1 L'étude livrée est reconnue par le .ini livré et se rouvre sans réparation.
DT2 La charge écrite dans le .rad a la résultante annoncée, dans le bon sens.
DT3 Le modèle livré correspond aux valeurs théoriques documentées
    (docs/demonstrations.md, theorie_poutre).
DT4 Les matériaux et contacts cités par une étude sont dans les bibliothèques livrées,
    chaque matériau avec la loi que l'étude utilise.
DT6 Une étude livrée se génère sans rien importer ni activer : seules les
    bibliothèques posées par l'installeur (IS5) servent, toutes les lignes sont actives.
DT5 Le script ne remplace pas une étude existante sans demande (DM4).
Les tests qui maillent sont ignorés sans gmsh. Les cartes matériaux viennent
des gabarits d'essai de RadEdit : les CFG réels ne sont pas dans le dépôt.
"""
from __future__ import annotations

import importlib.util
import re
import shutil
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from coeur import hub_core
from mailleur import hub_definitions_cao as dc, hub_export_rad as ex, hub_fichier_modele as fm
from mailleur import hub_lanceur as hl, hub_maillage_cao as mc
from radcoeur import rad_cartes as rc, rad_contacts as rk, rad_materiaux as rm
from tests.test_hub_cas_reference import ressources_d_essai
from vue3d.hub_maillage import lire_rad

__version__ = "1.5"

DEPOT = Path(__file__).resolve().parents[1]
MATERIAUX = DEPOT / "bibliotheques" / "materiaux_demonstration.json"


def _script():
    chemin = DEPOT / "outils" / "demonstrations" / "creer_etudes.py"
    spec = importlib.util.spec_from_file_location("creer_etudes", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ce = _script()
POUTRE = DEPOT / "exemples" / ce.PROJET / ce.POUTRE
BILLE = DEPOT / "exemples" / ce.PROJET / ce.BILLE
MODELES = {"poutre": POUTRE / "modele" / "poutre.shm", "bille_plaque": BILLE / "modele" / "bille_plaque.shm",
           "cylindre": DEPOT / "exemples" / ce.PROJET / ce.ELASTOMERE / "modele" / "cylindre.shm",
           "levier": DEPOT / "exemples" / ce.PROJET / ce.LEVIER / "modele" / "levier.shm",
           "eprouvette": DEPOT / "exemples" / ce.PROJET / ce.TRACTION / "modele" / "eprouvette.shm",
           "tube": DEPOT / "exemples" / ce.PROJET / ce.TUBE / "modele" / "tube.shm"}
CONTACTS = DEPOT / "bibliotheques" / "contacts_courants.json"
T = ce.theorie_poutre()
H = ce.theorie_bille()
H_E = ce.theorie_elastomere()


def test_theorie_de_la_poutre():
    """DT3 : valeurs écrites dans la documentation, recalculées."""
    assert T["fleche"] == pytest.approx(1.524, abs=1e-3)
    assert T["contrainte"] == pytest.approx(120.0)
    assert T["energie"] == pytest.approx(152.4, abs=.1)
    assert T["frequence"] == pytest.approx(208.9, abs=.2)
    assert T["residu"] < .01                         # montée = 2 périodes
    assert ce.FIN - ce.MONTEE > 2 * T["periode"]     # deux périodes de palier à lire


def test_theorie_de_la_bille():
    """DT3 : choc de Hertz, valeurs de la documentation."""
    assert H["force_quart"] == pytest.approx(3019, abs=1)
    assert H["duree"] == pytest.approx(50.1e-6, abs=1e-7)
    assert H["ecrasement"] == pytest.approx(.0851, abs=1e-4)
    assert H["energie_quart"] == pytest.approx(102.8, abs=.1)
    assert H["rayon_contact"] > 5 * ce.TAILLE_ZONE                       # contact assez finement maillé
    assert ce.JEU / ce.VITESSE + 1.2 * H["duree"] < ce.FIN_BILLE         # le rebond est visible


def test_theorie_de_l_elastomere():
    """DT3 : valeurs du guide, cas limites de la formule, course quasi statique."""
    t = ce.theorie_elastomere()
    assert t["course"] == pytest.approx(3.125) and t["force_quart"] == pytest.approx(260.2, abs=.1)
    assert ce.force_elastomere(1.) == 0
    # Petite déformation : module d'Young 6 (C10 + C01).
    pente = ce.force_elastomere(1 - 1e-6) / 1e-6 / (np.pi * ce.RAYON_CYLINDRE**2)
    assert pente == pytest.approx(6 * (ce.C10 + ce.C01), rel=1e-4)
    # LAW42 est presque incompressible : Poisson 0,5 redonne la formule, 0,495 s'en écarte peu.
    assert ce.force_elastomere(.75, .4999999) == pytest.approx(t["force"], rel=1e-5)
    assert t["force_quart_compressible"] == pytest.approx(t["force_quart"], rel=.005)
    assert t["rayon"] < ce.RAYON_PLATEAU - 2                             # le plateau déborde toujours
    assert ce.MONTEE_PLATEAU > 40 * t["periode"]


@pytest.mark.parametrize("base", MODELES)
def test_etude_reconnue_par_le_ini_livre(monkeypatch, base):
    """DT1 : projet, étude et étapes, comme dans la liste de SimulHub."""
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", False)
    config = hub_core.charger_configuration(DEPOT / "hub_config.ini", avec_local=False)
    config.racines = [DEPOT / "exemples"]
    projets, journal = hub_core.scanner(config)
    assert journal == []
    projet, = [p for p in projets if p.nom == ce.PROJET]
    etude, = [e for e in projet.etudes if MODELES[base].is_relative_to(e.chemin)]
    etapes = {f.nom: f.etape for f in etude.fichiers}
    assert etapes[base + ".step"] == "geometrie_cao"
    assert etapes[base + ".shm"] != hub_core.ETAPE_NON_CLASSE
    assert hub_core.chemin_modele_simulhub(
        config, MODELES[base].parents[1] / "geometrie" / (base + ".step")).resolve() == MODELES[base].resolve()


@pytest.mark.parametrize("base, selections", [
    ("poutre", ["Encastrement", "Extremite", "Point de mesure"]),
    ("bille_plaque", ["Zone contact bille", "Zone contact plaque", "Symetrie X", "Symetrie Y",
                      "Dessous plaque", "Haut de bille"]),
    ("cylindre", ["Appui plateau bas", "Dessus plateau haut", "Symetrie X", "Symetrie Y",
                  "Course du plateau", "Bord du cylindre"])])
def test_modele_livre_intact(base, selections):
    """DT1, DM2 : CAO identique à celle du .shm, aucune référence au maillage."""
    modele = fm.lire(MODELES[base])
    assert modele.etat_cao() == "identique"
    assert [s.nom for s in modele.selections] == selections
    assert not any(s.de_maillage() or s.a_reparer() for s in modele.selections)


@pytest.mark.parametrize("base", MODELES)
def test_bibliotheques_livrees(base):
    """DT4 : matériaux (lignes désactivées comprises) et types de contact à importer."""
    materiaux, avertissement = rm.charger_bibliotheque(rm.charger_schema(), MATERIAUX)
    assert not avertissement
    livres = {m.nom: (m.valeurs, m.profil) for m in materiaux}
    assert livres == {m.nom: (m.valeurs, m.profil) for m in ce.materiaux_demonstration()}
    definitions = dc.Definitions.de_dict(fm.lire(MODELES[base]).definitions)
    assert {m["materiau"] for m in definitions.materiaux} <= set(livres)
    # Sans profil, la loi resterait vide à l'import et l'étude retomberait sur LAW1.
    assert all(livres[m["materiau"]][1].get("loi") == m["loi"] for m in definitions.materiaux)
    assert all(l["actif"] for l in definitions.materiaux + definitions.contacts + definitions.conditions)   # DT6
    assert {c["recette"] for c in definitions.contacts} <= {c.nom for c in rk.lire_echange(CONTACTS).contacts}


def _bibliotheques_installees(dossier):
    """Copie ce que l'installeur pose dans outils/RadEdit, d'après son script (IS5)."""
    iss = (DEPOT / "installeur" / "SimulHub.iss").read_text(encoding="utf-8-sig")
    poses = re.findall(r'Source: "\{#Source\}\\bibliotheques\\([^"]+)"; DestDir: "\{app\}\\outils\\RadEdit"; '
                       r'DestName: "([^"]+)"; Flags: onlyifdoesntexist uninsneveruninstall', iss)
    dossier.mkdir(parents=True)
    for source, nom in poses:
        shutil.copy(DEPOT / "bibliotheques" / source, dossier / nom)
    return dossier / rm.NOM_BIBLIOTHEQUE, dossier / rk.NOM_BIBLIOTHEQUE


def test_bibliotheques_posees_par_l_installeur(tmp_path):
    """DT6, IS5 : lues comme bibliothèques en service, sans avertissement, au bon endroit."""
    materiaux, contacts = _bibliotheques_installees(tmp_path / "RadEdit")
    assert rm.chemin_bibliotheque_par_defaut() == DEPOT / "outils" / "RadEdit" / materiaux.name
    assert rk.chemin_par_defaut() == DEPOT / "outils" / "RadEdit" / contacts.name
    lus, avertissement = rm.charger_bibliotheque(rm.charger_schema(), materiaux)
    assert not avertissement and {"S235", "S235 plastique (demonstration)"} <= {m.nom for m in lus}
    recettes, avertissement = rk.charger(contacts)
    assert not avertissement and {ce.RECETTE, ce.RECETTE_SOUPLE} <= {c.nom for c in recettes.contacts}


def _ressources(dossier):
    """Bibliothèques de l'installeur et gabarits d'essai, avec une carte TYPE25 tirée de la recette livrée."""
    ressources = ressources_d_essai()
    chemin_materiaux, chemin_contacts = _bibliotheques_installees(dossier / "RadEdit")
    contacts = rk.charger(chemin_contacts)[0]
    recette = next(c for c in contacts.contacts if c.nom == ce.RECETTE)
    lignes = "".join('CARD("{}", {});\n'.format(l.format, ", ".join(l.champs)) for l in recette.interfaces[0].lignes)
    version = dossier / "radioss2026"
    (version / "INTER").mkdir(parents=True)
    (version / "INTER" / "type25.cfg").write_text("FORMAT(radioss2026) {\n" + lignes + "}\n", encoding="utf-8")
    (version / "data_hierarchy.cfg").write_text(
        'HIERARCHY {\n KEYWORD = INTER_TYPE25;\n TITLE = "TYPE25";\n FILE = "INTER/type25.cfg";\n'
        ' USER_NAMES = ("TYPE25", "INTER_TYPE25");\n}\n', encoding="utf-8")
    ajout = rc.charger_catalogue(dossier, "radioss2026", ["radioss2026"])
    for attribut in ("cartes", "_par_alias", "_par_famille"):
        getattr(ressources.catalogue, attribut).update(getattr(ajout, attribut))
    return replace(ressources, materiaux=rm.charger_bibliotheque(rm.charger_schema(), chemin_materiaux)[0],
                   contacts=contacts)


def _ouvrir_et_generer(base, dossier):
    """Copie de l'étude livrée, ouverte, maillée et générée comme dans le bureau."""
    try:
        import gmsh  # noqa: F401
    except (ImportError, OSError) as erreur:
        pytest.skip(f"gmsh indisponible : {erreur}")
    shutil.copytree(MODELES[base].parents[1], dossier / "etude")
    modele = fm.lire(dossier / "etude" / "modele" / (base + ".shm"))
    g = hl.lire_geometrie(modele.cao, utiliser_cache=False)
    recalage = fm.recaler(modele, g)
    reglages = mc.ReglagesMaillage.pour_geometrie(g, modele.maillage)
    maillage = hl.mailler(modele.cao, reglages.pour_ouvrier({s.nom: s.numeros() for s in modele.selections}))
    definitions = dc.Definitions.de_dict(modele.definitions)
    resultat = ex.generer(
        modele.chemin, maillage, {t: p.nom for t, p in g.pieces.items()}, modele.selections,
        definitions, _ressources(dossier / "cfg"), modele.calcul, ex.empreintes(modele.chemin),
        pieces_de_face={t: f.pieces for t, f in g.faces.items()})
    return recalage, maillage, resultat


@pytest.fixture(scope="module")
def poutre(tmp_path_factory):
    return _ouvrir_et_generer("poutre", tmp_path_factory.mktemp("demo"))


@pytest.fixture(scope="module")
def bille(tmp_path_factory):
    return _ouvrir_et_generer("bille_plaque", tmp_path_factory.mktemp("demo_bille"))


def test_ouverture_et_maillage(poutre):
    """DT1 : rien à réparer ; hexaèdres seuls, en 80 couches égales.

    Le nombre de quadrangles de la section n'est pas figé : Gmsh la maille
    librement, il peut changer avec sa version."""
    recalage, m, _ = poutre
    assert not recalage.perdues and not recalage.renumerotees
    assert set(m.elements_types.tolist()) == {8}
    assert not m.avertissements
    np.testing.assert_allclose(np.unique(m.noeuds[:, 0].round(6)), np.linspace(0, ce.LONGUEUR, 81), atol=1e-5)
    assert len(m.elements_ids) % 80 == 0 and len(m.elements_ids) >= 80 * 8 * 4
    assert m.qualites.min() > .5


def _bloc(texte, entete):
    """Lignes de la première carte qui commence par `entete`, titre exclu."""
    lignes = texte.splitlines()
    debut = next(i for i, l in enumerate(lignes) if l.startswith(entete))
    fin = next(i for i in range(debut + 1, len(lignes)) if lignes[i].startswith("/"))
    return lignes[debut + 2:fin]


def test_paire_rad(poutre):
    """DT2, DT3 : résultante, encastrement, matériau et sorties relus dans les fichiers."""
    _, m, r = poutre
    texte = r.copie.read_text(encoding="latin-1")
    maillage = lire_rad(r.copie)
    assert sum(len(b.numeros) for b in maillage.blocs) == len(m.elements_ids)
    groupes = {}
    for morceau in texte.split("/GRNOD/NODE/")[1:]:
        lignes = morceau.splitlines()
        ids = []
        for ligne in lignes[2:]:
            if ligne.startswith("/"):
                break
            ids += ligne.split()
        groupes[int(lignes[0])] = [int(i) for i in ids]
    # /FUNCT : -200 N tenus ; les poids des /CLOAD doivent sommer à 1 sur les nœuds.
    courbe = np.array([[float(v) for v in l.split()] for l in _bloc(texte, "/FUNCT/")])
    assert courbe[-1].tolist() == [ce.FIN, -ce.FORCE] and courbe[1].tolist() == [ce.MONTEE, -ce.FORCE]
    total, charges = 0., set()
    for morceau in texte.split("/CLOAD/")[1:]:
        carte = morceau.splitlines()[2]
        assert carte[10:20].strip() == "Z"
        noeuds = groupes[int(carte[40:50])]
        total += float(carte[80:100]) * len(noeuds)
        charges.update(noeuds)
    assert total == pytest.approx(1.)
    x = dict(zip(m.noeuds_ids.tolist(), m.noeuds[:, 0]))
    assert all(x[n] == pytest.approx(ce.LONGUEUR) for n in charges)
    blocage, = [l for l in _bloc(texte, "/BCS/") if not l.startswith("#")]
    assert blocage.split()[0] == "111"
    assert {round(x[n], 6) for n in groupes[int(blocage.split()[-1])]} == {0.}
    assert "/TH/NODE/" in texte and "/TH/PART/" in texte
    assert not [l for l in r.lignes if l.startswith("⚠")]
    moteur = r.moteur.read_text(encoding="latin-1")
    assert "/RUN/poutre/1\n0.02\n" in moteur and "/ANIM/ELEM/VONM" in moteur and "/TFILE/4" in moteur


def test_bille_ouverture_et_maillage(bille):
    """DT1, DT3 : deux pièces en tétraèdres, zone de contact fine, masse du quart de bille."""
    recalage, m, _ = bille
    assert not recalage.perdues and not recalage.renumerotees and not m.avertissements
    assert set(m.elements_types.tolist()) == {4} and m.qualites.min() > mc.SEUIL_QUALITE
    p = m.noeuds[m.elements[m.elements_pieces == 1][:, :4]]
    volume = np.abs(np.linalg.det(p[:, 1:] - p[:, :1])).sum() / 6
    # Des facettes planes perdent un peu de volume : moins de 1 %.
    assert volume * ce.MASSE_VOLUMIQUE == pytest.approx(H["masse"] / 4, rel=.01)
    bas = np.unique(m.elements[m.elements_pieces == 1][:, :4])
    pres = m.noeuds[bas][np.hypot(*m.noeuds[bas][:, :2].T) < H["rayon_contact"]]
    assert (pres[:, 2] < ce.JEU + .05).sum() > 20             # assez de nœuds sous le contact


def test_bille_paire_rad(bille):
    """DT2, DT3 : vitesse, symétries, contact et historiques relus dans les fichiers."""
    _, m, r = bille
    texte = r.copie.read_text(encoding="latin-1")
    assert not [l for l in r.lignes if l.startswith("⚠")]
    vitesse = " ".join(l for l in _bloc(texte, "/INIVEL/TRA/") if not l.startswith("#")).split()
    assert float(vitesse[2]) == -ce.VITESSE and not any(float(v) for v in vitesse[:2])
    ddl = [next(l for l in b.splitlines()[2:] if not l.startswith("#")).split()[0]
           for b in texte.split("/BCS/")[1:]]
    assert ddl == ["100", "010", "111"]
    assert texte.count("/INTER/TYPE25/") == 1 and texte.count("/TH/INTER/") == 1
    assert "/TH/NODE/" in texte and "/TH/PART/" in texte and texte.count("/MAT/PLAS_JOHNS/") == 1
    # Plaque : a, b, n de Johnson-Cook ; la bille reste élastique.
    ecrouissage = [l for l in _bloc(texte, "/MAT/PLAS_JOHNS/") if not l.startswith("#")][2]
    assert [float(v) for v in ecrouissage.split()] == [235., 400., .36]
    assert "Bille elastique : /MAT/ELAST/2 sur 1 pièce(s)" in r.lignes
    moteur = r.moteur.read_text(encoding="latin-1")
    assert float(moteur.split("/RUN/bille_plaque/1\n")[1].split()[0]) == pytest.approx(ce.FIN_BILLE)
    assert "/ANIM/VECT/PCONT" in moteur


def test_elastomere_paire_rad(tmp_path):
    """DT1, DT2, DT3 : maillage, loi, appuis, course du plateau et mesure de force."""
    recalage, m, r = _ouvrir_et_generer("cylindre", tmp_path)
    texte = r.copie.read_text(encoding="latin-1")
    assert not recalage.perdues and not recalage.renumerotees and not m.avertissements
    assert set(m.elements_types.tolist()) == {8} and m.qualites.min() > mc.SEUIL_QUALITE
    assert not [l for l in r.lignes if l.startswith("⚠")]
    cylindre = np.unique(m.elements[m.elements_pieces == 1])
    np.testing.assert_allclose(np.unique(m.noeuds[cylindre, 2].round(6)),
                               np.linspace(0, ce.HAUTEUR_CYLINDRE, 11), atol=1e-5)
    # Mooney-Rivlin écrit en Ogden : mu = 2 C10, -2 C01 ; alpha = 2, -2.
    carte = [[float(v) for v in l.split()] for l in _bloc(texte, "/MAT/OGDEN/") if not l.startswith("#") and l.strip()]
    assert carte == [[ce.MASSE_VOLUMIQUE_ELASTOMERE], [ce.POISSON_ELASTOMERE], [2 * ce.C10, -2 * ce.C01], [2., -2.]]
    ddl = [next(l for l in b.splitlines()[2:] if not l.startswith("#")).split()[0]
           for b in texte.split("/BCS/")[1:]]
    assert ddl == ["100", "010", "001"]
    # Course : jeu puis écrasement, vitesse presque nulle au départ et à l'arrivée.
    courbe = np.array([[float(l[:20]), float(l[20:40])] for l in _bloc(texte, "/FUNCT/")])
    assert courbe[-1].tolist() == pytest.approx([ce.FIN_ELASTOMERE, -2 * ce.JEU_PLATEAU - H_E["course"]])
    vitesses = np.abs(np.diff(courbe[:, 1]) / np.diff(courbe[:, 0]))
    assert max(vitesses[0], vitesses[-2]) < .1 * vitesses.max() and vitesses[-1] == 0
    assert texte.count("/IMPDISP/") == 1 and texte.count("/TH/INTER/") == 2
    # Le bloc est entier entre deux plateaux : rien ne bloque le cylindre en Z.
    assert np.unique(m.elements_pieces).size == 3
    appui = np.unique(m.elements[m.elements_pieces == 2])
    assert m.noeuds[cylindre, 2].min() - m.noeuds[appui, 2].max() == pytest.approx(ce.JEU_PLATEAU)
    # Istf = 4 (colonnes 21-30) : avec la raideur de l'acier seule, le contact diverge.
    # L'étude ne le précise pas : il vient du contact livré.
    contacts = [next(l for l in b.splitlines()[2:] if not l.startswith("#"))
                for b in texte.split("/INTER/TYPE25/")[1:]]
    assert len(contacts) == 2 and all(int(c[20:30]) == 4 for c in contacts)



def test_levier_theorie():
    """DT3 : équilibre du levier, et écart visible si le pivot bloquait la rotation."""
    h = ce.theorie_levier()
    assert h["butee"] == 1500 and h["pivot"] == 1000 and h["butee"] == h["pivot"] + ce.FORCE_LEVIER
    assert h["butee_bloquee"] == 2000 and h["contrainte"] == pytest.approx(70.3, abs=.1)
    assert h["fleche"] == pytest.approx(.301, abs=.001) and h["rotation"] == pytest.approx(.024, abs=.001)


def test_levier_paire_rad(tmp_path):
    """DT1, DT2 : pivot entre deux corps rigides, contact, charge et historiques."""
    recalage, m, r = _ouvrir_et_generer("levier", tmp_path)
    texte = r.copie.read_text(encoding="latin-1")
    assert not recalage.perdues and not recalage.renumerotees and not m.avertissements
    assert set(m.elements_types.tolist()) == {8} and m.qualites.min() > mc.SEUIL_QUALITE
    assert not [l for l in r.lignes if l.startswith("⚠")]
    noeuds = {int(l[:10]): [float(l[10 + 20 * i:30 + 20 * i]) for i in range(3)]
              for l in _bloc(texte, "/NODE") if l[:10].strip().isdigit()}
    # Pivot (Type 2) entre deux nœuds secondaires, un par corps, confondus sur l'axe : le Starter
    # refuse les nœuds maîtres (erreur 1768). X local = Y global.
    ressort = [l for l in texte.split("/SPRING/")[1].splitlines()[1:] if not l.startswith("#")][0].split()[1:]
    maitres = [next(l for l in b.splitlines()[2:] if not l.startswith("#")).split()[0]
               for b in texte.split("/RBODY/")[1:]]
    assert len({*maitres, *ressort}) == 4 and all(noeuds[int(n)] == [0, 0, 0] for n in [*maitres, *ressort])
    assert texte.count("/IOFLAG\n") == 1 and _bloc(texte, "/IOFLAG")[-1][60:70].strip() == "1"      # rotations calculées
    carte = [l for l in _bloc(texte, "/PROP/TYPE45/") if not l.startswith("#")]
    assert int(carte[0][:10]) == 2 and not any(float(v) for l in carte[1:4] for v in l.split())
    assert carte[0].split()[-1] == carte[0].split()[-2] == "1"
    y, z = [[float(v) for v in l.split()] for l in _bloc(texte, "/SKEW/FIX/1") if not l.startswith("#")][1:3]
    assert np.cross(y, z).tolist() == [0, 1, 0]
    # Force : résultante vers le bas au bout du levier, donc moment connu autour du pivot.
    force, moment = 0.0, 0.0
    groupes = {b.split("\n", 1)[0]: [int(v) for l in b.splitlines()[2:] if not l.startswith("/") for v in l.split()]
               for b in re.split(r"\n/(?!GRNOD/NODE/)", texte) for b in b.split("/GRNOD/NODE/")[1:]}
    fin = float(_bloc(texte, "/FUNCT/")[-1][20:40])
    for b in texte.split("/CLOAD/")[1:]:
        ligne = b.splitlines()[2]
        for n in groupes[ligne[40:50].strip()]:
            force += fin * float(ligne[80:100])
            moment += fin * float(ligne[80:100]) * noeuds[n][0]
    assert force == pytest.approx(-ce.FORCE_LEVIER) and moment == pytest.approx(force * ce.BRAS_FORCE)
    # Une rangée de nœuds au sommet de la butée : le contact est à BRAS_BUTEE, au jeu dessiné.
    butee = m.noeuds[np.unique(m.elements[m.elements_pieces == 4])]
    sommet = butee[butee[:, 2] > butee[:, 2].max() - 1e-9]
    assert len(sommet) > 5 and np.allclose(sommet[:, 0], ce.BRAS_BUTEE)
    assert sommet[0, 2] == pytest.approx(-ce.HAUTEUR_LEVIER / 2 - ce.JEU_BUTEE)
    assert texte.count("/INTER/TYPE25/") == 1 and texte.count("/TH/INTER/") == 1 and texte.count("/BCS/") == 2


def test_traction_theorie():
    """DT3 : critère de Considère sur la courbe livrée ; rupture atteinte avant la fin du calcul."""
    t = ce.theorie_traction()
    assert t["deformation"] == pytest.approx(.040, abs=.001) and t["resistance"] == pytest.approx(1877, abs=1)
    assert t["force_quart"] == pytest.approx(35690, abs=5) and t["limite_quart"] == pytest.approx(31370, abs=5)
    # Cohérent avec la source de la fiche, à 1 % près : Rm = 1860 MPa.
    assert t["resistance"] == pytest.approx(1860, rel=.01)
    course = ce.ALLONGEMENT * (1 - np.cos(np.pi * ce.FIN_TRACTION / ce.MONTEE_TRACTION)) / 2
    assert 7.6 * 1.15 < course < ce.ALLONGEMENT          # 7,6 mm : critère 50 % plus tolérant


def test_traction_paire_rad(tmp_path):
    """DT1, DT2 : hexaèdres seuls, loi et rupture de la fiche, têtes pilotées, force sur une courbe."""
    recalage, m, r = _ouvrir_et_generer("eprouvette", tmp_path)
    texte = r.copie.read_text(encoding="latin-1")
    assert not recalage.perdues and not recalage.renumerotees and not m.avertissements
    assert set(m.elements_types.tolist()) == {8} and m.qualites.min() > .3
    # Traction simple : les éléments à un point suffisent, SimulHub prévient quand même (ER6).
    alertes = [l for l in r.lignes if l.startswith("⚠")]                # têtes et symétries compatibles
    assert len(alertes) == 1 and "Isolid 17" in alertes[0]
    # Trois tronçons, nœuds communs : aucun nœud double, donc aucune coupure dans la pièce.
    assert len(set(m.elements_pieces.tolist())) == 3
    assert len(np.unique(np.round(m.noeuds, 6), axis=0)) == len(m.noeuds)
    # Couches fines dans la striction seulement.
    hauteurs = np.array([np.ptp(m.noeuds[e, 2]) for e in m.elements])
    au_centre = np.array([abs(m.noeuds[e, 2].mean()) < 3 for e in m.elements])
    assert hauteurs[au_centre].max() < .35 and np.median(hauteurs[~au_centre]) > .5
    # Mass scaling demandé à l'Engine, au pas documenté.
    moteur = r.moteur.read_text(encoding="latin-1").splitlines()
    assert [float(v) for v in moteur[moteur.index("/DT/NODA/CST/0") + 1].split()] == [.9, float(ce.PAS_TRACTION)]
    # La section la plus faible est bien maillée au centre, au rayon de l'amorce.
    rayons = np.hypot(m.noeuds[:, 0], m.noeuds[:, 1])
    centre = np.abs(m.noeuds[:, 2]) < .5
    assert ce.RAYON_AMORCE <= rayons[centre].max() < ce.RAYON_AMORCE + .01
    # LAW36 et BIQUAD : ceux de la fiche.
    fiche = ce.fiche_traction()
    points = fiche.faisceaux["l36_courbes"][0].points
    ecrite = [[float(l[:20]), float(l[20:40])] for l in _bloc(texte, "/FUNCT/") if not l.startswith("#")]
    assert np.allclose(ecrite, points) and texte.count("/MAT/PLAS_TAB/") == 1
    rupture = [l for l in texte.split("/FAIL/BIQUAD/")[1].splitlines()[1:] if not l.startswith("#")]
    assert float(rupture[0][40:60]) == .58 and rupture[1][20:40].split() == ["3", "2"]
    # Chaque tête suit son point en Z seulement ; X et Y restent aux plans de symétrie.
    liaisons = [next(l for l in b.splitlines()[2:] if not l.startswith("#")).split() for b in texte.split("/RBE2/")[1:]]
    assert [l[1:3] for l in liaisons] == [["001", "000"]] * 2
    noeuds = {int(l[:10]): [float(l[10 + 20 * i:30 + 20 * i]) for i in range(3)]
              for l in _bloc(texte, "/NODE") if l[:10].strip().isdigit()}
    assert [noeuds[int(l[0])] for l in liaisons] == [[0, 0, -50], [0, 0, 50]]
    # La course part du repos et tire vers +Z ; la réaction est demandée au point fixe seul.
    course = np.array([[float(l[:20]), float(l[20:40])] for l in _bloc("/FUNCT/" + texte.split("/FUNCT/")[2], "/FUNCT/")])
    assert course[0].tolist() == [0, 0] and course[-1, 1] == ce.ALLONGEMENT and course[1, 1] < .01 * ce.ALLONGEMENT
    reaction = next(b for b in texte.split("/TH/NODE/")[1:] if "REACZ" in b).splitlines()
    assert [l.split()[0] for l in reaction[3:] if not l.startswith("/")] == [liaisons[0][0]]


def test_traction_forme_de_louis_conservee():
    """La découpe en tronçons ne change pas la pièce fournie : même volume, même encombrement."""
    gmsh = pytest.importorskip("gmsh")

    def volume(chemin):
        gmsh.initialize(readConfigFiles=False)
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            return sum(gmsh.model.occ.getMass(*s) for s in gmsh.model.occ.importShapes(str(chemin)) if s[0] == 3)
        finally:
            gmsh.finalize()

    livree = hl.lire_geometrie(MODELES["eprouvette"].parents[1] / ce.CAO_TRACTION, utiliser_cache=False)
    origine = hl.lire_geometrie(ce.CAO_ORIGINALE, utiliser_cache=False)
    assert sorted(p.nom for p in livree.pieces.values()) == sorted(ce.TRONCONS)
    assert volume(MODELES["eprouvette"].parents[1] / ce.CAO_TRACTION) == pytest.approx(volume(ce.CAO_ORIGINALE), rel=1e-6)
    assert np.allclose(livree.boite(), origine.boite(), atol=1e-3)


def test_tube_theorie():
    """DT3 : les deux formules publiées, et leur bilan d'énergie."""
    t = ce.theorie_tube()
    assert t["force_alexander"] == pytest.approx(48460, abs=10) and t["force_abramowicz"] == pytest.approx(76190, abs=10)
    # Énergie fournie = énergie plastique du métal plissé, à la déformation retenue.
    aire = np.pi * 2 * ce.RAYON_TUBE * ce.EPAISSEUR_TUBE
    assert t["force_alexander"] == pytest.approx(t["contrainte_alexander"] * t["deformation_alexander"] * aire)
    # Domaine de l'accordéon : tube épais et court ; arrêt avant le tassement complet (vers 80 mm).
    assert 2 * ce.RAYON_TUBE / ce.EPAISSEUR_TUBE < 50 and ce.COURSE_TUBE < .78 * ce.HAUTEUR_TUBE


def test_tube_paire_rad(tmp_path):
    """DT1, DT2 : hexaèdres seuls, auto-contact et deux contacts, plateau qui descend, mass scaling."""
    recalage, m, r = _ouvrir_et_generer("tube", tmp_path)
    texte = r.copie.read_text(encoding="latin-1")
    assert not recalage.perdues and not recalage.renumerotees and not m.avertissements
    assert not [l for l in r.lignes if l.startswith("⚠")]
    assert set(m.elements_types.tolist()) == {8} and m.qualites.min() > .4
    assert len(m.elements_ids) < 30000                                # reste calculable en une fois
    assert texte.count("/INTER/TYPE25/") == 3 and texte.count("/MAT/PLAS_JOHNS/") == 1
    assert sum("Auto-contact" in l for l in r.lignes) == 1
    # Tube en intégration complète : avec un seul point, il se tasse au lieu de plisser.
    cartes = texte.splitlines()
    formulations = [cartes[k + 1].split()[:3] for k, l in enumerate(cartes) if l.startswith("#   Isolid")]
    assert sorted(formulations) == [["17", "-1", "1"], ["24", "-1", "-1"], ["24", "-1", "-1"]]
    # Les plateaux ne touchent pas le tube au départ : JEU_PRESSE de chaque côté.
    tube = np.bincount(m.elements_pieces).argmax()                    # la pièce la plus maillée
    z = m.noeuds[np.unique(m.elements[m.elements_pieces == tube]), 2]
    autres = m.noeuds[np.unique(m.elements[m.elements_pieces != tube]), 2]
    assert (z.min(), z.max()) == pytest.approx((0, ce.HAUTEUR_TUBE))
    assert autres[autres < 0].max() == pytest.approx(-ce.JEU_PRESSE)
    assert autres[autres > 50].min() == pytest.approx(ce.HAUTEUR_TUBE + ce.JEU_PRESSE)
    course = np.array([[float(l[:20]), float(l[20:40])] for l in _bloc(texte, "/FUNCT/") if not l.startswith("#")])
    assert course[0].tolist() == [0, 0] and course[-1, 1] == -ce.COURSE_TUBE
    moteur = r.moteur.read_text(encoding="latin-1").splitlines()
    assert [float(v) for v in moteur[moteur.index("/DT/NODA/CST/0") + 1].split()] == [.9, float(ce.PAS_TUBE)]


def test_ne_remplace_pas_une_etude_modifiee(tmp_path, capsys):
    """DT5, cas limite : le .shm présent est gardé, même illisible."""
    present = tmp_path / ce.PROJET / ce.POUTRE / "modele" / "poutre.shm"
    present.parent.mkdir(parents=True)
    present.write_text("travail en cours", encoding="utf-8")
    assert ce.main(["--sortie", str(tmp_path)]) == 0
    assert present.read_text(encoding="utf-8") == "travail en cours"
    assert "inchangée" in capsys.readouterr().out
