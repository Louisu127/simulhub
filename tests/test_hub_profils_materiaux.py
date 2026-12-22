# -*- coding: utf-8 -*-
"""SimulHub — choix de modèles, bibliothèque et Starter natif.
VERSION : 1.1 (2026-12-22, bilan préalable) ; 1.0 (2026-12-21)
"""
import json

import pytest

from mailleur import hub_calcul as ca, hub_definitions_cao as dc, hub_export_rad as ex
from radcoeur import rad_materiaux as rm
from test_hub_definitions_cao import _module_d_essai, ressources_d_essai
from test_hub_export_rad import solide

__version__ = "1.1"

exemples = _module_d_essai("test_rad_materiaux")


def test_echange(tmp_path):
    m = exemples.acier()
    f = tmp_path / "source.json"
    rm.enregistrer_bibliotheque([m], f)
    assert json.loads(f.read_text(encoding="utf-8"))["format"] == 4
    m.profil = {"loi": "johnson_cook", "rupture": "biquad"}
    rm.exporter([m], f)
    assert json.loads(f.read_text(encoding="utf-8"))["format"] == 5
    e = rm.lire_echange(exemples.SCHEMA, f)
    assert not e.avertissement and e.materiaux[0].profil == m.profil
    f2 = tmp_path / "nouveau.json"
    rm.enregistrer_bibliotheque(e.materiaux, f2)
    assert rm.charger_bibliotheque(exemples.SCHEMA, f2)[0] == e.materiaux


@pytest.mark.parametrize("profil", [None, [], {"rupture": "biquad"}, {"loi": "loi_inconnue"},
                                    {"loi": "elastique", "rupture": "biquad"}, {"loi": "mooney_rivlin"}])
def test_import_incompatible(tmp_path, profil):
    f = tmp_path / "mat.json"
    m = exemples.acier()
    m.type = "elasto_plastique"
    rm.enregistrer_bibliotheque([m], f)
    brut = json.loads(f.read_text(encoding="utf-8"))
    brut["materiaux"][0]["profil"] = profil
    f.write_text(json.dumps(brut), encoding="utf-8")
    e = rm.lire_echange(exemples.SCHEMA, f)
    assert "profil" in e.avertissement and not e.materiaux[0].profil
    assert "jc_a" in e.materiaux[0].valeurs


def test_champs_du_schema():
    schema = exemples.SCHEMA
    for modele in schema.modeles.values():
        assert set(modele.obligatoires) <= modele.elements()
        assert modele.elements() <= (schema.parametres.keys() | schema.courbes.keys()
                                     | schema.series.keys() | schema.faisceaux.keys())
    assert {"mr_c10", "mr_c01"} <= schema.modeles["mooney_rivlin"].elements()
    assert "mr_c01" not in schema.modeles["neo_hooke"].elements()
    assert "l36_courbes" in schema.modeles["law36"].elements()


def exporter(tmp_path, materiau, *, erreur_bilan="", **locaux):
    r = ressources_d_essai()
    r.materiaux = [materiau]
    ligne = dc.materiau("A", materiau.nom, pieces=[2], **materiau.profil,
                        parametres={k: dict(valeur=v, unite=r.schema.parametres[k].unite)
                                    for k, v in locaux.items()})
    d = dc.Definitions.de_dict(dc.Definitions(materiaux=[ligne]).en_dict())
    motifs = ex.problemes_affectations(d, {2: {4}}, r)
    if erreur_bilan:
        assert erreur_bilan in "\n".join(motifs)
    else:
        assert not motifs, motifs
    chemin = tmp_path / "cas.shm"
    resultat = ex.generer(chemin, solide(), {2: "Bloc"}, [], d, r, ca.Calcul(), ex.empreintes(chemin))
    assert "/RUN/cas/1" in resultat.moteur.read_text()
    return resultat.copie.read_text(encoding="latin-1")


def test_law42_locale(tmp_path):
    m = exemples.caoutchouc()
    m.profil = {"loi": "mooney_rivlin"}
    texte = exporter(tmp_path, m, mr_c10="1,15", mr_c01="0,32")
    lignes = exemples.bloc(texte, "/MAT/OGDEN/2")
    assert float(lignes[3][:20]) == 2.3 and float(lignes[3][20:40]) == -.64
    assert not lignes[4].strip() and list(map(float, lignes[5].split())) == [2, -2]
    assert m.valeurs["mr_c10"].valeur == .8 and m.valeurs["mr_c01"].valeur == .2


def test_law2_traction_et_biquad(tmp_path):
    m = exemples.acier(jct_limite_elastique=rm.Valeur(355, "MPa"), jct_resistance=rm.Valeur(510, "MPa"),
                       jct_allongement_rm=rm.Valeur(.15, "-"))
    m.profil = {"loi": "johnson_cook_traction", "rupture": "biquad"}
    texte = exporter(tmp_path, m, jc_c="0,03", bq_c3="0,75")
    lignes = exemples.bloc(texte, "/MAT/PLAS_JOHNS/2")
    assert int(lignes[2][40:50]) == 1 and float(lignes[3][20:40]) == 510
    assert float(lignes[4][:20]) == .03 and float(lignes[4][20:40]) == 1
    assert float(exemples.bloc(texte, "/FAIL/BIQUAD/2")[0][40:60]) == .75


def test_law36_et_biquad(tmp_path):
    m = exemples.acier_tabule()
    m.profil = {"loi": "law36", "rupture": "biquad"}
    texte = exporter(tmp_path, m)
    lignes = exemples.bloc(texte, "/MAT/PLAS_TAB/2")
    assert int(lignes[3][:10]) == 3 and "/FAIL/BIQUAD/2" in texte
    assert all(f"/FUNCT/{i}\n" in texte for i in lignes[5].split())
    assert list(map(float, lignes[7].split())) == [0, 100, 1000]


def test_viscosite(tmp_path):
    m = exemples.avec_prony(exemples.nez_sirx())
    m.profil = {"loi": "law70", "viscosite": "visc_prony"}
    texte = exporter(tmp_path, m)
    assert texte.index("/MAT/LAW70/2") < texte.index("/VISC/PRONY/2") < texte.index("/FUNCT/")


def test_conversion_law36_avant_edition(tmp_path):
    m = exemples.acier_tabule()
    m.profil = {"loi": "law36"}
    c = m.faisceaux["l36_courbes"][1]
    c.unite_y = "GPa"
    c.points = [(0., .4), (.1, .5)]
    f = tmp_path / "source.json"
    rm.enregistrer_bibliotheque([m], f)
    e = rm.lire_echange(exemples.SCHEMA, f)
    assert not e.avertissement
    convertie = e.materiaux[0].faisceaux["l36_courbes"][1]
    assert convertie.unite_y == "MPa" and convertie.points == [(0., 400.), (.1, 500.)]
    texte = exporter(tmp_path, e.materiaux[0])
    n = exemples.bloc(texte, "/MAT/PLAS_TAB/2")[5].split()[1]
    points = exemples.bloc(texte, f"/FUNCT/{n}")
    assert float(points[1][20:40]) == 400 and float(points[2][20:40]) == 500
    assert c.unite_y == "GPa"


def test_faisceau_incompatible(tmp_path):
    m = exemples.acier_tabule()
    m.profil = {"loi": "law36"}
    m.faisceaux["l36_courbes"][1].indice.unite = "mm"
    f = tmp_path / "source.json"
    rm.enregistrer_bibliotheque([m], f)
    e = rm.lire_echange(exemples.SCHEMA, f)
    assert "l36_courbes" in e.avertissement and not e.materiaux[0].faisceaux
    with pytest.raises(dc.ErreurDefinitions, match="obligatoires"):
        exporter(tmp_path, e.materiaux[0], erreur_bilan="obligatoires")
    assert not list(tmp_path.glob("*.rad"))


def test_bilan_courbe_et_options_invalides(tmp_path):
    m = exemples.acier_tabule()
    m.profil = {"loi": "law36"}
    m.faisceaux["l36_courbes"][1].points = [(0., 400.), (0., 500.)]
    with pytest.raises(dc.ErreurDefinitions, match="strictement"):
        exporter(tmp_path, m, erreur_bilan="strictement")
    assert not list(tmp_path.glob("*.rad"))


def test_bilan_viscosite_incompatible(tmp_path):
    m = exemples.avec_prony(exemples.caoutchouc())
    m.profil = {"loi": "mooney_rivlin", "viscosite": "visc_prony"}
    with pytest.raises(dc.ErreurDefinitions, match="ne s'applique pas"):
        exporter(tmp_path, m, erreur_bilan="ne s'applique pas")
    assert not list(tmp_path.glob("*.rad"))
