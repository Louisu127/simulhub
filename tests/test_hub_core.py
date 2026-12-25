# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_core.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 4.13 (2026-12-24 : empreinte d'un scan) ; 4.12 (2026-12-24 : programmes à télécharger, I26) ; 4.11 (2026-12-19 : nom du maillage du mailleur, I25) ; 4.10 (2026-12-19 : fichier modèle SimulHub, I25) ; 4.9 (2026-12-17 : page d'une étape, I24) ; 4.8 (2026-12-17 : fichiers conservés d'un outil, I23) ; 4.7 (2026-12-17 : fichier local de surcharge, I22) ; 4.6 (2026-12-16 : libellés traduits, I21) ; 4.5 (2026-12-16 : outil interne « vue3d ») ; avant : 4.4
================================================================================

ROLE DU MODULE
--------------
Tests du cœur métier. Chaque test construit sa propre arborescence dans un
dossier temporaire fourni par pytest (`tmp_path`) : aucun test ne dépend du
disque de la machine, d'un dossier de simulation réel, ni de l'ordre
d'exécution des autres tests.

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. Le modèle positionnel (I3) : niveau 1 = projet, niveau 2 = étude. C'est la
   décision structurante du projet ; si elle casse, tout l'affichage est faux.
2. L'ordre des règles de classement (I5). Une règle large placée avant une
   règle fine la masque SANS aucun message d'erreur : les tests
   `test_le_starter_est_reconnu_avant_le_moteur` et
   `test_l_ordre_des_regles_est_significatif` sont là uniquement pour ça.
3. L'absorption des sous-dossiers dans l'étude (I4), et le fait qu'une étude
   vide reste visible.
4. (VERSION 3) Le rattachement des fichiers aux phases du pipeline (I8) : un
   fichier peut relever de PLUSIEURS phases, et un fichier sans phase reste
   visible dans « Autres fichiers ». Les références croisées cassées du .ini
   (phase vers branche inconnue, étape vers phase inconnue) doivent échouer au
   CHARGEMENT, pas se traduire par une ligne manquante à l'écran.

Les tests de regroupement en variantes ont disparu avec la notion elle-même.

LANCEMENT
---------
    Lancer_tests.bat
ou, depuis le dossier du projet :
    WPy64-313130\\python\\python.exe -m pytest -v
================================================================================
"""

from __future__ import annotations

import os

import pytest

from coeur import hub_core  # I20 : accès au drapeau _ANTISLASH_REFUSE, forcé par monkeypatch

from pathlib import Path

from coeur.hub_core import (
    ENTREE_FICHIER,
    ENTREE_GROUPE,
    ETAPE_NON_CLASSE,
    PHASE_AUTRES,
    Fichier,
    constituer_unites,
    Configuration,
    ErreurConfiguration,
    charger_configuration,
    chemin_fichier_local,
    classer,
    empreinte_scan,
    scanner,
    toutes_les_etudes,
    variables_de_chemin,
)

# Configuration minimale utilisée par la plupart des tests. Volontairement
# réduite : elle contient juste ce qu'il faut pour exercer le classement, la
# notion de « départ » et le piège de l'ordre des règles.
INI_MINIMAL = """
[general]
profondeur_etude = 3
dossiers_ignores = temp
prefixe_ignore = _

[racines]
r1 = {racine}

[nouvelle_etude]
sous_dossiers = geometrie, calcul

[branche:tronc]
libelle = Modélisation
tronc = oui
ordre = 0

[branche:calculix]
libelle = CalculiX
tronc = non
ordre = 10

[branche:radioss]
libelle = OpenRADIOSS
tronc = non
ordre = 20

[phase:p_depart]
libelle = Géométrie
branche = tronc
ordre = 10

[phase:p_modele]
libelle = Modèle
branche = tronc
ordre = 20

[phase:p_ccx]
libelle = Calcul CalculiX
branche = calculix
ordre = 10

[phase:p_conversion]
libelle = Conversion INP2RAD
branche = radioss
ordre = 10

[phase:p_edition]
libelle = Édition des .rad
branche = radioss
ordre = 20
iteratif = oui

[phase:p_calcul]
libelle = Calcul RADIOSS
branche = radioss
ordre = 30

[etape:geometrie]
libelle = Géométrie
motif = (?P<base>.+)\\.(stp|step|stl)
ordre = 5
depart = oui
sortie_de = p_depart
entree_de = p_modele
outil_defaut = systeme

[etape:modele]
libelle = Modèle
motif = (?P<base>.+)\\.pmx
ordre = 10
depart = non
sortie_de = p_modele
entree_de = p_ccx
outil_defaut = systeme

[etape:starter]
libelle = Starter
motif = (?P<base>.+)_0000\\.rad
ordre = 30
depart = non
sortie_de = p_conversion
entree_de = p_edition
outil_defaut = systeme

[etape:moteur]
libelle = Moteur
motif = (?P<base>.+)_(?P<index>\\d{{4}})\\.rad
ordre = 35
depart = non
sortie_de = p_conversion
entree_de = p_edition
outil_defaut = systeme

[etape:vtk]
libelle = VTK
motif = (?P<base>.+)\\.vtk
ordre = 60
depart = non
sortie_de = p_calcul
outil_defaut = systeme
"""


# =============================================================================
# Utilitaires de construction d'arborescence
# =============================================================================

def ecrire_ini(tmp_path, racine, contenu=INI_MINIMAL):
    """Écrit un .ini pointant sur `racine` et retourne son chemin.

    Le .ini est volontairement placé HORS de la racine scannée, pour qu'il
    n'apparaisse jamais comme un fichier d'étude.
    """
    chemin = tmp_path / "config.ini"
    chemin.write_text(contenu.format(racine=racine), encoding="utf-8")
    return chemin


def config_pour(tmp_path, racine, contenu=INI_MINIMAL) -> Configuration:
    """Raccourci : écrit le .ini et retourne la Configuration chargée."""
    return charger_configuration(ecrire_ini(tmp_path, racine, contenu))


def creer_fichiers(dossier, *noms):
    """Crée des fichiers vides, en créant les dossiers parents au besoin.

    Un nom peut contenir un sous-chemin (« calcul/essai_0000.rad »).
    """
    for nom in noms:
        chemin = dossier / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text("", encoding="utf-8")


def etude_nommee(projets, nom):
    """Retrouve une étude par son nom dans la liste des projets, ou None."""
    for etude in toutes_les_etudes(projets):
        if etude.nom == nom:
            return etude
    return None


# =============================================================================
# Classement d'un fichier isolé
# =============================================================================

def test_classement_par_extension(tmp_path):
    """Un fichier reconnu reçoit son étape et son nom de base."""
    config = config_pour(tmp_path, tmp_path / "simu")
    etape, base, index = classer("boitier.stp", config.etapes)
    assert etape == "geometrie"
    assert base == "boitier"
    assert index is None


def test_le_starter_est_reconnu_avant_le_moteur(tmp_path):
    """Piège principal du projet (I5) : _0000.rad est un starter, pas un moteur.

    La règle « moteur » (_\\d{4}.rad) correspond AUSSI à _0000.rad. Seul l'ordre
    (30 avant 35) fait que le starter gagne. Si ce test casse, c'est que
    quelqu'un a modifié un champ `ordre` dans le .ini.
    """
    config = config_pour(tmp_path, tmp_path / "simu")
    assert classer("essai_0000.rad", config.etapes)[0] == "starter"
    assert classer("essai_0001.rad", config.etapes)[0] == "moteur"


def test_l_ordre_des_regles_est_significatif(tmp_path):
    """Cas limite : une règle large placée avant une règle fine la masque.

    On inverse volontairement les priorités (starter en 40, moteur en 35). Le
    starter doit alors être classé comme moteur. Ce test documente le piège au
    lieu de le laisser se découvrir en usage réel.
    """
    ini_inverse = INI_MINIMAL.replace(
        "motif = (?P<base>.+)_0000\\.rad\nordre = 30",
        "motif = (?P<base>.+)_0000\\.rad\nordre = 40",
    )
    config = config_pour(tmp_path, tmp_path / "simu", ini_inverse)
    assert classer("essai_0000.rad", config.etapes)[0] == "moteur"


def test_fichier_inconnu_va_dans_non_classe(tmp_path):
    """I6 : aucun fichier n'est perdu, même sans règle correspondante."""
    config = config_pour(tmp_path, tmp_path / "simu")
    etape, base, _ = classer("notes_perso.xyz", config.etapes)
    assert etape == ETAPE_NON_CLASSE
    assert base == "notes_perso"


def test_casse_ignoree(tmp_path):
    """Windows ne distingue pas la casse : .RAD doit être classé comme .rad."""
    config = config_pour(tmp_path, tmp_path / "simu")
    assert classer("ESSAI_0000.RAD", config.etapes)[0] == "starter"


# =============================================================================
# Modèle positionnel : projets et études
# =============================================================================

def test_niveau_1_est_un_projet_niveau_2_une_etude(tmp_path):
    """I3 : la position décide, et rien d'autre."""
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "chute_1m", "essai.pmx")
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    assert [p.nom for p in projets] == ["boitier"]
    assert [e.nom for e in projets[0].etudes] == ["chute_1m"]


def test_etude_vide_reste_visible(tmp_path):
    """Cas limite, et raison d'être du modèle positionnel.

    Une étude qu'on vient de créer ne contient rien. Avec l'ancien système
    d'ancres elle n'existait pas ; maintenant elle doit apparaître avec zéro
    fichier, sinon l'utilisateur ne voit pas le dossier qu'il vient de créer.
    """
    racine = tmp_path / "simu"
    (racine / "boitier" / "chute_1m").mkdir(parents=True)
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    etude = etude_nommee(projets, "chute_1m")
    assert etude is not None
    assert etude.nombre_fichiers == 0


def test_sous_dossiers_absorbes_dans_l_etude(tmp_path):
    """I4 : tout ce qui est sous une étude lui appartient, à toute profondeur.

    C'est le changement qui a motivé la refonte : les résultats rangés dans
    resultats\\ doivent rester dans l'étude, et non former une étude à part.
    """
    racine = tmp_path / "simu"
    creer_fichiers(
        racine / "boitier" / "chute_1m",
        "geometrie/boitier.stp",
        "calcul/essai_0000.rad",
        "calcul/essai_0001.rad",
        "resultats/essaiA001.vtk",
    )
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    assert len(toutes_les_etudes(projets)) == 1
    etude = projets[0].etudes[0]
    assert etude.nombre_fichiers == 4


def test_sous_chemin_conserve_pour_l_affichage(tmp_path):
    """Deux fichiers de même nom dans deux sous-dossiers restent distinguables.

    Sans `sous_chemin`, l'absorption des sous-dossiers rendrait ces deux
    fichiers identiques à l'écran.
    """
    racine = tmp_path / "simu"
    creer_fichiers(
        racine / "boitier" / "chute_1m",
        "run_a/essai_0000.rad",
        "run_b/essai_0000.rad",
    )
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    fichiers = projets[0].etudes[0].tous_fichiers()
    assert sorted(f.nom_affiche for f in fichiers) == [
        "run_a/essai_0000.rad",
        "run_b/essai_0000.rad",
    ]


def test_fichiers_du_projet_n_appartiennent_a_aucune_etude(tmp_path):
    """I4 : une géométrie partagée posée dans le projet reste au projet."""
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier", "boitier.stp")
    creer_fichiers(racine / "boitier" / "chute_1m", "essai.pmx")
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    assert projets[0].nombre_fichiers == 1
    assert projets[0].etudes[0].nombre_fichiers == 1


def test_fichier_pose_dans_la_racine_est_signale(tmp_path):
    """Cas limite : un fichier au niveau 0 n'a aucun propriétaire possible.

    On ne lui en invente pas un : il est signalé au journal, pour rester
    visible au lieu de disparaître.
    """
    racine = tmp_path / "simu"
    racine.mkdir(parents=True)
    creer_fichiers(racine, "egare.pmx")
    config = config_pour(tmp_path, racine)

    projets, journal = scanner(config)
    assert projets == []
    assert any("hors projet" in ligne for ligne in journal)


def test_profondeur_etude_zero_ne_descend_pas(tmp_path):
    """Réglage de repli : profondeur_etude = 0 reproduit l'ancien comportement.

    Utile si l'absorption des sous-dossiers se révélait gênante : on revient en
    arrière par le .ini, sans toucher au code.
    """
    racine = tmp_path / "simu"
    creer_fichiers(
        racine / "boitier" / "chute_1m",
        "essai.pmx",
        "calcul/essai_0000.rad",
    )
    ini = INI_MINIMAL.replace("profondeur_etude = 3", "profondeur_etude = 0")
    config = config_pour(tmp_path, racine, ini)

    projets, journal = scanner(config)
    assert projets[0].etudes[0].nombre_fichiers == 1
    assert any("Profondeur maximale" in ligne for ligne in journal)


# =============================================================================
# Exclusions
# =============================================================================

def test_prefixe_ignore_exclut_projets_et_etudes(tmp_path):
    """Le préfixe « _ » est le seul moyen de ranger sans créer d'étude."""
    racine = tmp_path / "simu"
    creer_fichiers(racine / "_archive" / "vieux", "essai.pmx")
    creer_fichiers(racine / "boitier" / "_brouillon", "essai.pmx")
    creer_fichiers(racine / "boitier" / "chute_1m", "essai.pmx")
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    assert [p.nom for p in projets] == ["boitier"]
    assert [e.nom for e in projets[0].etudes] == ["chute_1m"]


def test_dossier_ignore_par_son_nom(tmp_path):
    """Un dossier listé dans dossiers_ignores n'est pas parcouru."""
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "chute_1m", "essai.pmx", "temp/scratch.pmx")
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    assert projets[0].etudes[0].nombre_fichiers == 1


# =============================================================================
# Phases du pipeline (version 3)
# =============================================================================

def test_entrees_et_sorties_separees(tmp_path):
    """I8 : une phase montre ce qu'on lui donne ET ce qu'elle rend.

    C'est la distinction introduite en 3.3. Une simple liste par phase ne
    permettait pas de savoir si un fichier était attendu ou déjà produit.
    """
    racine = tmp_path / "simu"
    creer_fichiers(
        racine / "boitier" / "chute_1m",
        "geometrie/boitier.stp",
        "modele/chute_1m.pmx",
    )
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    par_phase = projets[0].etudes[0].contenu_par_phase(config)
    # La géométrie est la sortie de la phase « départ »...
    assert [f.nom for f in par_phase["p_depart"].sorties] == ["boitier.stp"]
    # ...et l'entrée de la phase « modèle », qui produit le .pmx.
    assert [f.nom for f in par_phase["p_modele"].entrees] == ["boitier.stp"]
    assert [f.nom for f in par_phase["p_modele"].sorties] == ["chute_1m.pmx"]


def test_un_fichier_est_sortie_puis_entree(tmp_path):
    """Cas normal du pipeline, pas une anomalie.

    Un _0000.rad est produit par la conversion et consommé par l'édition. Il
    doit apparaître aux deux endroits, à des titres différents.
    """
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "chute_1m", "calcul/essai_0000.rad")
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    par_phase = projets[0].etudes[0].contenu_par_phase(config)
    assert [f.nom for f in par_phase["p_conversion"].sorties] == ["essai_0000.rad"]
    assert [f.nom for f in par_phase["p_edition"].entrees] == ["essai_0000.rad"]
    assert par_phase["p_conversion"].entrees == []


def test_fichier_sans_phase_va_dans_autres(tmp_path):
    """I8 : rien ne disparaît, même sans phase déclarée."""
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "chute_1m", "notes_perso.xyz")
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    par_phase = projets[0].etudes[0].contenu_par_phase(config)
    assert [f.nom for f in par_phase[PHASE_AUTRES].entrees] == ["notes_perso.xyz"]


def test_branches_coexistent_dans_une_meme_etude(tmp_path):
    """Décision structurante de la version 3 : on ne choisit pas un parcours."""
    racine = tmp_path / "simu"
    creer_fichiers(
        racine / "boitier" / "chute_1m",
        "modele/chute_1m.pmx",
        "calcul/essai_0000.rad",
    )
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    par_phase = projets[0].etudes[0].contenu_par_phase(config)
    assert par_phase["p_modele"].sorties      # tronc
    assert par_phase["p_ccx"].entrees         # branche CalculiX
    assert par_phase["p_conversion"].sorties  # branche OpenRADIOSS


def test_aval_d_une_phase_de_branche_reste_dans_sa_branche(tmp_path):
    """Les branches ne se rejoignent jamais.

    Refaire l'édition des .rad invalide la suite d'OpenRADIOSS, jamais le
    calcul CalculiX qui repose sur le même modèle mais pas sur les .rad.
    """
    config = config_pour(tmp_path, tmp_path / "simu")
    aval = config.phases_en_aval("p_edition")
    assert aval == ["p_calcul"]
    assert "p_ccx" not in aval


def test_aval_d_une_phase_du_tronc_couvre_toutes_les_branches(tmp_path):
    """Cas limite symétrique : refaire le modèle invalide TOUT ce qui suit."""
    config = config_pour(tmp_path, tmp_path / "simu")
    aval = set(config.phases_en_aval("p_modele"))
    assert {"p_ccx", "p_conversion", "p_edition", "p_calcul"} <= aval
    assert "p_depart" not in aval  # en amont, pas en aval


def test_phase_vers_branche_inconnue_refusee(tmp_path):
    """Mieux vaut échouer au démarrage qu'afficher un pipeline amputé."""
    ini = INI_MINIMAL.replace("branche = calculix\nordre = 10", "branche = fantome\nordre = 10")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_etape_vers_phase_inconnue_refusee(tmp_path):
    """Une faute de frappe ne doit pas faire disparaître un fichier."""
    ini = INI_MINIMAL.replace("entree_de = p_ccx", "entree_de = p_cxx")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_sortie_masquee_conserve_le_lien(tmp_path):
    """Le moteur produit les animations, mais ne les affiche pas.

    Sans le masquage, la phase du moteur listerait plusieurs centaines de
    fichiers ; sans le lien, on perdrait l'information qui servira à comparer
    la date d'une sortie et celle de son entrée.
    """
    ini = INI_MINIMAL.replace(
        "sortie_de = p_calcul",
        "sortie_de = p_calcul\nmasquer_en_sortie = oui\nentree_de = p_edition",
    )
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "chute_1m", "resultats/essai.vtk")
    config = config_pour(tmp_path, racine, ini)

    projets, _ = scanner(config)
    par_phase = projets[0].etudes[0].contenu_par_phase(config)
    # Masqué chez le producteur...
    assert par_phase.get("p_calcul") is None or par_phase["p_calcul"].sorties == []
    # ...mais toujours visible chez le consommateur, et le lien est déclaré.
    assert [f.nom for f in par_phase["p_edition"].entrees] == ["essai.vtk"]
    assert "p_calcul" in config.etape("vtk").sorties


def test_masquage_sans_sortie_refuse(tmp_path):
    """Cas limite : masquer une sortie qui n'est pas déclarée n'a aucun sens."""
    ini = INI_MINIMAL.replace(
        "sortie_de = p_calcul",
        "entree_de = p_calcul\nmasquer_en_sortie = oui",
    )
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_deux_troncs_refuses(tmp_path):
    """Cas limite : deux branches marquées « tronc = oui » rendraient l'aval ambigu."""
    ini = INI_MINIMAL.replace(
        "libelle = CalculiX\ntronc = non",
        "libelle = CalculiX\ntronc = oui",
    )
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_dossier_etat_doit_etre_ignore_du_scan(tmp_path):
    """Garde-fou : sans le préfixe, les fichiers d'état deviendraient visibles."""
    ini = INI_MINIMAL.replace("prefixe_ignore = _", "prefixe_ignore = _\n\n[etat]\ndossier = simulhub")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


# =============================================================================
# Fichiers de départ
# =============================================================================

def test_etude_sans_geometrie_est_signalee(tmp_path):
    """La règle « une étude commence par une géométrie » devient une alerte.

    Elle ne fait plus disparaître l'étude : elle permet de la marquer comme
    incomplète dans l'interface. Le coût d'une erreur est ainsi visible au lieu
    d'être silencieux.
    """
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "avec_geo", "boitier.stp")
    creer_fichiers(racine / "boitier" / "sans_geo", "essai_0000.rad")
    config = config_pour(tmp_path, racine)

    projets, _ = scanner(config)
    assert etude_nommee(projets, "avec_geo").a_fichier_depart(config) is True
    assert etude_nommee(projets, "sans_geo").a_fichier_depart(config) is False


def test_etudes_triees_par_date_decroissante(tmp_path):
    """La liste doit présenter le travail en cours en premier."""
    import os
    import time

    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "ancienne", "essai.pmx")
    creer_fichiers(racine / "boitier" / "recente", "essai.pmx")

    ancien = time.time() - 86400
    os.utime(racine / "boitier" / "ancienne" / "essai.pmx", (ancien, ancien))

    config = config_pour(tmp_path, racine)
    projets, _ = scanner(config)
    assert [e.nom for e in toutes_les_etudes(projets)] == ["recente", "ancienne"]


# =============================================================================
# Configuration
# =============================================================================

def test_racine_absente_signalee_sans_planter(tmp_path):
    """I10 : un disque débranché ne doit pas arrêter le scan."""
    config = config_pour(tmp_path, tmp_path / "disque_absent")
    projets, journal = scanner(config)
    assert projets == []
    assert any("Racine introuvable" in ligne for ligne in journal)


def test_regex_invalide_refusee_au_chargement(tmp_path):
    """Mieux vaut échouer au démarrage qu'au milieu d'un scan."""
    ini = INI_MINIMAL.replace("motif = (?P<base>.+)\\.pmx", "motif = (?P<base>.+")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_outil_inconnu_refuse_au_chargement(tmp_path):
    """Une étape ne doit pas référencer un outil qui n'existe pas."""
    ini = INI_MINIMAL.replace(
        "entree_de = p_ccx\noutil_defaut = systeme",
        "entree_de = p_ccx\noutil_defaut = fantome",
    )
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_ini_absent_leve_une_erreur_claire(tmp_path):
    """Cas limite le plus courant au premier lancement."""
    with pytest.raises(ErreurConfiguration):
        charger_configuration(tmp_path / "inexistant.ini")


def test_seuil_de_repli_par_defaut(tmp_path):
    """Sans section [interface], l'interface doit quand même avoir un seuil."""
    config = config_pour(tmp_path, tmp_path / "simu")
    assert config.seuil_repli == 8


def test_seuil_de_repli_lu_depuis_le_ini(tmp_path):
    """Cas limite : seuil 0 replie tout, y compris un fichier unique."""
    ini = INI_MINIMAL.replace("[racines]", "[interface]\nseuil_repli = 0\n\n[racines]")
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.seuil_repli == 0


# =============================================================================
# Environnements d'exécution (version 3.2)
# =============================================================================
#
# INI_MINIMAL est un gabarit passé à str.format : les accolades destinées à
# SimulHub doivent donc être DOUBLEES ici, sans quoi format les consomme.

BLOC_ENV = """[environnement:radioss]
RACINE = {{outils}}\\OpenRADIOSS
RAD_CFG_PATH = {{RACINE}}\\hm_cfg_files
PATH = {{RACINE}}\\exec

[outil:radioss]
libelle = Starter
environnement = radioss
commande = "{{RACINE}}\\exec\\starter.exe" "{{fichier}}"

[racines]"""

INI_ENV = INI_MINIMAL.replace("[racines]", BLOC_ENV)

# Variante ou la phase p_calcul lance reellement un outil. Separee d'INI_ENV
# pour ne pas donner un bouton « Lancer » a toutes les autres épreuves.
INI_OUTIL = INI_ENV.replace(
    "[phase:p_calcul]\nlibelle = Calcul RADIOSS",
    "[phase:p_calcul]\noutil = radioss\nlibelle = Calcul RADIOSS",
)


def test_variable_reutilise_une_variable_declaree_plus_haut(tmp_path):
    """Evite de répéter le chemin d'installation à chaque ligne."""
    config = config_pour(tmp_path, tmp_path / "simu", INI_ENV)
    env = config.environnement("radioss")
    assert env.variables["RAD_CFG_PATH"].endswith("OpenRADIOSS\\hm_cfg_files")


def test_path_ne_devient_pas_une_variable(tmp_path):
    """La clé PATH est traitée à part : elle sera ajoutée, pas substituée."""
    env = config_pour(tmp_path, tmp_path / "simu", INI_ENV).environnement("radioss")
    assert "PATH" not in env.variables
    assert len(env.chemins) == 1


def test_lien_outil_vers_environnement(tmp_path):
    config = config_pour(tmp_path, tmp_path / "simu", INI_ENV)
    assert config.environnement_de(config.outils["radioss"]).identifiant == "radioss"
    # « systeme » est un identifiant réservé, pas une section [outil:...] :
    # il n'a donc pas d'environnement, comme un outil qui n'en déclare pas.
    assert config.environnement_de(None) is None


def test_reference_en_avant_refusee(tmp_path):
    """Cas limite : l'ordre des lignes compte, mais l'erreur n'est PAS silencieuse.

    Sans ce contrôle, RAD_CFG_PATH vaudrait littéralement le texte
    « {RACINE}/hm_cfg_files » et le starter se plaindrait seulement de fichiers
    de configuration introuvables, ce qui est très long à diagnostiquer.
    """
    ini = INI_ENV.replace(
        "RACINE = {{outils}}\\OpenRADIOSS\nRAD_CFG_PATH = {{RACINE}}\\hm_cfg_files",
        "RAD_CFG_PATH = {{RACINE}}\\hm_cfg_files\nRACINE = {{outils}}\\OpenRADIOSS",
    )
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_outil_vers_environnement_inconnu_refuse(tmp_path):
    """Même logique que pour les phases : échouer au démarrage, pas au lancement."""
    ini = INI_ENV.replace("environnement = radioss", "environnement = fantome")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_option_ecrasement_lue(tmp_path):
    """L'outil declare comment recevoir une confirmation d'ecrasement.

    Sans ce champ, l'interface demandait confirmation, l'utilisateur acceptait,
    et l'outil refusait quand meme faute d'avoir eu connaissance de la reponse.
    """
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\noption_ecrasement = --ecraser",
    )
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.outils["radioss"].option_ecrasement == "--ecraser"


def test_option_ecrasement_absente_par_defaut(tmp_path):
    """Cas limite : un outil qui n'en declare pas ne recoit jamais d'argument."""
    config = config_pour(tmp_path, tmp_path / "simu", INI_ENV)
    assert config.outils["radioss"].option_ecrasement == ""


def test_outil_parallelisable(tmp_path):
    """Le parallelisme est declare par OUTIL depuis la version 4.0 (I15).

    Il etait sur la phase jusqu'en 3.x. Il a demenage parce qu'il decrit le
    comportement de l'outil : deux outils interchangeables pour une meme phase
    n'ont aucune raison d'avoir la meme reponse.
    """
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\nparallelisable = oui",
    )
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.outils["radioss"].parallelisable is True


def test_outil_non_parallelisable_par_defaut(tmp_path):
    """Cas limite : le defaut est le comportement PRUDENT.

    Un outil qui ecrirait des fichiers temporaires dans son dossier de travail
    verrait deux exemplaires simultanes se marcher dessus. Mieux vaut un
    lancement lent qu'un resultat corrompu.
    """
    config = config_pour(tmp_path, tmp_path / "simu", INI_ENV)
    assert config.outils["radioss"].parallelisable is False


# =============================================================================
# Version 4.0 — clés déplacées de la phase vers l'outil (I15)
# =============================================================================

def test_cle_deplacee_sur_une_phase_est_refusee(tmp_path):
    """Un .ini de version 3 doit ECHOUER, pas etre a moitie compris.

    C'est le point le plus important de la migration. Si `redirection` etait
    simplement ignoree sur une phase, anim_to_vtk ecrirait son VTK sur une
    sortie standard que plus personne ne redirige : le lancement reussirait,
    le code de retour serait 0, et aucun fichier n'apparaitrait. Panne
    silencieuse, exactement ce que ce projet elimine partout.
    """
    for ancienne in ("redirection = .vtk", "sous_dossier_sortie = resultats",
                     "parallelisable = oui"):
        ini = INI_MINIMAL.replace(
            "[phase:p_calcul]\nlibelle = Calcul RADIOSS",
            f"[phase:p_calcul]\n{ancienne}\nlibelle = Calcul RADIOSS",
        )
        with pytest.raises(ErreurConfiguration) as erreur:
            config_pour(tmp_path, tmp_path / "simu", ini)
        # Le message doit DIRE OU DEPLACER la cle, sinon il ne sert a rien.
        assert "outil" in str(erreur.value)


def test_modes_entree_et_sortie_lus(tmp_path):
    """Les deux axes du comportement d'un outil viennent du .ini (I15)."""
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\nentree = groupe\nsortie = flux\n"
        "extension_sortie = .vtk",
    )
    outil = config_pour(tmp_path, tmp_path / "simu", ini).outils["radioss"]
    assert outil.entree == "groupe"
    assert outil.sortie == "flux"
    assert outil.extension_sortie == ".vtk"


def test_modes_par_defaut(tmp_path):
    """Un outil qui ne declare rien se comporte comme avant la version 4.0."""
    outil = config_pour(tmp_path, tmp_path / "simu", INI_ENV).outils["radioss"]
    assert outil.entree == "fichier"
    assert outil.sortie == "fichier"
    assert outil.extension_sortie == ""


def test_sortie_nommee_sans_extension_refusee(tmp_path):
    """SimulHub ne peut pas nommer un fichier dont il ignore l'extension."""
    ini = INI_ENV.replace("environnement = radioss",
                          "environnement = radioss\nsortie = flux")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_extension_inutile_refusee(tmp_path):
    """Cas limite : un reglage qui ne sera jamais lu doit etre signale.

    Avec sortie = fichier, l'outil nomme son fichier lui-meme. Accepter une
    extension laisserait croire qu'on a regle quelque chose.
    """
    ini = INI_ENV.replace("environnement = radioss",
                          "environnement = radioss\nextension_sortie = .vtk")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_sortie_argument_sans_variable_refusee(tmp_path):
    """Le chemin calcule doit parvenir a l'outil, sinon il ecrit n'importe ou."""
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\nsortie = argument\nextension_sortie = .vtkhdf",
    )
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_mode_inconnu_refuse(tmp_path):
    """Une faute de frappe ne doit pas retomber en silence sur le defaut."""
    ini = INI_ENV.replace("environnement = radioss",
                          "environnement = radioss\nentree = serie")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_codes_retour_lus(tmp_path):
    """Les enveloppes du projet publient leurs codes : on les traduit."""
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\ncodes_retour =\n"
        "    2 = Dossier introuvable\n    20 = Convertisseur absent",
    )
    outil = config_pour(tmp_path, tmp_path / "simu", ini).outils["radioss"]
    assert outil.message_du_code(20) == "Convertisseur absent"
    # Cas limite : un code non declare ne doit pas inventer d'explication.
    assert outil.message_du_code(7) == ""


def test_code_retour_zero_refuse(tmp_path):
    """Cas limite : 0 est le succes. Lui donner un message ferait afficher une
    erreur sur un lancement reussi."""
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\ncodes_retour =\n    0 = Tout va bien",
    )
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_outils_interchangeables(tmp_path):
    """Une phase peut proposer plusieurs outils ; « outil » reste le defaut."""
    ini = INI_OUTIL.replace(
        "[outil:radioss]",
        "[outil:secours]\nlibelle = Secours\ncommande = b.exe \"{{fichier}}\"\n\n"
        "[outil:radioss]",
    ).replace("outil = radioss\nlibelle = Calcul RADIOSS",
              "outil = radioss\noutils = radioss, secours\nlibelle = Calcul RADIOSS")
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    phase = config.phase("p_calcul")
    assert phase.outils == ("radioss", "secours")
    # Le defaut s'applique sans preference.
    assert config.outil_choisi(phase).identifiant == "radioss"
    # La preference s'applique quand elle designe un outil propose.
    assert config.outil_choisi(phase, "secours").identifiant == "secours"


def test_preference_perimee_retombe_sur_le_defaut(tmp_path):
    """Cas limite : SEUL endroit du projet ou un reglage faux est ignore.

    Une preference designant un outil retire du .ini est un reglage de
    confort perime. Refuser de demarrer pour cela serait disproportionne ;
    le .ini, lui, continue d'echouer bruyamment s'il est incoherent.
    """
    config = config_pour(tmp_path, tmp_path / "simu", INI_OUTIL)
    phase = config.phase("p_calcul")
    assert config.outil_choisi(phase, "outil_disparu").identifiant == "radioss"


def test_phase_vers_outil_inconnu_refusee(tmp_path):
    """Mieux vaut echouer au demarrage qu'afficher un bouton sans effet."""
    ini = INI_OUTIL.replace("outil = radioss", "outil = radioss\noutils = radioss, fantome")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


# =============================================================================
# Version 4.0 — découpage des entrées en exécutions (I15, I16)
# =============================================================================
#
# CE QUE CES TESTS PROTEGENT
# L'ordre des fichiers d'une unite definit l'ordre des PAS DE TEMPS du fichier
# produit par le convertisseur VTKHDF. Un tri lexicographique donnerait une
# animation valide, lisible dans ParaView, et fausse : aucun message, aucun
# code de retour non nul, rien qui alerte. C'est le mode de defaillance le plus
# couteux de tout le pipeline, d'ou le nombre de cas ci-dessous.

def _anim(dossier: Path, nom: str, base: str, index: str | None) -> Fichier:
    """Fabrique un Fichier d'animation sans toucher au disque (I11)."""
    return Fichier(
        chemin=dossier / nom,
        etape="animation",
        base=base,
        index=index,
        taille=0,
        horodatage=0.0,
    )


def test_mode_fichier_donne_une_unite_par_fichier(tmp_path):
    """Comportement historique : le starter, le moteur, anim_to_vtk legacy."""
    entrees = [_anim(tmp_path, f"essaiA00{i}", "essai", f"00{i}") for i in (1, 2, 3)]
    unites = constituer_unites(entrees, ENTREE_FICHIER)
    assert len(unites) == 3
    assert [u.principal.nom for u in unites] == ["essaiA001", "essaiA002", "essaiA003"]


def test_mode_groupe_reunit_la_serie(tmp_path):
    """Une seule execution pour toute la serie : c'est le convertisseur VTKHDF."""
    entrees = [_anim(tmp_path, f"essaiA00{i}", "essai", f"00{i}") for i in (1, 2, 3)]
    unites = constituer_unites(entrees, ENTREE_GROUPE)
    assert len(unites) == 1
    assert len(unites[0].fichiers) == 3
    assert unites[0].base == "essai"


def test_le_tri_est_numerique_et_non_lexicographique(tmp_path):
    """CAS LIMITE CENTRAL (I16) : A1000 vient APRES A002, pas avant.

    Un tri sur le texte donnerait « A001, A0010, A002 » et l'animation
    produite serait dans le desordre, sans le moindre message d'erreur.
    """
    entrees = [
        _anim(tmp_path, "essaiA1000", "essai", "1000"),
        _anim(tmp_path, "essaiA002", "essai", "002"),
        _anim(tmp_path, "essaiA010", "essai", "010"),
        _anim(tmp_path, "essaiA001", "essai", "001"),
    ]
    unite = constituer_unites(entrees, ENTREE_GROUPE)[0]
    assert [f.nom for f in unite.fichiers] == [
        "essaiA001", "essaiA002", "essaiA010", "essaiA1000"
    ]


def test_deux_series_ne_sont_pas_fondues(tmp_path):
    """Deux calculs dans une meme etude donnent deux unites, pas une melangee."""
    entrees = [
        _anim(tmp_path, "essaiA001", "essai", "001"),
        _anim(tmp_path, "autreA001", "autre", "001"),
        _anim(tmp_path, "essaiA002", "essai", "002"),
    ]
    unites = constituer_unites(entrees, ENTREE_GROUPE)
    assert len(unites) == 2
    assert {u.base for u in unites} == {"essai", "autre"}


def test_meme_base_dans_deux_dossiers_reste_separee(tmp_path):
    """CAS LIMITE : la cle de groupe est (dossier, base), pas la base seule.

    Deux calculs ranges dans deux sous-dossiers portent souvent le meme nom.
    Les fondre melangerait deux calculs dans une seule animation.
    """
    (tmp_path / "run1").mkdir()
    (tmp_path / "run2").mkdir()
    entrees = [
        _anim(tmp_path / "run1", "essaiA001", "essai", "001"),
        _anim(tmp_path / "run2", "essaiA001", "essai", "001"),
    ]
    assert len(constituer_unites(entrees, ENTREE_GROUPE)) == 2


def test_fichier_sans_index_reste_present(tmp_path):
    """I6 : rien ne disparait. Un fichier sans numero passe en tete, pas a la
    poubelle."""
    entrees = [
        _anim(tmp_path, "essaiA002", "essai", "002"),
        _anim(tmp_path, "essai_note", "essai", None),
    ]
    unite = constituer_unites(entrees, ENTREE_GROUPE)[0]
    assert len(unite.fichiers) == 2
    assert unite.fichiers[0].nom == "essai_note"


def test_index_non_numerique_ne_fait_pas_planter(tmp_path):
    """CAS LIMITE : un motif du .ini peut capturer autre chose qu'un nombre.

    Le decoupage doit rester tolerant (esprit de I10) plutot que d'interrompre
    tout l'affichage d'une etude.
    """
    entrees = [
        _anim(tmp_path, "essaiA002", "essai", "002"),
        _anim(tmp_path, "essaiAxyz", "essai", "xyz"),
    ]
    unite = constituer_unites(entrees, ENTREE_GROUPE)[0]
    assert len(unite.fichiers) == 2


def test_aucune_entree_donne_aucune_unite(tmp_path):
    """Cas limite : une phase sans entree ne doit rien lancer du tout."""
    assert constituer_unites([], ENTREE_GROUPE) == []
    assert constituer_unites([], ENTREE_FICHIER) == []


def test_mode_inconnu_leve_une_erreur(tmp_path):
    """Le .ini est valide au chargement : ceci ne peut venir que du code."""
    with pytest.raises(ValueError):
        constituer_unites([], "serie")


def test_libelle_d_unite_annonce_le_volume(tmp_path):
    """L'interface doit dire « 240 fichiers », pas le nom du premier."""
    seul = constituer_unites(
        [_anim(tmp_path, "essaiA001", "essai", "001")], ENTREE_FICHIER
    )[0]
    assert seul.libelle == "essaiA001"
    groupe = constituer_unites(
        [_anim(tmp_path, f"essaiA00{i}", "essai", f"00{i}") for i in (1, 2)],
        ENTREE_GROUPE,
    )[0]
    assert "2 fichiers" in groupe.libelle


# =============================================================================
# Portabilité de la lettre de disque (I17)
# =============================================================================
#
# CE QUE CES TESTS PROTEGENT
# SimulHub vit sur un disque amovible dont la lettre change d'une machine à
# l'autre. Une racine introuvable n'est PAS une erreur bloquante (I10) : sans
# ces tests, une régression se traduirait par un arbre de projets vide et
# aucun message, ce qui est le pire mode de défaillance possible.

# .ini minimal pour ces tests : on n'exerce ici que la lecture des chemins,
# pas le classement. Le marqueur de substitution est <<RACINE>> et non
# {racine}, parce que ces .ini contiennent justement des accolades destinées
# à SimulHub, que str.format tenterait d'interpréter.
INI_CHEMINS = """
[general]
profondeur_etude = 3
prefixe_ignore = _
dossier_outils = <<OUTILS>>

[racines]
r1 = <<RACINE>>

; Une étape au moins est obligatoire : sans elle, le chargement échoue avant
; d'avoir rien à dire sur les chemins.
[etape:modele]
libelle = Modele
motif = (?P<base>.+)\\.pmx
ordre = 10
"""


def ini_chemins(tmp_path, racine, outils="outils", nom="hub_config.ini"):
    """Écrit un .ini réduit aux sections de chemins et retourne son chemin."""
    chemin = tmp_path / nom
    chemin.write_text(
        INI_CHEMINS.replace("<<RACINE>>", racine).replace("<<OUTILS>>", outils),
        encoding="utf-8",
    )
    return chemin


def test_les_variables_de_chemin_viennent_du_fichier_ini(tmp_path):
    """I17. Les trois variables sortent du chemin RÉEL du .ini, jamais d'un
    réglage : c'est ce qui les rend justes quelle que soit la lettre du jour."""
    chemin = tmp_path / "hub_config.ini"
    variables = variables_de_chemin(chemin)

    assert variables["simulhub"] == str(tmp_path)
    # Comparé à Path.drive plutôt qu'à « E: » écrit en dur : le test doit
    # valoir sur la machine de développement comme sur Windows.
    assert variables["disque"] == chemin.drive
    # Pas d'antislash final : c'est ce qui oblige à l'écrire dans le .ini.
    assert not variables["disque"].endswith(("\\", "/"))


def test_une_racine_relative_est_resolue_depuis_le_ini(tmp_path):
    """Une installation déplacée d'un bloc doit continuer à trouver ses études
    sans qu'aucune lettre de disque n'apparaisse dans le fichier."""
    (tmp_path / "etudes" / "boitier" / "chute_1m").mkdir(parents=True)
    config = charger_configuration(ini_chemins(tmp_path, "etudes"))

    assert config.racines == [tmp_path / "etudes"]
    projets = scanner(config)[0]
    assert [e.nom for p in projets for e in p.etudes] == ["chute_1m"]


def test_une_racine_utilise_la_variable_simulhub(tmp_path):
    """Même chose, écrit explicitement plutôt qu'en relatif."""
    (tmp_path / "etudes").mkdir()
    config = charger_configuration(ini_chemins(tmp_path, "{simulhub}" + os.sep + "etudes"))

    assert config.racines == [tmp_path / "etudes"]


def test_le_texte_brut_des_racines_est_conserve(tmp_path):
    """I17, et c'est LE test à ne pas supprimer.

    La boîte de réglages affiche `racines_brutes` et réécrit ce qu'elle
    affiche. Si le cœur ne rendait que le chemin résolu, le premier
    enregistrement remplacerait « {simulhub}\\etudes » par le chemin du jour et
    la portabilité serait perdue en silence, sur une machine où tout marche.
    """
    (tmp_path / "etudes").mkdir()
    brut = "{simulhub}" + os.sep + "etudes"
    config = charger_configuration(ini_chemins(tmp_path, brut))

    assert config.racines_brutes == [brut]
    assert config.racines == [tmp_path / "etudes"]
    assert str(config.racines[0]) != config.racines_brutes[0]


def test_le_dossier_des_outils_accepte_les_variables(tmp_path):
    """{simulhub} vaut aussi pour dossier_outils, qui sert de base à {outils}."""
    config = charger_configuration(
        ini_chemins(tmp_path, "etudes", outils="{simulhub}" + os.sep + "portables")
    )
    assert config.dossier_outils == tmp_path / "portables"


def test_un_lecteur_sans_racine_est_refuse(tmp_path):
    """CAS LIMITE, et le piège principal de {disque}.

    Sous Windows, « E:Documents » désigne le dossier COURANT du lecteur E: et
    non sa racine. Le chemin obtenu dépendrait donc de l'endroit d'où le
    programme a été lancé : faux de façon non reproductible. On échoue au
    démarrage, avec un message qui donne l'écriture correcte.
    """
    with pytest.raises(ErreurConfiguration) as erreur:
        charger_configuration(ini_chemins(tmp_path, "E:Documents\\Simulations"))
    message = str(erreur.value)
    assert "racine" in message.lower()
    assert "{disque}" in message


def test_un_antislash_est_refuse_hors_windows(tmp_path, monkeypatch):
    """I20 (VERSION 4.4). CAS LIMITE de la version serveur.

    Sous Linux, « {disque}\\Documents\\Simulations » devient un dossier
    relatif au nom absurde, introuvable : l'arbre resterait vide sans erreur
    (I10). On échoue au chargement, avec l'écriture attendue. Le drapeau est
    forcé pour que le test vaille aussi quand la suite tourne sous Windows.
    """
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", True)
    with pytest.raises(ErreurConfiguration) as erreur:
        charger_configuration(
            ini_chemins(tmp_path, "{disque}\\Documents\\Simulations")
        )
    message = str(erreur.value)
    assert "antislash" in message
    assert "/etudes" in message


def test_un_antislash_reste_permis_sous_windows(tmp_path, monkeypatch):
    """I20, contrepartie : le .ini de bureau ne doit pas changer d'un octet.

    Drapeau forcé à faux (comportement Windows) : la même valeur se charge.
    Sur la machine de test Linux, la racine n'existe évidemment pas, ce qui
    n'est pas une erreur de chargement (I10).
    """
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", False)
    config = charger_configuration(ini_chemins(tmp_path, "etudes\\calculs"))
    assert config.racines_brutes == ["etudes\\calculs"]


def test_le_refus_de_l_antislash_suit_le_systeme():
    """I20 : le drapeau par défaut vient de os.name, une fois pour toutes."""
    assert hub_core._ANTISLASH_REFUSE is (os.name != "nt")


def test_une_racine_posix_absolue_est_acceptee(tmp_path, monkeypatch):
    """I20 : l'écriture attendue sur le serveur se charge et se scanne."""
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", True)
    racine = tmp_path / "etudes"
    (racine / "boitier" / "chute_1m").mkdir(parents=True)
    config = charger_configuration(ini_chemins(tmp_path, racine.as_posix()))
    assert config.racines == [Path(racine.as_posix())]


def test_une_variable_inconnue_dans_une_racine_est_refusee(tmp_path):
    """Une faute de frappe sur {disque} doit se voir au démarrage.

    Sans ce refus, la racine contiendrait littéralement « {disqe}\\... », ne
    serait pas trouvée, et l'arbre s'afficherait vide sans autre explication
    qu'une ligne dans le journal du scan.
    """
    with pytest.raises(ErreurConfiguration) as erreur:
        charger_configuration(ini_chemins(tmp_path, "{disqe}" + os.sep + "etudes"))
    assert "{disqe}" in str(erreur.value)


def test_les_variables_de_chemin_valent_dans_un_environnement(tmp_path):
    """I14 + I17 : l'environnement OpenRADIOSS ne doit plus contenir de lettre
    de disque, ni dans ses variables ni dans son PATH."""
    contenu = INI_CHEMINS.replace("<<RACINE>>", "etudes").replace("<<OUTILS>>", "outils")
    contenu += """
[environnement:openradioss]
OPENRADIOSS_PATH = {outils}<<SEP>>OpenRADIOSS
RAD_CFG_PATH = {OPENRADIOSS_PATH}<<SEP>>hm_cfg_files
PATH = {OPENRADIOSS_PATH}<<SEP>>exec
""".replace("<<SEP>>", os.sep)
    chemin = tmp_path / "hub_config.ini"
    chemin.write_text(contenu, encoding="utf-8")

    environnement = charger_configuration(chemin).environnements["openradioss"]
    attendu = tmp_path / "outils" / "OpenRADIOSS"
    assert environnement.variables["OPENRADIOSS_PATH"] == str(attendu)
    assert environnement.variables["RAD_CFG_PATH"] == str(attendu / "hm_cfg_files")
    assert environnement.chemins == (str(attendu / "exec"),)


# =============================================================================
# VERSION 4.2 — branche principale de la carte (I18) et phases en amont
# =============================================================================

def test_branche_principale_sans_cle_premiere_hors_tronc(tmp_path):
    """Sans « principale » dans le .ini : la première branche après le tronc."""
    config = config_pour(tmp_path, tmp_path / "simu")
    assert config.branche_principale().identifiant == "calculix"


def test_branche_principale_lue_dans_le_ini(tmp_path):
    ini = INI_MINIMAL.replace("libelle = OpenRADIOSS\ntronc = non",
                              "libelle = OpenRADIOSS\ntronc = non\nprincipale = oui")
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.branche_principale().identifiant == "radioss"
    assert config.branche("radioss").principale
    assert not config.branche("calculix").principale


def test_branche_principale_preference_l_emporte(tmp_path):
    ini = INI_MINIMAL.replace("libelle = OpenRADIOSS\ntronc = non",
                              "libelle = OpenRADIOSS\ntronc = non\nprincipale = oui")
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.branche_principale("calculix").identifiant == "calculix"


def test_branche_principale_preference_perimee_ou_tronc_ignoree(tmp_path):
    """Cas limites : une branche retirée du .ini, ou le tronc, ne peuvent pas
    devenir la branche principale ; repli silencieux (I18, comme I15)."""
    config = config_pour(tmp_path, tmp_path / "simu")
    assert config.branche_principale("disparue").identifiant == "calculix"
    assert config.branche_principale("tronc").identifiant == "calculix"


def test_deux_branches_principales_refusees(tmp_path):
    ini = INI_MINIMAL.replace("libelle = OpenRADIOSS\ntronc = non",
                              "libelle = OpenRADIOSS\ntronc = non\nprincipale = oui")
    ini = ini.replace("libelle = CalculiX\ntronc = non",
                      "libelle = CalculiX\ntronc = non\nprincipale = oui")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_tronc_principal_refuse(tmp_path):
    ini = INI_MINIMAL.replace("libelle = Modélisation\ntronc = oui",
                              "libelle = Modélisation\ntronc = oui\nprincipale = oui")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_amont_d_une_phase_de_branche(tmp_path):
    """Le début de sa branche et tout le tronc, jamais une autre branche."""
    config = config_pour(tmp_path, tmp_path / "simu")
    assert config.phases_en_amont("p_calcul") == ["p_depart", "p_modele",
                                                  "p_conversion", "p_edition"]
    assert "p_ccx" not in config.phases_en_amont("p_calcul")


def test_amont_de_la_premiere_phase_vide(tmp_path):
    """Cas limite : la première phase du tronc n'a pas d'amont ; une phase
    inconnue non plus."""
    config = config_pour(tmp_path, tmp_path / "simu")
    assert config.phases_en_amont("p_depart") == []
    assert config.phases_en_amont("fantome") == []


# =============================================================================
# VERSION 4.3 — outil interne (I19)
# =============================================================================

def test_outil_interne_lu(tmp_path):
    ini = INI_MINIMAL + "\n[outil:essai]\nlibelle = Essai\ncommande = essai.exe\ninterne = courbes\n"
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.outils["essai"].interne == "courbes"


def test_outil_externe_par_defaut(tmp_path):
    config = config_pour(tmp_path, tmp_path / "simu")
    assert all(outil.interne == "" for outil in config.outils.values())


def test_outil_interne_vue3d_lu(tmp_path):
    """VERSION 4.5 : la vue 3D est un outil interne connu."""
    ini = INI_MINIMAL + "\n[outil:essai]\nlibelle = Essai\ncommande = essai.exe\ninterne = vue3d\n"
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.outils["essai"].interne == "vue3d"


def test_outil_interne_vue3d_casse_refusee(tmp_path):
    """Cas limite : « Vue3D » n'est pas « vue3d » ; refusé, pas deviné."""
    ini = INI_MINIMAL + "\n[outil:essai]\nlibelle = Essai\ncommande = essai.exe\ninterne = Vue3D\n"
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


def test_outil_interne_inconnu_refuse(tmp_path):
    """Cas limite : une faute de frappe ne doit pas retomber en silence sur un
    lancement de la commande."""
    ini = INI_MINIMAL + "\n[outil:essai]\nlibelle = Essai\ncommande = essai.exe\ninterne = courbe\n"
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)


# =============================================================================
# VERSION 4.6 — libellés traduits (I21)
# =============================================================================

INI_LANGUES = INI_MINIMAL.replace(
    "[phase:p_depart]\nlibelle = Géométrie\n",
    "[phase:p_depart]\nlibelle = Géométrie\nlibelle_en = Geometry\n",
).replace(
    "[branche:tronc]\nlibelle = Modélisation\n",
    "[branche:tronc]\nlibelle = Modélisation\nlibelle_en = Modelling\nlibelle_de =\n",
)


def test_libelle_dans_la_langue_demandee(tmp_path):
    chemin = ecrire_ini(tmp_path, tmp_path / "simu", INI_LANGUES)
    anglais = charger_configuration(chemin, langue="en")
    assert anglais.libelle_phase("p_depart") == "Geometry"
    assert anglais.branche("tronc").libelle == "Modelling"
    # Une section sans libelle_en garde son libellé français.
    assert anglais.libelle_phase("p_modele") == "Modèle"
    # Le français ne lit que « libelle ».
    assert charger_configuration(chemin, langue="fr").libelle_phase("p_depart") == "Géométrie"


def test_libelle_traduit_ne_change_pas_les_identifiants(tmp_path):
    """LG4 : seul l'affichage change ; les études référencent les identifiants."""
    chemin = ecrire_ini(tmp_path, tmp_path / "simu", INI_LANGUES)
    fr = charger_configuration(chemin, langue="fr")
    en = charger_configuration(chemin, langue="en")
    assert [p.identifiant for p in fr.phases] == [p.identifiant for p in en.phases]
    assert [b.identifiant for b in fr.branches] == [b.identifiant for b in en.branches]


def test_libelle_traduit_vide_ou_langue_absente(tmp_path):
    """Cas limite : « libelle_de = » vide, ou une langue sans aucune clé,
    retombent sur le français sans erreur."""
    chemin = ecrire_ini(tmp_path, tmp_path / "simu", INI_LANGUES)
    assert charger_configuration(chemin, langue="de").branche("tronc").libelle == "Modélisation"
    assert charger_configuration(chemin, langue="it").libelle_phase("p_depart") == "Géométrie"


def test_langue_par_defaut_celle_en_service(tmp_path):
    from coeur import hub_langue
    chemin = ecrire_ini(tmp_path, tmp_path / "simu", INI_LANGUES)
    assert charger_configuration(chemin).libelle_phase("p_depart") == "Géométrie"
    hub_langue.installer(hub_langue.Catalogue("en"))
    try:
        assert charger_configuration(chemin).libelle_phase("p_depart") == "Geometry"
    finally:
        hub_langue.installer(hub_langue.Catalogue())


def test_codes_retour_traduits(tmp_path):
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\ncodes_retour =\n    20 = Convertisseur absent\n"
        "codes_retour_en =\n    20 = Converter missing",
    )
    chemin = ecrire_ini(tmp_path, tmp_path / "simu", ini)
    assert charger_configuration(chemin, langue="en").outils["radioss"].message_du_code(20) \
        == "Converter missing"
    assert charger_configuration(chemin, langue="fr").outils["radioss"].message_du_code(20) \
        == "Convertisseur absent"


def test_codes_retour_traduits_valides_comme_les_autres(tmp_path):
    """Cas limite : la table anglaise est contrôlée comme la française (pas de code 0)."""
    ini = INI_ENV.replace(
        "environnement = radioss",
        "environnement = radioss\ncodes_retour_en =\n    0 = All good",
    )
    chemin = ecrire_ini(tmp_path, tmp_path / "simu", ini)
    with pytest.raises(ErreurConfiguration):
        charger_configuration(chemin, langue="en")


# =============================================================================
# I22 — fichier local de surcharge (VERSION 4.7)
# =============================================================================

def _ini_avec_local(tmp_path, racine, local: str | None):
    """.ini livré qui déclare hub_config_local.ini, plus ce local s'il est donné."""
    contenu = INI_MINIMAL.replace(
        "prefixe_ignore = _\n", "prefixe_ignore = _\nfichier_local = local.ini\n", 1)
    chemin = ecrire_ini(tmp_path, racine, contenu)
    if local is not None:
        (tmp_path / "local.ini").write_text(local, encoding="utf-8")
    return chemin


def test_local_absent_n_est_pas_une_erreur(tmp_path):
    racine = tmp_path / "etudes"
    config = charger_configuration(_ini_avec_local(tmp_path, racine, None))
    assert config.chemin_local == tmp_path / "local.ini"
    assert config.racines == [racine]
    assert config.avertissements == []


def test_sans_fichier_local_declare_rien_ne_change(tmp_path):
    config = config_pour(tmp_path, tmp_path / "etudes")
    assert config.chemin_local is None


def test_local_remplace_une_cle_du_livre(tmp_path):
    config = charger_configuration(_ini_avec_local(
        tmp_path, tmp_path / "etudes", "[general]\nprofondeur_etude = 1\n"))
    assert config.profondeur_etude == 1
    # Les autres clés de la section restent celles du livré.
    assert config.prefixe_ignore == "_"


def test_racines_du_local_remplacent_toutes_les_racines(tmp_path):
    autre = tmp_path / "autre"
    config = charger_configuration(_ini_avec_local(
        tmp_path, tmp_path / "etudes",
        f"[racines]\nr7 = {autre.as_posix()}\n"))
    assert config.racines == [autre]


def test_racines_vides_dans_le_local_retirent_les_racines_livrees(tmp_path):
    # Cas limite : l'utilisateur a retiré toutes les racines.
    config = charger_configuration(_ini_avec_local(
        tmp_path, tmp_path / "etudes", "[racines]\n"))
    assert config.racines == []


def test_section_inconnue_du_local_ignoree_et_signalee(tmp_path):
    config = charger_configuration(_ini_avec_local(
        tmp_path, tmp_path / "etudes",
        "[outil:disparu]\ncommande = x\n[general]\nfichier_local = autre.ini\n"))
    assert "outil:disparu" not in config.outils
    assert len(config.avertissements) == 2
    assert any("outil:disparu" in a for a in config.avertissements)
    # d) fichier_local n'est lu que dans le livré.
    assert config.chemin_local == tmp_path / "local.ini"


def test_valeur_invalide_du_local_refusee_au_chargement(tmp_path):
    with pytest.raises(ErreurConfiguration):
        charger_configuration(_ini_avec_local(
            tmp_path, tmp_path / "etudes", "[general]\nprofondeur_etude = beaucoup\n"))


def test_local_mal_forme_refuse(tmp_path):
    with pytest.raises(ErreurConfiguration):
        charger_configuration(_ini_avec_local(
            tmp_path, tmp_path / "etudes", "cle_sans_section = 1\n"))


@pytest.mark.parametrize("valeur", ["sous/local.ini", "..\\local.ini", ".."])
def test_fichier_local_doit_etre_un_simple_nom(tmp_path, valeur):
    with pytest.raises(ErreurConfiguration):
        chemin_fichier_local(tmp_path / "config.ini", valeur)


def test_fichier_local_vide_vaut_aucun(tmp_path):
    assert chemin_fichier_local(tmp_path / "config.ini", "  ") is None


# =============================================================================
# VERSION 4.8 — fichiers conservés d'un outil (I23)
# =============================================================================

def test_conserver_lu_et_range_en_barres_obliques(tmp_path):
    ini = (INI_MINIMAL + "\n[outil:essai]\nlibelle = Essai\ncommande = essai.exe\n"
           "conserver = settings.bin ; sous\\reglages.ini ; ./materials.lib ; settings.bin\n")
    config = config_pour(tmp_path, tmp_path / "simu", ini)
    assert config.outils["essai"].conserver == ["settings.bin", "sous/reglages.ini",
                                                 "materials.lib"]


def test_conserver_absent_donne_liste_vide(tmp_path):
    config = config_pour(tmp_path, tmp_path / "simu")
    assert all(outil.conserver == [] for outil in config.outils.values())


@pytest.mark.parametrize("valeur", ["../dehors.txt", "C:\\Windows\\a.ini", "/etc/passwd",
                                    "{{outils}}\\a.bin", "a/../../b"])
def test_conserver_hors_du_dossier_refuse(tmp_path, valeur):
    """Cas limite (I23) : une entrée qui sortirait du dossier de l'outil
    permettrait de copier n'importe quel fichier du poste."""
    ini = (INI_MINIMAL + "\n[outil:essai]\nlibelle = Essai\ncommande = essai.exe\n"
           f"conserver = {valeur}\n")
    with pytest.raises(ErreurConfiguration):
        config_pour(tmp_path, tmp_path / "simu", ini)



# =============================================================================
# VERSION 4.9 — page d'une étape (I24)
# =============================================================================

INI_PAGES = INI_MINIMAL.replace(
    "sortie_de = p_conversion\nentree_de = p_edition\noutil_defaut = systeme\n\n[etape:moteur]",
    "sortie_de = p_conversion\nentree_de = p_edition\noutil_defaut = systeme\npage = Modele\n\n[etape:moteur]",
).replace("sortie_de = p_calcul\noutil_defaut = systeme", "sortie_de = p_calcul\noutil_defaut = systeme\npage = vue3d")


def test_page_d_une_etape_lue_et_fichiers_proposes(tmp_path):
    """I24 : page lue (casse ignorée), fichiers d'une étude triés par page."""
    assert INI_PAGES != INI_MINIMAL
    racine = tmp_path / "simu"
    creer_fichiers(racine / "p" / "e", "b/essai_0000.rad", "a/essai_0000.rad", "essai_0001.rad",
                   "res.vtk", "modele.pmx")
    config = config_pour(tmp_path, racine, INI_PAGES)
    assert config.etape("starter").page == "modele"
    assert config.etape("moteur").page == ""
    etude = etude_nommee(scanner(config)[0], "e")
    assert [f.sous_chemin + "/" + f.nom for f in etude.fichiers_pour_page(config, "modele")] == [
        "a/essai_0000.rad", "b/essai_0000.rad"]
    assert [f.nom for f in etude.fichiers_pour_page(config, "vue3d")] == ["res.vtk"]
    assert etude.fichiers_pour_page(config, "courbes") == []
    assert etude.fichiers_pour_page(config, "") == []          # cas limite : aucune page


def test_page_inconnue_refusee_au_chargement(tmp_path):
    """Cas limite (I24) : une faute de frappe ne cache pas des fichiers en silence."""
    ini = INI_PAGES.replace("page = vue3d", "page = resultat")
    with pytest.raises(ErreurConfiguration, match="page"):
        config_pour(tmp_path, tmp_path / "simu", ini)


# =============================================================================
# I25 (VERSION 4.12) : fichier modèle SimulHub
# =============================================================================

def test_modele_simulhub_valeurs_par_defaut(tmp_path):
    """Sans section [modele_simulhub] : .shm, geometrie -> modele."""
    config = config_pour(tmp_path, tmp_path)
    assert (config.modele_extension, config.modele_dossier_cao, config.modele_dossier) == (
        ".shm", "geometrie", "modele")
    etude = tmp_path / "Etude 1"
    assert hub_core.chemin_modele_simulhub(config, etude / "geometrie" / "bride.step") == (
        etude / "modele" / "bride.shm")
    # Casse du dossier ignorée (Windows).
    assert hub_core.chemin_modele_simulhub(config, etude / "Geometrie" / "b.STP") == (
        etude / "modele" / "b.shm")
    # Cas limite : CAO rangée ailleurs -> à côté d'elle, rien n'est créé.
    assert hub_core.chemin_modele_simulhub(config, tmp_path / "cao" / "b.igs") == tmp_path / "cao" / "b.shm"
    assert not (etude / "modele").exists()


def test_modele_simulhub_section_lue_et_verifiee(tmp_path):
    """Extension et dossiers lus ; dossier vide = à côté de la CAO ; extension invalide refusée."""
    config = config_pour(tmp_path, tmp_path, INI_MINIMAL + """
[modele_simulhub]
extension = .SimMod
dossier_cao = cao
dossier_modele =
""")
    assert config.modele_extension == ".simmod"
    assert hub_core.chemin_modele_simulhub(config, tmp_path / "cao" / "x.step") == tmp_path / "cao" / "x.simmod"
    for mauvaise in ("shm", ".s h", "."):
        with pytest.raises(ErreurConfiguration):
            config_pour(tmp_path, tmp_path, INI_MINIMAL + f"""
[modele_simulhub]
extension = {mauvaise}
""")


def test_nom_du_maillage_du_mailleur(tmp_path):
    """I25 (4.13) : {base}.inp à côté du fichier modèle ; nom sans {base}, sans .inp
    ou avec un dossier refusé (cas limites)."""
    config = config_pour(tmp_path, tmp_path)
    assert hub_core.chemin_maillage_simulhub(config, tmp_path / "modele" / "bride.shm") == (
        tmp_path / "modele" / "bride.inp")
    config = config_pour(tmp_path, tmp_path, INI_MINIMAL + "\n[modele_simulhub]\nnom_maillage = {{base}}_gmsh.inp\n")  # .ini passé par format()
    assert hub_core.chemin_maillage_simulhub(config, Path("m/b.shm")) == Path("m/b_gmsh.inp")
    for mauvais in ("maillage.inp", "{{base}}.rad", "sous/{{base}}.inp"):
        with pytest.raises(ErreurConfiguration):
            config_pour(tmp_path, tmp_path, INI_MINIMAL + f"\n[modele_simulhub]\nnom_maillage = {mauvais}\n")


def test_programme_a_telecharger(tmp_path):
    """I26 : section lue, dossier sans la casse ; valeur absente ou douteuse refusée."""
    assert config_pour(tmp_path, tmp_path).telechargements == {}
    section = "\n[telechargement:OpenRADIOSS]\n"
    config = config_pour(tmp_path, tmp_path, INI_MINIMAL + section + "depot = A-b/C.d\nfichier = x_win64.zip\n")
    assert config.telechargements["openradioss"] == hub_core.Telechargement(
        "OpenRADIOSS", "A-b/C.d", "x_win64.zip")
    for mauvais in ("depot = A/b", "fichier = x.zip", "depot = A\nfichier = x.zip",
                    "depot = A/..\nfichier = x.zip", "depot = A/b/c\nfichier = x.zip",
                    "depot = A/b\nfichier = ../x.zip"):
        with pytest.raises(ErreurConfiguration):
            config_pour(tmp_path, tmp_path, INI_MINIMAL + section + mauvais + "\n")


# =============================================================================
# Empreinte d'un scan (version 4.15, G38 de hub_gui)
# =============================================================================

def test_empreinte_ignore_tailles_et_dates(tmp_path):
    """Un listing qui grossit pendant un calcul ne change pas l'empreinte."""
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "chute_1m", "essai_0000.rad")
    config = config_pour(tmp_path, racine)
    avant = scanner(config)[0]
    (racine / "boitier" / "chute_1m" / "essai_0000.rad").write_bytes(b"x" * 9000)
    apres = scanner(config)[0]
    assert avant != apres
    assert empreinte_scan(avant) == empreinte_scan(apres)


def test_empreinte_change_avec_le_contenu(tmp_path):
    """Fichier, étude vide (cas limite, I3) et projet comptent chacun."""
    racine = tmp_path / "simu"
    creer_fichiers(racine / "boitier" / "chute_1m", "essai.pmx")
    config = config_pour(tmp_path, racine)
    vues = [empreinte_scan(scanner(config)[0])]
    creer_fichiers(racine / "boitier" / "chute_1m", "essai_0000.rad")
    vues.append(empreinte_scan(scanner(config)[0]))
    (racine / "boitier" / "chute_2m").mkdir()
    vues.append(empreinte_scan(scanner(config)[0]))
    (racine / "autre").mkdir()
    vues.append(empreinte_scan(scanner(config)[0]))
    assert len(set(vues)) == 4
    assert empreinte_scan([]) == frozenset()


def test_sortie_voisine(tmp_path):
    """I15, 4.16 : nom complet de l'entrée + extension ; rien pour les autres modes."""
    from coeur.hub_core import sortie_voisine
    base = "environnement = radioss"
    ini = INI_ENV.replace(base, base + "\nsortie = voisin\nextension_sortie = .csv")
    outil = config_pour(tmp_path, tmp_path / "simu", ini).outils["radioss"]
    assert sortie_voisine(outil, Path("m/essai_v1.2T01")) == Path("m/essai_v1.2T01.csv")
    ordinaire = config_pour(tmp_path, tmp_path / "simu", INI_ENV).outils["radioss"]
    assert sortie_voisine(ordinaire, Path("m/aT01")) is None
    with pytest.raises(ErreurConfiguration):         # sans extension, le nom est inconnu
        config_pour(tmp_path, tmp_path / "simu", INI_ENV.replace(base, base + "\nsortie = voisin"))
