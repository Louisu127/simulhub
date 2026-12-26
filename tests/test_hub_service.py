# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_service.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.7 (2026-12-26 : .shm rangé dans modele/, .ini serveur 1.6) ; 1.6 (2026-12-19 : hub_config_serveur.ini 1.4) ; 1.5 (2026-12-17 : tests du service sautés sous Windows, voir plus bas) ;
          1.4 (2026-12-16 : redirection des chemins sûre sous Windows,
          rediriger_ini) ; 1.3 (2026-12-16 : .ini serveur 1.3, libellés anglais) ; 1.2 (2026-12-14) — 1.1 : .ini livré en 1.1 (page Courbes) ; 1.2 : .ini 1.2, réglages PrePoMax
================================================================================
Tests de hub_service (S1–S5) sur une copie du hub_config_serveur.ini LIVRE,
dont seuls les chemins sont redirigés vers tmp_path : le pipeline testé est
donc le vrai.

La redirection passe par rediriger_ini, testée seule avec un chemin Windows
simulé (PureWindowsPath) : la suite tourne aussi sous Windows, où str() d'un
chemin contient « \\U » (C:\\Users\\...), que re.sub prenait pour un
échappement (« bad escape \\U », 2026-12-16).

SOUS WINDOWS (1.5, 2026-12-17) : le fixture `monde` saute ses tests. Le
service ne tourne que dans le conteneur Linux et sa section [serveur]
n'accepte, à juste titre, que des chemins Linux (« /echange ») : aucun
dossier temporaire de Windows (« C:/... ») ne peut y être écrit. Assouplir
ce contrôle pour les tests affaiblirait la vérification réelle. Les tests
sans `monde`, dont test_redirection_avec_un_chemin_windows, restent exécutés.
================================================================================
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from pathlib import Path, PurePath, PureWindowsPath

import pytest

from coeur import hub_core
from coeur import hub_echange
from serveur.appli import hub_service as s
from coeur.hub_core import charger_configuration

__version__ = "1.5"

INI_LIVRE = Path(__file__).resolve().parents[1] / "hub_config_serveur.ini"


def rediriger_ini(texte: str, etudes: PurePath, donnees: PurePath, echange: PurePath) -> str:
    """Redirige les chemins du .ini serveur livré vers des dossiers d'essai.

    Les chemins sont écrits avec « / » (as_posix) : sous Windows, str()
    donnerait « C:\\Users\\... », refusé par I20 (forcé dans le fixture). Le
    remplacement de re.sub passe par une fonction, recopiée telle quelle :
    une chaîne y serait lue comme un gabarit, où « \\U » est une erreur.
    """
    texte = re.sub(r"(?m)^r1 = /etudes$", lambda _m: f"r1 = {etudes.as_posix()}", texte)
    texte = texte.replace("dossier_echange = /echange",
                          f"dossier_echange = {echange.as_posix()}")
    return texte.replace("journal_travaux = /donnees/travaux.json",
                         f"journal_travaux = {donnees.as_posix()}/travaux.json\n"
                         f"dossier_exports = {donnees.as_posix()}/exports")


@pytest.fixture
def monde(tmp_path, monkeypatch):
    if os.name == "nt":
        pytest.skip("service serveur : la section [serveur] n'accepte que des chemins "
                    "Linux (/...), impossibles à créer sous Windows")
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", True)
    etudes = tmp_path / "etudes"
    donnees = tmp_path / "donnees"
    echange = tmp_path / "echange"
    for d in (etudes, donnees, echange):
        d.mkdir()
    texte = INI_LIVRE.read_text(encoding="utf-8")
    texte = rediriger_ini(texte, etudes, donnees, echange)
    ini = donnees / "hub_config_serveur.ini"
    ini.write_text(texte, encoding="utf-8")
    config = charger_configuration(ini)
    reglages = s.lire_reglages_serveur(ini)
    projet = s.nouveau_projet("Projet A", config)
    etude = s.nouvelle_etude("Etude 1", projet, config)
    return config, reglages, etude, tmp_path


def test_redirection_avec_un_chemin_windows():
    """Cas Windows reproduit sous tout système : « C:\\Users\\... » ne doit ni
    faire échouer re.sub, ni laisser d'antislash (I20)."""
    base = PureWindowsPath(r"C:\Users\louis\AppData\Local\Temp\essai")
    texte = rediriger_ini(INI_LIVRE.read_text(encoding="utf-8"),
                          base / "etudes", base / "donnees", base / "echange")
    assert "r1 = C:/Users/louis/AppData/Local/Temp/essai/etudes" in texte.splitlines()
    assert "dossier_echange = C:/Users/louis/AppData/Local/Temp/essai/echange" in texte
    assert "journal_travaux = C:/Users/louis/AppData/Local/Temp/essai/donnees/travaux.json" in texte
    lignes = [l for l in texte.splitlines()
              if "\\" in l and not l.lstrip().startswith((";", "motif"))]
    assert lignes == []


def _scan(config, etude):
    projets, _ = s.arborescence(config)
    return s.trouver_etude(projets, etude)


# --- S5 ----------------------------------------------------------------------

def test_reglages_livres(monde):
    _, reglages, _, _ = monde
    assert reglages.taille_max_envoi == 500 * s.MO
    assert s.sous_dossier_envoi("Piece.STEP", reglages) == "geometrie"
    assert s.sous_dossier_envoi("m.pmx", reglages) == "modele"
    assert s.sous_dossier_envoi("m.SHM", reglages) == "modele"        # .ini 1.6
    assert s.sous_dossier_envoi("notes.txt", reglages) == ""
    assert ".pmx" in reglages.extensions["prepomax"]
    assert reglages.adresses["radedit"].endswith(":7072")


@pytest.mark.parametrize("ligne", [
    "taille_max_envoi = beaucoup",
    "taille_max_envoi = 0",
    "dossier_echange = echange",
    "rangement_envoi =\n    stp geometrie",
    "rangement_envoi =\n    stp = ../dehors",
])
def test_reglage_invalide_refuse(tmp_path, ligne):
    ini = tmp_path / "x.ini"
    ini.write_text(f"[serveur]\n{ligne}\n", encoding="utf-8")
    with pytest.raises(hub_core.ErreurConfiguration):
        s.lire_reglages_serveur(ini)


def test_section_absente_donne_les_defauts(tmp_path):
    ini = tmp_path / "x.ini"
    ini.write_text("[general]\n", encoding="utf-8")
    reglages = s.lire_reglages_serveur(ini)
    assert reglages.dossier_echange == Path("/echange")


# --- S2 ----------------------------------------------------------------------

def test_chemin_hors_racine_refuse(monde):
    config, _, etude, tmp_path = monde
    dehors = tmp_path / "secret.txt"
    dehors.write_text("x")
    with pytest.raises(s.ErreurService):
        s.verifier_chemin(dehors, config)
    with pytest.raises(s.ErreurService):
        s.verifier_chemin(f"{etude}/../../../secret.txt", config)
    with pytest.raises(s.ErreurService):
        s.verifier_chemin("relatif.txt", config)
    assert s.verifier_chemin(etude, config, dossier=True) == etude.resolve()


# --- S3 : envoi --------------------------------------------------------------

def test_envoi_range_selon_l_extension(monde):
    config, reglages, etude, _ = monde
    with s.Reception("C:\\Users\\louis\\piece.stp", reglages) as reception:
        reception.ecrire(b"ISO-10303-21;")
        chemin = reception.ranger(etude, config)
    assert chemin == etude.resolve() / "geometrie" / "piece.stp"
    assert chemin.read_bytes() == b"ISO-10303-21;"


def test_envoi_n_ecrase_jamais(monde):
    config, reglages, etude, _ = monde
    for contenu in (b"un", b"deux"):
        try:
            with s.Reception("piece.stp", reglages) as reception:
                reception.ecrire(contenu)
                reception.ranger(etude, config)
        except s.ErreurService as erreur:
            assert "existe déjà" in str(erreur)
    assert (etude / "geometrie" / "piece.stp").read_bytes() == b"un"


def test_envoi_trop_gros_refuse_pendant_la_reception(monde):
    config, reglages, etude, _ = monde
    from dataclasses import replace
    petit = replace(reglages, taille_max_envoi=10)
    with pytest.raises(s.ErreurService, match="taille maximale"):
        with s.Reception("piece.stp", petit) as reception:
            reception.ecrire(b"x" * 6)
            reception.ecrire(b"x" * 6)
    assert not (etude / "geometrie" / "piece.stp").exists()


@pytest.mark.parametrize("nom", ["", "..", "a:b.stp", "CON"])
def test_nom_d_envoi_invalide(monde, nom):
    _, reglages, _, _ = monde
    with pytest.raises(s.ErreurService):
        s.Reception(nom, reglages)


def test_envoi_sans_sous_dossier_va_a_la_racine(monde):
    config, reglages, etude, _ = monde
    (etude / "geometrie").rmdir()
    with s.Reception("piece.stp", reglages) as reception:
        reception.ecrire(b"x")
        assert reception.ranger(etude, config).parent == etude.resolve()


# --- Vue d'une étude, S4 -----------------------------------------------------

def test_vue_etude(monde):
    config, reglages, etude, _ = monde
    (etude / "geometrie" / "piece.stp").write_text("x")
    (etude / "modele" / "piece.pmx").write_text("x")
    (etude / "calcul").mkdir(exist_ok=True)
    (etude / "calcul" / "chute_0000.rad").write_text("x")
    (etude / "notes.txt").write_text("x")
    vue = s.vue_etude(_scan(config, etude), config)
    phases = {p["identifiant"]: p for b in vue["branches"] for p in b["phases"]}
    assert phases["starter"]["lancable"] is True
    assert phases["modele"]["lancable"] is False          # PrePoMax : échange
    entree = phases["starter"]["entrees"][0]
    assert entree["nom"] == "calcul/chute_0000.rad"
    assert entree["action"] == hub_echange.ACTION_LIEN    # RadEdit web
    modele = [f for f in phases["modele"]["sorties"] + phases["modele"]["entrees"]
              if f["nom"].endswith("piece.pmx")][0]
    assert modele["action"] == hub_echange.ACTION_ECHANGE and modele["cible"] == "prepomax"
    assert [f["nom"] for f in vue["hors_phase"]] == ["notes.txt"]
    assert vue["hors_phase"][0]["action"] == hub_echange.ACTION_TELECHARGER
    json.dumps(vue)   # tout est sérialisable pour trame


# --- Statuts et commentaires -------------------------------------------------

def test_statut_et_aval(monde):
    config, _, etude, _ = monde
    for phase in ("rad", "starter", "moteur"):
        s.definir_statut(etude, phase, "fait", config)
    assert "Starter" in " ".join(s.aval_concerne(etude, "rad", config)) or \
        s.aval_concerne(etude, "rad", config)
    modifiees = s.definir_statut(etude, "rad", "a_refaire", config, "maillage revu", aval=True)
    assert set(modifiees) >= {"starter", "moteur"}
    vue = s.vue_etude(_scan(config, etude), config)
    phases = {p["identifiant"]: p for b in vue["branches"] for p in b["phases"]}
    assert phases["moteur"]["statut"] == "a_refaire"
    assert phases["rad"]["commentaires"][0]["texte"] == "maillage revu"


def test_statut_inconnu_refuse(monde):
    config, _, etude, _ = monde
    with pytest.raises(s.ErreurService):
        s.definir_statut(etude, "rad", "presque", config)
    with pytest.raises(s.ErreurService):
        s.definir_statut(etude, "inexistante", "fait", config)


def test_commentaires(monde):
    config, _, etude, _ = monde
    s.ajouter_commentaire(etude, config, "note d'étude")
    s.ajouter_commentaire(etude, config, "note du moteur", "moteur")
    with pytest.raises(s.ErreurService):
        s.ajouter_commentaire(etude, config, "   ")
    vue = s.vue_etude(_scan(config, etude), config)
    assert vue["commentaires"][0]["texte"] == "note d'étude"


def test_etat_illisible_jamais_ecrase(monde):
    config, _, etude, _ = monde
    s.definir_statut(etude, "rad", "fait", config)
    from coeur.hub_etat import chemin_etat
    fichier = chemin_etat(etude, config)
    fichier.write_text("{illisible")
    with pytest.raises(s.ErreurService):
        s.ajouter_commentaire(etude, config, "texte")
    assert fichier.read_text() == "{illisible"


# --- Export ------------------------------------------------------------------

def test_export_zip_hors_etudes(monde):
    config, reglages, etude, _ = monde
    (etude / "geometrie" / "piece.stp").write_text("x")
    archive = s.exporter(etude, config, reglages)
    assert archive.parent == reglages.dossier_exports
    with zipfile.ZipFile(archive) as z:
        assert any(n.endswith("piece.stp") for n in z.namelist())
    assert s.verifier_export(archive, reglages) == archive.resolve()
    with pytest.raises(s.ErreurService):
        s.verifier_export(etude / "geometrie" / "piece.stp", reglages)


# --- Échange -----------------------------------------------------------------

def test_demande_d_ouverture(monde):
    config, reglages, etude, _ = monde
    pmx = etude / "modele" / "m.pmx"
    pmx.write_text("x")
    ident = s.demander_ouverture("prepomax", pmx, config, reglages)
    assert hub_echange.demandes_en_attente(reglages.dossier_echange, "prepomax")
    assert hub_echange.retirer_demande(reglages.dossier_echange, "prepomax", ident)
    txt = etude / "notes.txt"
    txt.write_text("x")
    with pytest.raises(s.ErreurService):
        s.demander_ouverture("prepomax", txt, config, reglages)


def test_adresse_lien(monde):
    _, reglages, _, _ = monde
    action = hub_echange.Action(hub_echange.ACTION_LIEN, "@radedit/?fichier={fichier}")
    assert s.adresse_lien(action, "/etudes/a.rad", reglages, "serv") == \
        "https://serv:7072/?fichier=/etudes/a.rad"


def test_taille_lisible():
    assert s.taille_lisible(0) == "0 o"
    assert s.taille_lisible(1536) == "1.5 ko"
    assert s.taille_lisible(5 * s.MO) == "5.0 Mo"


# --- Calculs et préférences --------------------------------------------------

def test_lancer_sans_entree_est_refuse(monde):
    config, reglages, etude, _ = monde
    from coeur.hub_reglages import lire_preferences
    gestionnaire = s.creer_gestionnaire(config, reglages, lire_preferences(config.chemin_ini))
    with pytest.raises(s.ErreurService, match="aucun fichier d'entrée"):
        s.lancer_phase(gestionnaire, config, etude, "starter")
    with pytest.raises(s.ErreurService):
        s.lancer_phase(gestionnaire, config, etude, "inexistante")
    assert reglages.journal_travaux.parent.is_dir()


def test_preferences_appliquees(monde):
    config, reglages, _, _ = monde
    from coeur.hub_reglages import lire_preferences
    prefs = lire_preferences(config.chemin_ini)
    gestionnaire = s.creer_gestionnaire(config, reglages, prefs)
    s.appliquer_preferences(gestionnaire, prefs, {"etudes_simultanees": 3,
                                                  "conversion_automatique": True})
    assert gestionnaire.etudes_simultanees == 3 and gestionnaire.enchainement_auto
    assert lire_preferences(config.chemin_ini).get("etudes_simultanees") == 3
    with pytest.raises(s.ErreurService):
        s.appliquer_preferences(gestionnaire, prefs, {"theme": "sombre"})
    with pytest.raises(s.ErreurService):
        s.appliquer_preferences(gestionnaire, prefs, {"etudes_simultanees": "deux"})


def test_decrire_travail_limite_la_sortie():
    from coeur.hub_travaux import EtatTravail
    etat = EtatTravail(identifiant="/e", nom_etude="p / e", phase="moteur", libelle="Moteur",
                       statut="en_cours", faits=0, total=1, fils=1, debut=0.0, duree=3725.0,
                       derniere_ligne="l9", lignes=tuple(f"l{i}" for i in range(10)), code=None,
                       message="", explication="", propositions=(), ouvrir_sortie=False)
    donnees = s.decrire_travail(etat, lignes=3)
    assert donnees["sortie"] == "l7\nl8\nl9" and donnees["duree"] == "1:02:05"
    assert s.decrire_travail(None) == {}


def test_version_ini(tmp_path):
    a, b = tmp_path / "a.ini", tmp_path / "b.ini"
    a.write_text("; x\n; VERSION : 1.0 (2026)\n", encoding="utf-8")
    b.write_text("; VERSION : 1.1\n", encoding="utf-8")
    assert s.version_ini(a) == "1.0" and s.version_ini(tmp_path / "absent") == ""
    assert s.avertissement_version_ini(a, a) == ""
    assert "1.1" in s.avertissement_version_ini(a, b)
    assert s.version_ini(INI_LIVRE) == "1.6"


def test_reglages_prepomax(tmp_path):
    """VERSION 1.2 : dossier et plafond du zip de PrePoMax, lus dans [serveur]."""
    r = s.lire_reglages_serveur(INI_LIVRE)
    assert r.dossier_prepomax == Path("/prepomax_appli")
    assert r.taille_max_prepomax == 2000 * s.MO
    ini = tmp_path / "a.ini"
    ini.write_text("[serveur]\ndossier_prepomax = prepomax\n", encoding="utf-8")
    with pytest.raises(s.ErreurConfiguration, match="dossier_prepomax"):
        s.lire_reglages_serveur(ini)
