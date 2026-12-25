# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_reglages.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.9 (2026-12-25 : ordre des études) ; 1.8 (2026-12-24 : période du scan automatique) ; 1.7
================================================================================

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. R2 : l'édition du .ini est chirurgicale. Les commentaires sont la
   documentation de référence du pipeline ; les perdre serait bien pire que de
   perdre le réglage qu'on cherchait à changer. C'est le test à ne jamais
   supprimer.
2. R4 : une modification qui casserait la configuration ne doit PAS être
   enregistrée. Sans ce contrôle, une faute de frappe dans une boîte de
   dialogue empêcherait SimulHub de redémarrer.
3. R6 : un fichier de préférences abîmé ne fait pas échouer le démarrage.
4. (VERSION 1.2) R8 : la lecture rend le TEXTE du fichier, jamais une valeur
   interprétée. C'est ce qui permet à la boîte de réglages d'afficher
   « {disque}\\Documents » et de le réécrire tel quel. Afficher le chemin
   résolu figerait la lettre du disque du jour, sur une machine où tout
   fonctionne, et le problème n'apparaîtrait qu'en rebranchant le SSD
   ailleurs.
5. (VERSION 1.3) Les deux préférences du mode réduit de l'interface, dont le
   plafond de lignes de sortie : sa valeur 0 garde le sens « illimité » et ne
   doit pas être ramenée à la borne basse comme une valeur aberrante.
6. (VERSION 1.4) R9 : deux copies des préférences (fenêtre principale et
   assistant de courbes) ne s'effacent pas mutuellement leurs réglages.
7. (VERSION 1.5) Préférence « theme » : une valeur inconnue écrite à la main
   ne bloque rien (retour à « systeme »), et l'interface ne peut pas en
   enregistrer une.
================================================================================
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from coeur import hub_core
from coeur.hub_core import charger_configuration


@pytest.fixture(autouse=True)
def _ini_de_bureau(monkeypatch):
    """VERSION 1.7. Ces tests éditent des .ini écrits pour Windows (« D:\\
    Simulations », « {disque}\\... »). Le cœur 4.4 les refuse sous Linux
    (I20) ; on force ici son comportement Windows, puisque l'objet de ces tests
    est l'édition du fichier (R2, R8), pas la résolution des chemins."""
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", False)
from coeur.hub_reglages import (
    DEFAUTS,
    ErreurReglages,
    definir_valeur_ini,
    definir_valeurs_ini,
    lire_preferences,
    lire_valeurs_ini,
    sauvegarder_ini,
)

INI = """; =============================================================
; Fichier commenté à la main : ces lignes doivent survivre.
; =============================================================

[general]
; Profondeur explorée sous une étude.
profondeur_etude = 3
prefixe_ignore = _

[interface]
seuil_repli = 8

[racines]
r1 = D:\\Simulations

[etape:modele]
libelle = Modèle
motif = (?P<base>.+)\\.pmx
ordre = 10
depart = non
outil_defaut = tableur

; Commentaire qui décrit l'outil ci-dessous.
[outil:tableur]
libelle = Tableur
commande = "C:\\Office\\EXCEL.EXE" "{fichier}"
"""


@pytest.fixture
def ini(tmp_path):
    chemin = tmp_path / "hub_config.ini"
    chemin.write_text(INI, encoding="utf-8")
    return chemin


# =============================================================================
# Édition du .ini — R2, la garantie la plus importante
# =============================================================================

def test_commentaires_et_mise_en_page_conserves(ini):
    """R2. Le .ini porte toute la documentation du pipeline : la réécrire avec
    configparser détruirait plus de trois cents lignes d'explications."""
    avant = ini.read_text(encoding="utf-8")
    definir_valeur_ini(ini, "interface", "seuil_repli", "20")
    apres = ini.read_text(encoding="utf-8")

    assert "seuil_repli = 20" in apres
    assert "; Fichier commenté à la main" in apres
    assert "; Profondeur explorée sous une étude." in apres
    assert "; Commentaire qui décrit l'outil ci-dessous." in apres
    # Une seule ligne a changé.
    differences = [
        (a, b) for a, b in zip(avant.splitlines(), apres.splitlines()) if a != b
    ]
    assert differences == [("seuil_repli = 8", "seuil_repli = 20")]


def test_valeur_avec_chemin_windows(ini):
    """Cas courant : changer le tableur préféré. Les antislashs et les
    accolades du gabarit ne doivent subir aucune interprétation."""
    nouvelle = '"D:\\LibreOffice\\program\\scalc.exe" "{fichier}"'
    definir_valeur_ini(ini, "outil:tableur", "commande", nouvelle)
    config = charger_configuration(ini)
    assert config.outils["tableur"].commande == nouvelle


def test_cle_absente_inseree_dans_sa_section(ini):
    """R5 : l'insertion se fait dans la bonne section, pas à la fin du fichier."""
    definir_valeur_ini(ini, "general", "dossier_outils", "outils")
    lignes = ini.read_text(encoding="utf-8").splitlines()
    position = lignes.index("dossier_outils = outils")
    assert lignes.index("[general]") < position < lignes.index("[interface]")


def test_section_absente_refusee(ini):
    """R5 : créer une section demanderait aussi d'écrire ses commentaires."""
    with pytest.raises(ErreurReglages):
        definir_valeur_ini(ini, "environnement:fantome", "A", "1")


def test_configuration_invalide_non_enregistree(ini):
    """R4. Sans ce contrôle, une faute de frappe dans une boîte de dialogue
    empêcherait SimulHub de redémarrer, sans moyen de revenir en arrière."""
    avant = ini.read_text(encoding="utf-8")
    with pytest.raises(ErreurReglages):
        # Un motif dont la parenthèse n'est pas fermée : regex invalide.
        definir_valeur_ini(ini, "etape:modele", "motif", "(?P<base>.+")
    assert ini.read_text(encoding="utf-8") == avant


def test_outil_inexistant_refuse(ini):
    """Autre forme d'invalidité : une référence croisée cassée."""
    avant = ini.read_text(encoding="utf-8")
    with pytest.raises(ErreurReglages):
        definir_valeur_ini(ini, "etape:modele", "outil_defaut", "fantome")
    assert ini.read_text(encoding="utf-8") == avant


def test_modifications_groupees(ini):
    """Une boîte de réglages change plusieurs valeurs : une seule écriture."""
    definir_valeurs_ini(ini, [
        ("general", "profondeur_etude", "5"),
        ("interface", "seuil_repli", "12"),
        ("racines", "r2", "E:\\Autres"),
    ])
    config = charger_configuration(ini)
    assert config.profondeur_etude == 5
    assert config.seuil_repli == 12
    assert len(config.racines) == 2


def test_groupe_invalide_ne_laisse_rien(ini):
    """Cas limite : la dernière modification casse tout. Aucune des
    précédentes ne doit être enregistrée."""
    avant = ini.read_text(encoding="utf-8")
    with pytest.raises(ErreurReglages):
        definir_valeurs_ini(ini, [
            ("interface", "seuil_repli", "12"),
            ("etape:modele", "motif", "(?P<base>.+"),
        ])
    assert ini.read_text(encoding="utf-8") == avant


def test_ligne_commentee_non_reactivee(ini):
    """Limite assumée : un réglage désactivé à la main le reste.

    Deviner si une ligne a été commentée exprès n'est pas du ressort d'une
    boîte de dialogue. La nouvelle valeur est insérée à côté.
    """
    texte = ini.read_text(encoding="utf-8").replace(
        "seuil_repli = 8", "; seuil_repli = 8"
    )
    ini.write_text(texte, encoding="utf-8")
    definir_valeur_ini(ini, "interface", "seuil_repli", "20")
    apres = ini.read_text(encoding="utf-8")
    assert "; seuil_repli = 8" in apres
    assert "seuil_repli = 20" in apres


def test_sauvegarde(ini):
    copie = sauvegarder_ini(ini)
    assert copie.read_text(encoding="utf-8") == INI


# =============================================================================
# Préférences
# =============================================================================

def test_valeurs_par_defaut_sans_fichier(ini):
    preferences = lire_preferences(ini)
    assert preferences.get("conversion_automatique") is False
    assert preferences.get("phases_repliees") == []


def test_enregistrement_puis_relecture(ini):
    preferences = lire_preferences(ini)
    preferences.definir("conversion_automatique", True)
    preferences.definir("phases_repliees", ["moteur", "starter"])
    preferences.enregistrer()

    relues = lire_preferences(ini)
    assert relues.get("conversion_automatique") is True
    assert relues.get("phases_repliees") == ["moteur", "starter"]


def test_preference_inconnue_refusee(ini):
    """Evite qu'une faute de frappe crée une préférence sans effet."""
    preferences = lire_preferences(ini)
    with pytest.raises(ErreurReglages):
        preferences.definir("conversion_automatiqe", True)
    with pytest.raises(ErreurReglages):
        preferences.get("inexistante")


def test_type_incorrect_refuse(ini):
    preferences = lire_preferences(ini)
    with pytest.raises(ErreurReglages):
        preferences.definir("conversion_automatique", "oui")


def test_fichier_abime_ne_bloque_pas_le_demarrage(ini):
    """R6 : les préférences ne doivent jamais empêcher SimulHub de s'ouvrir."""
    (ini.parent / "hub_preferences.json").write_text("{pas du json", encoding="utf-8")
    preferences = lire_preferences(ini)
    assert preferences.get("conversion_automatique") is False
    assert preferences.message


def test_valeur_du_mauvais_type_dans_le_fichier(ini):
    """Cas limite : fichier édité à la main avec une valeur aberrante."""
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "phases_repliees": "moteur"}), encoding="utf-8"
    )
    preferences = lire_preferences(ini)
    assert preferences.get("phases_repliees") == DEFAUTS["phases_repliees"]


def test_cles_inconnues_conservees(ini):
    """Une préférence écrite par une version plus récente n'est pas effacée."""
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "reglage_futur": 42}), encoding="utf-8"
    )
    preferences = lire_preferences(ini)
    preferences.enregistrer()
    relu = json.loads((ini.parent / "hub_preferences.json").read_text(encoding="utf-8"))
    assert relu["reglage_futur"] == 42


def test_nombre_de_conversions_paralleles(ini):
    preferences = lire_preferences(ini)
    assert preferences.get("conversions_paralleles") == 1
    preferences.definir("conversions_paralleles", 4)
    preferences.enregistrer()
    assert lire_preferences(ini).get("conversions_paralleles") == 4


def test_valeur_parallele_aberrante_bornee(ini):
    """Le fichier peut avoir ete edite a la main : 0 fil bloquerait tout, et
    mille fils satureraient le disque. Les bornes sont appliquees a la LECTURE."""
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "conversions_paralleles": 0}), encoding="utf-8")
    assert lire_preferences(ini).get("conversions_paralleles") == 1
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "conversions_paralleles": 9999}), encoding="utf-8")
    assert lire_preferences(ini).get("conversions_paralleles") == 32


def test_booleen_refuse_comme_nombre(ini):
    """bool est une sous-classe de int : sans controle, True passerait."""
    preferences = lire_preferences(ini)
    with pytest.raises(ErreurReglages):
        preferences.definir("conversions_paralleles", True)


# =============================================================================
# Version 1.4 — choix d'outil par phase
# =============================================================================

def test_outil_par_phase_absent_par_defaut(tmp_path):
    """Sans reglage, le .ini decide seul : c'est lui la reference."""
    preferences = lire_preferences(tmp_path / "hub_config.ini")
    assert preferences.get("outil_par_phase") == {}


def test_outil_par_phase_enregistre(tmp_path):
    """Le choix survit au redemarrage, sinon il faudrait le refaire a chaque
    session."""
    chemin = tmp_path / "hub_config.ini"
    preferences = lire_preferences(chemin)
    preferences.definir("outil_par_phase", {"conversion_animations": "anim_to_vtk"})
    preferences.enregistrer()
    relues = lire_preferences(chemin)
    assert relues.get("outil_par_phase")["conversion_animations"] == "anim_to_vtk"


def test_outil_par_phase_refuse_un_type_faux(tmp_path):
    """CAS LIMITE : une chaine au lieu d'un dictionnaire casserait la lecture
    du choix a chaque construction de bouton."""
    preferences = lire_preferences(tmp_path / "hub_config.ini")
    with pytest.raises(ErreurReglages):
        preferences.definir("outil_par_phase", "anim_to_vtk")


# =============================================================================
# Lecture du texte brut — R8
# =============================================================================

# .ini écrit avec des variables de chemin, comme il doit l'être sur une
# installation portable. Aucune lettre de disque n'y figure.
INI_PORTABLE = """[general]
profondeur_etude = 3
prefixe_ignore = _
dossier_outils = outils

[racines]
r1 = {disque}\\Documents\\Simulations
; Racine désactivée à la main : elle ne doit pas être relue.
; r2 = {simulhub}\\brouillons

[etape:modele]
libelle = Modele
motif = (?P<base>.+)\\.pmx
ordre = 10

[environnement:openradioss]
OPENRADIOSS_PATH = {outils}\\OpenRADIOSS
RAD_CFG_PATH = {OPENRADIOSS_PATH}\\hm_cfg_files
"""


@pytest.fixture
def ini_portable(tmp_path):
    chemin = tmp_path / "hub_config.ini"
    chemin.write_text(INI_PORTABLE, encoding="utf-8")
    return chemin


def test_lecture_rend_le_texte_non_substitue(ini_portable):
    """R8, et c'est LE test qui protège la portabilité.

    Le cœur rend « E:\\...\\outils\\OpenRADIOSS » pour OPENRADIOSS_PATH ; le
    fichier, lui, dit « {outils}\\OpenRADIOSS ». C'est cette seconde valeur que
    la boîte de réglages doit afficher, puisque c'est elle qu'elle réécrira.
    """
    brut = lire_valeurs_ini(ini_portable)
    resolu = charger_configuration(ini_portable)

    assert brut["racines"] == [("r1", "{disque}\\Documents\\Simulations")]
    assert dict(brut["environnement:openradioss"])["OPENRADIOSS_PATH"] == (
        "{outils}\\OpenRADIOSS"
    )
    # Et le cœur, lui, rend bien autre chose : les deux ne sont pas
    # interchangeables, ce qui est exactement la raison d'être de R8.
    variables = resolu.environnements["openradioss"].variables
    assert variables["OPENRADIOSS_PATH"] != "{outils}\\OpenRADIOSS"


def test_lecture_ignore_les_lignes_commentees(ini_portable):
    """Une racine désactivée à la main ne doit pas réapparaître à l'écran :
    elle serait réécrite active à l'enregistrement."""
    brut = lire_valeurs_ini(ini_portable)
    assert [cle for cle, _ in brut["racines"]] == ["r1"]


def test_lecture_conserve_l_ordre_du_fichier(ini_portable):
    """L'ordre des variables d'un environnement est significatif (I14) :
    l'interface doit les présenter dans l'ordre où elles sont déclarées."""
    cles = [cle for cle, _ in lire_valeurs_ini(ini_portable)["environnement:openradioss"]]
    assert cles == ["OPENRADIOSS_PATH", "RAD_CFG_PATH"]


def test_cle_repetee_rend_la_premiere(tmp_path):
    """CAS LIMITE : une clé écrite deux fois dans la même section.

    Cette situation ne peut PAS venir d'un .ini valide — configparser refuse
    les doublons, donc le chargement échouerait avant. Elle vient d'un fichier
    déjà abîmé, que la boîte de réglages doit pouvoir afficher pour qu'on le
    répare. La lecture rend alors la PREMIERE occurrence, qui est aussi celle
    que definir_valeurs_ini modifierait : ce qu'on voit est ce qu'on écrit.
    """
    chemin = tmp_path / "casse.ini"
    chemin.write_text("[interface]\nseuil_repli = 8\nseuil_repli = 99\n",
                      encoding="utf-8")
    assert lire_valeurs_ini(chemin)["interface"] == [("seuil_repli", "8")]


def test_aller_retour_lecture_ecriture_preserve_les_variables(ini_portable):
    """Le scénario réel de la boîte de réglages : ouvrir, ne rien changer,
    enregistrer. C'est ce parcours qui, avant R8 et G18, remplaçait
    « {disque}\\Documents » par la lettre du disque du jour."""
    brut = lire_valeurs_ini(ini_portable)
    modifications = [
        (section, cle, valeur)
        for section, paires in brut.items()
        for cle, valeur in paires
    ]
    definir_valeurs_ini(ini_portable, modifications)

    apres = lire_valeurs_ini(ini_portable)
    assert apres["racines"] == [("r1", "{disque}\\Documents\\Simulations")]
    assert dict(apres["environnement:openradioss"])["RAD_CFG_PATH"] == (
        "{OPENRADIOSS_PATH}\\hm_cfg_files"
    )


def test_fichier_illisible_signale(tmp_path):
    """R6 dans l'esprit : on ne rend jamais un dictionnaire vide en silence."""
    with pytest.raises(ErreurReglages):
        lire_valeurs_ini(tmp_path / "absent.ini")


# =============================================================================
# Version 1.3 — préférences du mode réduit (voir G19 à G21 dans hub_gui)
# =============================================================================

def test_plafond_de_lignes_par_defaut(ini):
    """Le plafond est actif sans réglage : c'est le comportement voulu, un
    calcul de plusieurs heures ne doit pas accumuler son listing en mémoire."""
    assert lire_preferences(ini).get("lignes_max_sortie") == 5000


def test_plafond_de_lignes_enregistre(ini):
    preferences = lire_preferences(ini)
    preferences.definir("lignes_max_sortie", 20000)
    preferences.enregistrer()
    assert lire_preferences(ini).get("lignes_max_sortie") == 20000


def test_plafond_zero_signifie_illimite(ini):
    """CAS LIMITE. 0 n'est pas une valeur aberrante : c'est le comportement
    d'avant la version 5.3 de l'interface, conservé pour les outils dont la
    sortie n'est écrite nulle part ailleurs. Le borner à 200 le retirerait."""
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "lignes_max_sortie": 0}), encoding="utf-8")
    assert lire_preferences(ini).get("lignes_max_sortie") == 0


def test_plafond_de_lignes_aberrant_borne(ini):
    """Le fichier peut avoir été édité à la main. Une valeur négative n'a pas
    de sens ; 50 lignes ne montreraient plus le contexte d'une erreur."""
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "lignes_max_sortie": 50}), encoding="utf-8")
    assert lire_preferences(ini).get("lignes_max_sortie") == 200
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "lignes_max_sortie": -10}), encoding="utf-8")
    assert lire_preferences(ini).get("lignes_max_sortie") == 0
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "lignes_max_sortie": 10_000_000}),
        encoding="utf-8")
    assert lire_preferences(ini).get("lignes_max_sortie") == 500000


def test_moniteur_au_dessus_par_defaut(ini):
    """Sans ce défaut, la fenêtre de suivi passerait derrière PrePoMax ou
    ParaView, ce qui lui retire son seul intérêt."""
    assert lire_preferences(ini).get("moniteur_au_dessus") is True


def test_moniteur_au_dessus_desactivable(ini):
    preferences = lire_preferences(ini)
    preferences.definir("moniteur_au_dessus", False)
    preferences.enregistrer()
    assert lire_preferences(ini).get("moniteur_au_dessus") is False


def test_panneaux_masques_declare_une_seule_fois():
    """La clé était présente DEUX FOIS dans DEFAUTS jusqu'à la version 1.6.
    Sans conséquence — même valeur — mais un doublon finit par diverger."""
    source = (Path(__file__).resolve().parents[1] / "coeur" / "hub_reglages.py").read_text(
        encoding="utf-8")
    debut = source.index("DEFAUTS = {")
    fin = source.index("\nclass ErreurReglages", debut)
    assert source[debut:fin].count('"panneaux_masques":') == 1


# =============================================================================
# Version 1.4 — fusion à l'enregistrement (R9) et méthode de dérivée
# =============================================================================

def test_deux_copies_ne_s_effacent_pas(ini):
    """R9, le scénario réel : l'assistant change la méthode de dérivée, puis la
    fenêtre principale, ouverte AVANT, enregistre un repli de phase."""
    principale = lire_preferences(ini)
    assistant = lire_preferences(ini)
    assistant.definir("courbes_methode_derivee", "centrees")
    assistant.enregistrer()
    principale.definir("phases_repliees", ["moteur"])
    principale.enregistrer()
    relues = lire_preferences(ini)
    assert relues.get("courbes_methode_derivee") == "centrees"
    assert relues.get("phases_repliees") == ["moteur"]


def test_la_copie_suit_le_fichier_apres_enregistrement(ini):
    """Après enregistrement, la copie en mémoire n'est plus périmée."""
    a = lire_preferences(ini)
    b = lire_preferences(ini)
    a.definir("conversions_paralleles", 3)
    a.enregistrer()
    b.definir("confirmer_fermeture", True)
    b.enregistrer()
    assert b.get("conversions_paralleles") == 3


def test_la_derniere_modification_d_une_meme_cle_l_emporte(ini):
    a = lire_preferences(ini)
    b = lire_preferences(ini)
    a.definir("conversions_paralleles", 3)
    a.enregistrer()
    b.definir("conversions_paralleles", 5)
    b.enregistrer()
    assert lire_preferences(ini).get("conversions_paralleles") == 5


def test_fichier_illisible_reecrit_depuis_la_memoire(ini):
    """Cas limite : le fichier est abîmé au moment d'enregistrer. On écrit la
    copie en mémoire, comme avant la version 1.7, au lieu d'échouer."""
    preferences = lire_preferences(ini)
    preferences.definir("confirmer_fermeture", True)
    (ini.parent / "hub_preferences.json").write_text("{abîmé", encoding="utf-8")
    preferences.enregistrer()
    assert lire_preferences(ini).get("confirmer_fermeture") is True


def test_methode_de_derivee_par_defaut_et_valeurs(ini):
    preferences = lire_preferences(ini)
    assert preferences.get("courbes_methode_derivee") == "milieux"
    with pytest.raises(ErreurReglages):
        preferences.definir("courbes_methode_derivee", "spline")


def test_methode_inconnue_dans_le_fichier_retombe_sur_le_defaut(ini):
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"format": 1, "courbes_methode_derivee": "spline"}), encoding="utf-8")
    assert lire_preferences(ini).get("courbes_methode_derivee") == "milieux"


# =============================================================================
# Version 1.5 — préférence « theme » (hub_reglages 1.8)
# =============================================================================

def test_theme_par_defaut_suit_windows(ini):
    assert lire_preferences(ini).get("theme") == "systeme"


def test_theme_enregistre(ini):
    preferences = lire_preferences(ini)
    preferences.definir("theme", "sombre")
    preferences.enregistrer()
    assert lire_preferences(ini).get("theme") == "sombre"


def test_theme_inconnu_dans_le_fichier_retombe_sur_systeme(ini):
    """Cas limite : fichier édité à la main avec une valeur inventée."""
    (ini.parent / "hub_preferences.json").write_text(
        json.dumps({"theme": "violet"}), encoding="utf-8")
    assert lire_preferences(ini).get("theme") == "systeme"


def test_theme_inconnu_refuse_a_l_ecriture(ini):
    with pytest.raises(ErreurReglages):
        lire_preferences(ini).definir("theme", "violet")


def test_branche_principale_vide_par_defaut(ini):
    """VERSION 1.6 (hub_reglages 1.9) : vide = celle du .ini (I18)."""
    assert lire_preferences(ini).get("branche_principale") == ""


def test_branche_principale_enregistree(ini):
    preferences = lire_preferences(ini)
    preferences.definir("branche_principale", "calculix")
    preferences.enregistrer()
    assert lire_preferences(ini).get("branche_principale") == "calculix"


# =============================================================================
# Version 1.8 — période du scan automatique (G38 de hub_gui)
# =============================================================================

@pytest.mark.parametrize("ecrit, lu", [(None, 15), (60, 60), (0, 0), (-3, 0),
                                       (1, 5), (999999, 3600)])
def test_periode_du_scan_automatique(ini, ecrit, lu):
    """0 désactive ; une valeur aberrante est ramenée dans la plage."""
    if ecrit is not None:
        (ini.parent / "hub_preferences.json").write_text(
            json.dumps({"format": 1, "scan_auto_secondes": ecrit}), encoding="utf-8")
    assert lire_preferences(ini).get("scan_auto_secondes") == lu


def test_tri_des_etudes(ini):
    """(1.16) Ordre retenu ; une valeur inconnue du fichier retombe sur le défaut."""
    preferences = lire_preferences(ini)
    assert preferences.get("tri_etudes") == "recent"
    with pytest.raises(ErreurReglages):
        preferences.definir("tri_etudes", "taille")
    preferences.definir("tri_etudes", "nom")
    preferences.enregistrer()
    assert lire_preferences(ini).get("tri_etudes") == "nom"
    preferences.chemin.write_text(json.dumps({"format": 1, "tri_etudes": "taille"}), encoding="utf-8")
    assert lire_preferences(ini).get("tri_etudes") == "recent"
