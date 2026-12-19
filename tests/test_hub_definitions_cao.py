# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_definitions_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-19 : onglet Modèle de l'onglet CAO)
================================================================================

Tests de mailleur/hub_definitions_cao.py (DC1–DC9) : lignes de définitions
du .shm, validation, application au starter écrit par inp2rad (retrouvé par
les titres des /PART et des /GRNOD/NODE), empreinte de la copie de travail.

Le starter d'essai imite la sortie d'inp2rad (titres Elset / Nset, Mg mm s) ;
le catalogue, le matériau et la recette viennent des tests de RadEdit (les
.cfg d'OpenRADIOSS ne sont pas dans le dépôt), comme test_hub_rad_edition.
================================================================================
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from mailleur import hub_definitions_cao as dc
from radcoeur import rad_edition as ed

__version__ = "1.0"

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_RADEDIT = RACINE / "outils" / "RadEdit"

# Comme inp2rad : /PART titré par l'Elset, /GRNOD/NODE titré par le Nset.
STARTER = """#RADIOSS STARTER
/BEGIN
ass
      2025         0
                  Mg                  mm                   s
                  Mg                  mm                   s
/MAT/ELAST/1
MATERIAU_PROVISOIRE
#              RHO_I
            7.85e-09                   0
#                  E                  nu
              210000                 0.3
/PART/1
Solide_1
#     prop       mat    subset
         1         1         0
/PART/2
Solide_2
#     prop       mat    subset
         2         1         0
/PROP/SOLID/1
Solide_1
/PROP/SOLID/2
Solide_2
/GRNOD/NODE/1
Dessus_socle
         2         4         6
/GRNOD/SURF/2
Dessus_socle___nodes
         1
/END
"""

NOMS = {"pieces": {1: "Solide_1", 2: "Solide_2"}, "selections": {"Dessus socle": "Dessus_socle"}}


def _module_d_essai(nom: str):
    spec = importlib.util.spec_from_file_location(f"_essai_dc_{nom}", DOSSIER_RADEDIT / f"{nom}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _avec_begin(catalogue):
    carte = _module_d_essai("test_rad_unites").catalogue_begin().cartes["BEGIN"]
    catalogue.cartes["BEGIN"] = carte
    catalogue._par_alias["BEGIN"] = carte
    catalogue._par_famille[("CARDS", "BEGIN")] = carte
    return catalogue


def ressources_d_essai():
    """Ressources avec le matériau d'essai de RadEdit (« S355 essai ») ; aussi
    pour les tests de l'onglet (test_hub_geometrie)."""
    module = _module_d_essai("test_rad_materiaux")
    return SimpleNamespace(schema=module.SCHEMA, catalogue=_avec_begin(module.catalogue()),
                           materiaux=[module.acier()], contacts=None, reglages=None,
                           motif_materiaux="", motif_contacts="")


@pytest.fixture(scope="module")
def ressources_materiaux():
    return ressources_d_essai()


@pytest.fixture(scope="module")
def ressources_contacts():
    from radcoeur import rad_materiaux
    module = _module_d_essai("test_rad_contacts")
    bases = SimpleNamespace(base_id_surf=100, base_id_grnod=1000, base_id_inter=200)
    return SimpleNamespace(schema=rad_materiaux.charger_schema(), catalogue=_avec_begin(module.catalogue()),
                           materiaux=[], contacts=SimpleNamespace(contacts=[module.balistique()]),
                           reglages=SimpleNamespace(contacts=bases))


@pytest.fixture
def starter(tmp_path):
    """Copie de travail + original dans _inp2rad/, comme après lancer_inp2rad."""
    copie = tmp_path / "ass_0000.rad"
    copie.write_text(STARTER, encoding="latin-1")
    ed.garder_original(copie)
    return copie


# --- lignes et validation (DC1–DC3) -----------------------------------------------------

def test_aller_retour_dict_et_noms_libres():
    d = dc.Definitions(materiaux=[dc.materiau("Matériau 1", "acier", "", [2, 1, 2])],
                       conditions=[dc.condition(dc.BCS, "Blocage 1", selection="A", ddl=[1, 1, 1, 0, 0, 0])])
    relu = dc.Definitions.de_dict(d.en_dict())
    assert relu.materiaux[0]["pieces"] == [1, 2]
    assert relu.conditions[0]["ddl"] == [True, True, True, False, False, False]
    assert relu.nom_libre("materiaux") == "Matériau 2"
    assert relu.nom_libre(dc.INIVEL) == "Vitesse initiale 1"
    assert dc.Definitions.de_dict(None).vide()


def test_definitions_abimees_refusees():
    with pytest.raises(dc.ErreurDefinitions):
        dc.Definitions.de_dict({"conditions": [{"nom": "x"}]})          # pas de genre


@pytest.mark.parametrize("definitions, motif", [
    (dc.Definitions(materiaux=[dc.materiau("A", "acier", pieces=[1]), dc.materiau("B", "acier", pieces=[1])]),
     "Pièce 1"),
    (dc.Definitions(conditions=[dc.condition(dc.BCS, "B", pieces=[1])]), "degré"),
    (dc.Definitions(conditions=[dc.condition(dc.INIVEL, "V", pieces=[1], vitesse=["0", "", "0.0"])]), "non nulle"),
    (dc.Definitions(conditions=[dc.condition(dc.INIVEL, "V", pieces=[1], vitesse=["a", "", ""])]), "illisible"),
    (dc.Definitions(conditions=[dc.condition(dc.BCS, "B", pieces=[1], selection="S", ddl=[1] * 6)]), "OU"),
    (dc.Definitions(conditions=[dc.condition(dc.BCS, "B", selection="Absente", ddl=[1] * 6)]), "pas de sélection"),
    (dc.Definitions(contacts=[dc.contact("C", "Balistique", {"projectile": [1], "cible": []})]), "rôle"),
    (dc.Definitions(materiaux=[dc.materiau("A", "acier", pieces=[9])]), "absente de la géométrie"),
])
def test_validation_motifs(definitions, motif):
    motifs = definitions.problemes(pieces={1, 2}, selections=["Dessus socle"])
    assert any(motif in m for m in motifs), motifs


def test_ligne_desactivee_ne_compte_pas_pour_l_exclusivite():
    """Cas limite DC1 : deux matériaux sur la même pièce, l'un désactivé."""
    d = dc.Definitions(materiaux=[dc.materiau("A", "acier", pieces=[1]),
                                  dc.materiau("B", "acier", pieces=[1], actif=False)])
    assert d.problemes(pieces={1}) == []
    assert d.materiau_de_piece(1)["nom"] == "A"


def test_renommer_et_oublier_une_selection():
    d = dc.Definitions(conditions=[dc.condition(dc.BCS, "B", selection="Dessus", ddl=[1] * 6)])
    assert d.renommer_selection("dessus", "Haut")
    assert d.conditions[0]["selection"] == "Haut"
    assert d.oublier_selection("HAUT")
    assert d.conditions[0]["selection"] == ""
    assert any("OU" in m for m in d.problemes())                       # dit, pas effacé
    assert not d.renommer_selection("Inconnue", "X")


# --- application (DC4–DC8) ------------------------------------------------------------

def test_materiau_et_conditions_ecrits_par_les_titres(starter, ressources_materiaux):
    d = dc.Definitions(
        materiaux=[dc.materiau("Matériau 1", "S355 essai", "johnson_cook", [1, 2])],
        conditions=[dc.condition(dc.BCS, "Encastrement", selection="dessus socle", ddl=[1] * 6),
                    dc.condition(dc.INIVEL, "Lancer", pieces=[2], vitesse=["", "", "-5000"]),
                    dc.condition(dc.BCS, "Coupée", pieces=[1], ddl=[1] * 6, actif=False)])
    rendu = dc.appliquer(starter, d, NOMS, ressources_materiaux)
    modele = ed.ModeleEditable.ouvrir(starter)
    nouveau = max(modele.materiaux)
    assert nouveau == 2 and modele.materiaux[2].titre == "S355 essai"
    assert {p.materiau for p in modele.pieces.values()} == {2}
    texte = starter.read_text(encoding="latin-1")
    assert "/BCS/1\nEncastrement" in texte
    bcs = texte.split("/BCS/1")[1].split("\n")[3]
    assert bcs.split()[-1] == "1"                                      # le /GRNOD/NODE de la sélection
    assert "/INIVEL/TRA/1\nLancer" in texte and "-5000" in texte
    assert "Coupée" not in texte                                       # DC1 : désactivée
    assert len(rendu.lignes) == 3
    assert dc.etat_starter(starter) == dc.GENERE


def test_reappliquer_repart_de_l_original(starter, ressources_materiaux):
    """DC8 : deux écritures de suite ne cumulent pas les cartes."""
    d = dc.Definitions(materiaux=[dc.materiau("M", "S355 essai", "johnson_cook", [1])])
    dc.appliquer(starter, d, NOMS, ressources_materiaux)
    premier = starter.read_text(encoding="latin-1")
    rendu = dc.appliquer(starter, d, NOMS, ressources_materiaux)
    assert starter.read_text(encoding="latin-1") == premier
    assert rendu.sauvegarde is not None and rendu.sauvegarde.is_file()


def test_retouche_a_la_main_detectee(starter, ressources_materiaux):
    assert dc.etat_starter(starter) == dc.GENERE                       # identique à l'original
    dc.appliquer(starter, dc.Definitions(), NOMS, ressources_materiaux)
    assert dc.etat_starter(starter) == dc.GENERE
    starter.write_text(starter.read_text(encoding="latin-1") + "# main\n", encoding="latin-1")
    assert dc.etat_starter(starter) == dc.RETOUCHE
    assert dc.etat_starter(starter.with_name("absent.rad")) == dc.ABSENT


def test_selection_absente_du_starter_rien_n_est_ecrit(starter, ressources_materiaux):
    """Cas limite DC4 : sélection sans /GRNOD dans le starter, la copie ne bouge pas."""
    avant = starter.read_bytes()
    d = dc.Definitions(materiaux=[dc.materiau("M", "S355 essai", "johnson_cook", [1])],
                       conditions=[dc.condition(dc.BCS, "B", selection="Autre", ddl=[1] * 6)])
    with pytest.raises(dc.ErreurDefinitions, match="Autre"):
        dc.appliquer(starter, d, {**NOMS, "selections": {"Autre": "Autre"}}, ressources_materiaux)
    assert starter.read_bytes() == avant


def test_piece_non_maillee_et_materiau_inconnu(starter, ressources_materiaux):
    with pytest.raises(dc.ErreurDefinitions, match="pièce 7"):
        dc.appliquer(starter, dc.Definitions(materiaux=[dc.materiau("M", "S355 essai", "johnson_cook", [7])]),
                     NOMS, ressources_materiaux)
    with pytest.raises(dc.ErreurDefinitions, match="bibliothèque"):
        dc.appliquer(starter, dc.Definitions(materiaux=[dc.materiau("M", "inox", "", [1])]),
                     NOMS, ressources_materiaux)


def test_loi_par_defaut(ressources_materiaux):
    r = ressources_materiaux
    assert dc.loi_par_defaut(r.schema, r.materiaux[0]) != ""


def test_contact_par_roles(starter, ressources_contacts):
    d = dc.Definitions(contacts=[dc.contact("Impact", "Balistique", {"projectile": [2], "cible": [1]})])
    rendu = dc.appliquer(starter, d, NOMS, ressources_contacts)
    texte = starter.read_text(encoding="latin-1")
    assert "/INTER/" in texte
    assert "Balistique" in rendu.lignes[0]


def test_sans_original_refuse(tmp_path, ressources_materiaux):
    copie = tmp_path / "x_0000.rad"
    copie.write_text(STARTER, encoding="latin-1")
    with pytest.raises(dc.ErreurDefinitions, match="original"):
        dc.appliquer(copie, dc.Definitions(), NOMS, ressources_materiaux)


# --- chaîne réelle : .inp -> inp2rad (LM9 de hub_lanceur) -> définitions -----------------

PETIT_INP = """*Heading
essai definitions
*Node
1, 0., 0., 0.
2, 10., 0., 0.
3, 0., 10., 0.
4, 0., 0., 10.
5, 20., 0., 0.
*Element, Type=C3D4, Elset=Solide_1
1, 1, 2, 3, 4
*Element, Type=C3D4, Elset=Solide_2
2, 2, 5, 3, 4
*Nset, Nset=Dessus_socle
1, 2, 3
*Solid Section, Elset=Solide_1, Material=MATERIAU_PROVISOIRE
*Solid Section, Elset=Solide_2, Material=MATERIAU_PROVISOIRE
*Material, Name=MATERIAU_PROVISOIRE
*Density
7.85e-09
*Elastic
210000, 0.3
"""


def test_chaine_reelle_inp2rad_puis_definitions(tmp_path, ressources_materiaux):
    """MC19 + LM9 + DC4 : inp2rad garde les noms Elset / Nset en titres, et
    les définitions retrouvent leurs cartes ; une 2e conversion sur une copie
    générée la remplace (code 0)."""
    from mailleur import hub_lanceur as hl
    inp = tmp_path / "ass.inp"
    inp.write_text(PETIT_INP, encoding="ascii")
    lignes: list[str] = []
    copie, code = hl.convertir_inp(inp, lignes.append)
    assert code == 0 and copie.name == "ass_0000.rad" and ed.chemin_original(copie).is_file()
    d = dc.Definitions(
        materiaux=[dc.materiau("M", "S355 essai", "johnson_cook", [1, 2])],
        conditions=[dc.condition(dc.BCS, "Encastrement", selection="Dessus socle", ddl=[1] * 6)])
    dc.appliquer(copie, d, NOMS, ressources_materiaux)
    modele = ed.ModeleEditable.ouvrir(copie)
    assert {p.titre for p in modele.pieces.values()} == {"Solide_1", "Solide_2"}
    assert len({p.materiau for p in modele.pieces.values()}) == 1
    assert "Encastrement" in copie.read_text(encoding="latin-1")
    # Reconversion : la copie retouchée PAR SIMULHUB est gardée par l'enveloppe (code 4),
    # puis refaite depuis le nouvel original par appliquer (DC8).
    _copie, code = hl.convertir_inp(inp)
    assert code == 4
    dc.appliquer(copie, d, NOMS, ressources_materiaux)
    assert copie.read_text(encoding="latin-1").count("/BCS/") == 1


def test_conversion_d_un_inp_absent(tmp_path):
    from mailleur import hub_lanceur as hl
    with pytest.raises(hl.ErreurMailleur):
        hl.convertir_inp(tmp_path / "absent.inp")
