# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_service_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : redirection des chemins sûre sous Windows) ; 1.0 (2026-12-14)
================================================================================
Tests de hub_service_courbes (F1–F6) et de hub_courbes_rendu, sur une copie
du hub_config_serveur.ini LIVRE dont seuls les chemins sont redirigés vers
tmp_path. Les sources sont de petits CSV écrits par les tests ; un test lit
aussi le jeu d'essai réel (jeux_essai/courbes) s'il est présent.
================================================================================
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pytest

from coeur import hub_core
from coeur import hub_courbes
from coeur import hub_courbes_rendu
from serveur.appli import hub_service as s
from serveur.appli import hub_service_courbes as sc
from coeur.hub_core import charger_configuration
from coeur.hub_courbes import ErreurCourbes

__version__ = "1.1"

ICI = Path(__file__).resolve().parents[1]
INI_LIVRE = ICI / "hub_config_serveur.ini"
JEU_REEL = ICI / "jeux_essai" / "courbes" / "SIR-XT01_Recale1.csv"


@pytest.fixture
def monde(tmp_path, monkeypatch):
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", True)
    etudes = tmp_path / "etudes"
    donnees = tmp_path / "donnees"
    for d in (etudes, donnees):
        d.mkdir()
    texte = INI_LIVRE.read_text(encoding="utf-8")
    # Chemins écrits avec « / » et remplacement par une fonction : voir le
    # même passage de test_hub_service.py (I20, et « bad escape \U » de re.sub
    # avec un chemin Windows).
    texte = re.sub(r"(?m)^r1 = /etudes$", lambda _m: f"r1 = {etudes.as_posix()}", texte)
    texte = texte.replace("journal_travaux = /donnees/travaux.json",
                          f"journal_travaux = {donnees.as_posix()}/travaux.json")
    ini = donnees / "hub_config_serveur.ini"
    ini.write_text(texte, encoding="utf-8")
    config = charger_configuration(ini)
    projet = s.nouveau_projet("Projet A", config)
    etude = s.nouvelle_etude("Etude 1", projet, config)
    csv = etude / "resultats" / "csv"
    csv.mkdir(parents=True)
    t = np.linspace(0.0, 1e-3, 201)
    lignes = ["temps;force;vitesse"] + [f"{a:.6e};{np.sin(2e4 * a):.6e};{a * 1e3:.6e}"
                                         for a in t]
    (csv / "essaiT01.csv").write_text("\n".join(lignes), encoding="utf-8")
    return config, etude, tmp_path


def _atelier(monde) -> tuple[sc.Atelier, Path]:
    config, etude, _ = monde
    atelier = sc.Atelier(config)
    source = etude / "resultats" / "csv" / "essaiT01.csv"
    assert atelier.ouvrir_fichier(str(source)) == "source"
    atelier.lire_tout_de_suite()
    return atelier, source


# --- ouvrir et lire ------------------------------------------------------------

def test_ouvrir_une_source_puis_premiere_courbe(monde):
    atelier, source = _atelier(monde)
    assert atelier.etude == monde[1]
    assert atelier.dossier == source.parent
    identifiant = atelier.ajouter_courbe()
    d = atelier.courbe_en_dict(identifiant)
    assert (d["x"], d["y"]) == (0, 1)             # colonnes 1 et 2, rien d'interprété (T2)
    series, messages = atelier.series()
    assert len(series) == 1 and series[0].x.size == 201 and not messages


def test_fichiers_proposes_de_l_etude(monde):
    atelier, _ = _atelier(monde)
    (monde[1] / "_archives").mkdir()
    (monde[1] / "_archives" / "vieux.csv").write_text("a;b\n1;2", encoding="utf-8")
    noms = [f["title"] for f in atelier.fichiers_proposes()]
    assert noms == ["resultats/csv/essaiT01.csv"]       # dossiers « _ » exclus


def test_source_hors_racines_refusee(monde, tmp_path):
    atelier, _ = _atelier(monde)
    dehors = tmp_path / "dehors.csv"
    dehors.write_text("a;b\n1;2", encoding="utf-8")
    with pytest.raises(s.ErreurService):
        atelier.ajouter_source(str(dehors))


def test_modele_avec_source_hors_racines_signale_sans_lire(monde, tmp_path):
    """F2 : une source d'un modèle hors des racines reçoit un message, pas de lecture."""
    config, etude, _ = monde
    dehors = tmp_path / "dehors.csv"
    dehors.write_text("a;b\n1;2", encoding="utf-8")
    modele = hub_courbes.Modele()
    modele.ajouter_source(dehors)
    chemin = etude / "m.courbes.json"
    chemin.write_bytes(hub_courbes.octets_modele(modele, chemin))
    atelier = sc.Atelier(config)
    atelier.ouvrir_modele(str(chemin))
    assert atelier.lectures_a_faire() == []
    assert any("racine" in m for m in atelier.messages())


def test_lecture_perimee_ignoree(monde):
    """F6 : le résultat d'une lecture devenue périmée n'est jamais appliqué."""
    atelier, _ = _atelier(monde)
    sid = atelier.modele.sources[0].identifiant
    premiere = atelier.lectures_a_faire()[0]
    seconde = atelier.lectures_a_faire()[0]
    assert not atelier.lecture_terminee(premiere, None, "vieille erreur")
    assert sid not in atelier.erreurs
    assert atelier.lecture_terminee(seconde, *sc.lire_table(seconde))
    assert atelier.en_lecture == set()


def test_regler_lecture_demande_relecture(monde):
    atelier, _ = _atelier(monde)
    sid = atelier.modele.sources[0].identifiant
    assert atelier.regler_lecture(sid, ";", ".", "")
    assert not atelier.regler_lecture(sid, ";", ".", "")
    atelier.regler_lecture(sid, ",", "", "")
    atelier.lire_tout_de_suite()
    # Séparateur imposé faux : la lecture dit ce qu'elle a fait (T3, F5).
    assert sid in atelier.erreurs or atelier.tables[sid].separateur == ","


# --- fiche d'une courbe --------------------------------------------------------

def test_appliquer_courbe_complete(monde):
    atelier, _ = _atelier(monde)
    cid = atelier.ajouter_courbe()
    d = atelier.courbe_en_dict(cid)
    d.update(y=2, libelle="Vitesse", cfc="600", facteur_y="2,5", couleur="#ff0000",
             style="--", epaisseur="2")
    atelier.appliquer_courbe(d)
    c = atelier.modele.courbe(cid)
    assert c.y.nom == "vitesse" and c.y.indice == 2      # nom ET position (T4)
    assert c.cfc == 600 and c.facteur_y == 2.5 and c.style == "--"
    assert atelier.modifie


@pytest.mark.parametrize("champ, valeur", [
    ("cfc", "-3"), ("facteur_x", "deux"), ("couleur", "pas_une_couleur"),
    ("epaisseur", "0"), ("style", "~"), ("moyenne_glissante", "beaucoup"),
])
def test_valeur_invalide_ne_change_rien(monde, champ, valeur):
    """F5 : refus avec message, et la courbe reste telle quelle."""
    atelier, _ = _atelier(monde)
    cid = atelier.ajouter_courbe()
    avant = atelier.modele.courbe(cid)
    d = atelier.courbe_en_dict(cid)
    d[champ] = valeur
    with pytest.raises(ErreurCourbes):
        atelier.appliquer_courbe(d)
    assert atelier.modele.courbe(cid) is avant


def test_reference_circulaire_refusee(monde):
    """W10 : une courbe ne peut pas viser une courbe qui dépend d'elle."""
    atelier, _ = _atelier(monde)
    c1 = atelier.ajouter_courbe()
    c2 = atelier.ajouter_calculee(c1)
    d = atelier.courbe_en_dict(c1)
    assert c2 not in [o["value"] for o in d["candidates"]]
    d.update(nature=hub_courbes.NATURE_OPERATION, a=c2, b=c2, operateur="+")
    with pytest.raises(ErreurCourbes, match="circulaire"):
        atelier.appliquer_courbe(d)


def test_spectre_dans_un_graphe_de_spectres(monde):
    atelier, _ = _atelier(monde)
    c1 = atelier.ajouter_courbe()
    sp = atelier.ajouter_spectre(c1)
    courbe = atelier.modele.courbe(sp)
    assert courbe.graphe != atelier.modele.courbe(c1).graphe
    assert atelier.modele.graphe_actif.axe_x.minimum == 0.0
    d = atelier.courbe_en_dict(sp)
    d.update(cfc="60", operation=hub_courbes.OPERATION_DERIVEE)
    atelier.appliquer_courbe(d)
    # T16 : ni filtre ni dérivée sur un spectre.
    assert atelier.modele.courbe(sp).cfc is None
    assert atelier.modele.courbe(sp).operation == hub_courbes.OPERATION_AUCUNE


def test_retirer_source_retire_ses_courbes_et_dependantes(monde):
    atelier, _ = _atelier(monde)
    sid = atelier.modele.sources[0].identifiant
    c1 = atelier.ajouter_courbe()
    atelier.ajouter_calculee(c1)
    assert atelier.courbes_d_une_source(sid) == 2
    assert atelier.retirer_source(sid) == 2
    assert atelier.modele.courbes == []


def test_deplacer_dupliquer(monde):
    atelier, _ = _atelier(monde)
    c1 = atelier.ajouter_courbe()
    c2 = atelier.dupliquer_courbe(c1)
    assert [c.identifiant for c in atelier.modele.courbes] == [c1, c2]
    atelier.deplacer_courbe(c2, -1)
    assert [c.identifiant for c in atelier.modele.courbes] == [c2, c1]
    atelier.deplacer_courbe(c2, -1)                     # déjà en tête : rien
    assert atelier.modele.courbes[0].identifiant == c2


# --- mise en forme -------------------------------------------------------------

def test_forme_appliquee_et_refus_sans_effet(monde):
    atelier, _ = _atelier(monde)
    atelier.ajouter_axe_y()
    f = atelier.forme_en_dict()
    f.update(titre="Essai", x_min="0", x_max="1e-3", position_legende="dehors_droite")
    f["axes_y"][1]["grille"] = hub_courbes.GRILLE_POINTILLES
    atelier.appliquer_forme(f)
    g = atelier.modele.graphe_actif
    assert g.titre == "Essai" and g.axe_x.maximum == 1e-3
    assert g.axes_y[1].grille == hub_courbes.GRILLE_POINTILLES
    f2 = atelier.forme_en_dict()
    f2.update(titre="Autre", x_min="zéro")
    with pytest.raises(ErreurCourbes):
        atelier.appliquer_forme(f2)
    assert g.titre == "Essai"                           # F5 : rien n'a changé


def test_retirer_le_dernier_graphe_refuse(monde):
    atelier, _ = _atelier(monde)
    with pytest.raises(ErreurCourbes):
        atelier.retirer_graphe(atelier.modele.actif)


# --- image, zoom (F3, F4) ------------------------------------------------------

def test_image_ecran_et_zoom_sans_toucher_au_modele(monde):
    atelier, _ = _atelier(monde)
    atelier.ajouter_courbe()
    png = atelier.image_ecran()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    avant = atelier.modele.axe_x.minimum
    assert not atelier.zoomer(100, 100, 102, 102)       # un clic, pas un zoom
    assert atelier.zoomer(300, 100, 700, 400)
    x0, x1 = atelier.zoom[atelier.modele.actif]["x"]
    assert 0.0 < x0 < x1 < 1e-3
    assert atelier.modele.axe_x.minimum == avant        # F3
    atelier.image_ecran()                               # redessin avec le zoom
    assert atelier.figer_zoom()
    assert atelier.modele.axe_x.minimum == pytest.approx(x0)
    assert not atelier.zoom


def test_vue_entiere(monde):
    atelier, _ = _atelier(monde)
    atelier.ajouter_courbe()
    atelier.image_ecran()
    atelier.zoomer(300, 100, 700, 400)
    atelier.vue_entiere()
    assert not atelier.figer_zoom()


def test_figer_zoom_garde_un_axe_aligne(monde):
    """W13 : un axe Y aligné n'a pas de bornes figées."""
    atelier, _ = _atelier(monde)
    c1 = atelier.ajouter_courbe()
    c2 = atelier.dupliquer_courbe(c1)
    y2 = atelier.ajouter_axe_y()
    d = atelier.courbe_en_dict(c2)
    d.update(axe=y2, y=2)
    atelier.appliquer_courbe(d)
    atelier.image_ecran()
    atelier.zoomer(300, 100, 700, 400)
    atelier.figer_zoom()
    assert atelier.modele.axe(y2).minimum is None
    assert atelier.modele.axe("y1").minimum is not None


def test_rendu_identique_bureau_et_serveur(monde):
    """F4 : le bureau réexporte la même fonction de dessin."""
    pytest.importorskip("PySide6")
    from bureau import hub_gui_courbes
    assert hub_gui_courbes.dessiner is hub_courbes_rendu.dessiner
    assert hub_gui_courbes.rendre_image is hub_courbes_rendu.rendre_image


# --- enregistrer, exporter (F1, F2) --------------------------------------------

def test_enregistrer_puis_reecrire(monde):
    atelier, source = _atelier(monde)
    atelier.ajouter_courbe()
    chemin = atelier.enregistrer("trace")
    assert chemin == source.parent / "trace.courbes.json"
    assert not atelier.modifie
    atelier.modele.titre = "nouveau"
    atelier.modifie = True
    atelier.enregistrer()                               # réécriture (A9)
    assert json.loads(chemin.read_text(encoding="utf-8"))["graphes"][0]["titre"] == "nouveau"
    with pytest.raises(ErreurCourbes, match="existe déjà"):
        atelier.enregistrer("trace")


def test_enregistrer_sous_ne_remplace_pas_un_fichier_de_simulation(monde):
    """A9 : même avec « remplacer », un fichier qui n'est pas un modèle est protégé."""
    atelier, source = _atelier(monde)
    piege = source.parent / "piege.courbes.json"
    piege.write_text("/BEGIN deck", encoding="utf-8")
    with pytest.raises(hub_core.ErreurSimulHub):
        atelier.enregistrer("piege", remplacer=True)
    assert piege.read_text(encoding="utf-8") == "/BEGIN deck"


@pytest.mark.parametrize("nom", ["../dehors", "a/b", "", "..", "x\\y"])
def test_nom_avec_chemin_refuse(monde, nom):
    atelier, _ = _atelier(monde)
    atelier.ajouter_courbe()
    with pytest.raises(ErreurCourbes):
        atelier.exporter_csv(nom)


def test_exports_image_csv_autonome(monde):
    atelier, source = _atelier(monde)
    atelier.ajouter_courbe()
    (png,) = atelier.exporter_image("figure", "png")
    (jpg,) = atelier.exporter_image("figure", "jpeg")
    (csv,) = atelier.exporter_csv("courbes")
    autonome = atelier.exporter_autonome()
    assert png.read_bytes()[:4] == b"\x89PNG" and jpg.suffix == ".jpg"
    assert csv.read_text(encoding="utf-8").count("\n") > 100
    assert hub_courbes.ouvrir_modele(autonome).autonome
    with pytest.raises(ErreurCourbes, match="existent déjà"):
        atelier.exporter_image("figure", "png")         # jamais de remplacement


def test_export_tous_les_graphes_rien_si_un_nom_pris(monde):
    """W14 : un fichier par graphe ; un nom déjà pris et rien n'est écrit."""
    atelier, source = _atelier(monde)
    c1 = atelier.ajouter_courbe()
    atelier.ajouter_spectre(c1)
    (source.parent / "fig_Spectre.png").write_bytes(b"x")
    with pytest.raises(ErreurCourbes):
        atelier.exporter_image("fig", "png", tous=True)
    assert not (source.parent / "fig_Graphe 1.png").exists()
    (source.parent / "fig_Spectre.png").unlink()
    ecrits = atelier.exporter_image("fig", "png", tous=True)
    assert sorted(p.name for p in ecrits) == ["fig_Graphe 1.png", "fig_Spectre.png"]


def test_export_pendant_une_lecture_refuse(monde):
    atelier, _ = _atelier(monde)
    atelier.ajouter_courbe()
    atelier.lectures_a_faire()
    with pytest.raises(ErreurCourbes, match="lecture"):
        atelier.exporter_csv("x")


def test_autonome_ne_relit_rien_et_s_enregistre_en_ordinaire(monde):
    atelier, source = _atelier(monde)
    atelier.ajouter_courbe()
    autonome = atelier.exporter_autonome("fige")
    atelier2 = sc.Atelier(monde[0])
    atelier2.ouvrir_modele(str(autonome))
    assert atelier2.autonome and atelier2.lectures_a_faire() == []
    with pytest.raises(ErreurCourbes, match="autonome"):
        atelier2.ajouter_source(str(source))
    atelier2.enregistrer("ordinaire")
    assert not atelier2.autonome


def test_description_json(monde):
    atelier, _ = _atelier(monde)
    atelier.ajouter_courbe()
    d = atelier.description()
    json.dumps(d)
    json.dumps(sc.choix())
    assert d["sources"][0]["etat"].startswith("201 lignes")
    assert d["titre"].endswith("*")


@pytest.mark.skipif(not JEU_REEL.is_file(), reason="jeu d'essai réel absent")
def test_jeu_d_essai_reel(monde):
    config, etude, _ = monde
    cible = etude / "resultats" / "csv" / JEU_REEL.name
    cible.write_bytes(JEU_REEL.read_bytes())
    atelier = sc.Atelier(config)
    atelier.ouvrir_fichier(str(cible))
    atelier.lire_tout_de_suite()
    atelier.ajouter_courbe()
    assert atelier.image_ecran()[:4] == b"\x89PNG"
    assert not [m for m in atelier.messages() if "ERREUR" in m]
