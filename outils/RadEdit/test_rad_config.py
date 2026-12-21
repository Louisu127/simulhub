"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_config.py
================================================================================

Chaque test écrit son propre `.ini` dans un dossier temporaire. Aucun ne lit le
`rad_config.ini` livré : ainsi une modification de ce dernier ne casse pas les
tests, et les tests ne dépendent pas de l'installation.

Ce qu'ils protègent en priorité :
  - la résolution des variables de chemin (N2), sans laquelle RadEdit ne
    fonctionnerait que sur la machine où il a été configuré ;
  - le refus explicite d'une configuration incomplète (N3), plutôt qu'un
    démarrage à moitié réussi.
================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests : celle du module qu'il protège.
__version__ = "0.14"  # 0.14 (2026-12-18, lot 6b) : rad_config importé de radcoeur ; 0.13 (2026-12-18) : imports vers radcoeur, chantier R

from pathlib import Path

import pytest

from radcoeur.rad_config import (
    ErreurConfiguration,
    Reglages,
    charger,
    resoudre,
    variables_de_chemin,
)

INI_VALIDE = """
[general]
version = 0.9
version_radioss = radioss2026

[chemins]
python = {radedit}\\WPy64-313130\\python\\pythonw.exe
python_console = {radedit}\\WPy64-313130\\python\\python.exe
cfg_radioss = {outils}\\OpenRADIOSS\\hm_cfg_files\\config\\CFG
corpus_essai =

[versions]
chaine =
    radioss41
    radioss2026

[cartes_moteur]
RUN = RUN
END = END, ENDSUB

[affichage]
police = Consolas
taille_police = 12
pas_regle = 10
colonnes_max = 100
grille_colonnes = 10
afficher_fins_de_ligne = non
afficher_espaces = non
repli_auto = 12
seuil_analyse = 1000
analyse_en_fond = oui
delai_reanalyse = 250

[fichiers]
mode_sauvegarde = dossier_cache
"""


def ecrire_ini(dossier: Path, contenu: str = INI_VALIDE) -> Path:
    """Pose un rad_config.ini dans une arborescence simulant l'installation.

    On recrée volontairement SimulHub\\outils\\RadEdit pour que les variables
    {outils} et {simulhub} aient un sens.
    """
    cible = dossier / "SimulHub" / "outils" / "RadEdit"
    cible.mkdir(parents=True, exist_ok=True)
    chemin = cible / "rad_config.ini"
    chemin.write_text(contenu, encoding="utf-8")
    return chemin


# =============================================================================
# Variables de chemin (N2)
# =============================================================================

def test_variables_derivees_de_l_emplacement_reel(tmp_path):
    chemin = ecrire_ini(tmp_path)
    variables = variables_de_chemin(chemin)
    assert variables["{radedit}"].endswith("RadEdit")
    assert variables["{outils}"].endswith("outils")
    assert variables["{simulhub}"].endswith("SimulHub")


def test_resoudre_remplace_toutes_les_variables():
    variables = {"{simulhub}": "E:\\SimulHub", "{outils}": "E:\\SimulHub\\outils"}
    assert resoudre("{outils}\\X", variables) == "E:\\SimulHub\\outils\\X"


def test_resoudre_laisse_visible_une_variable_inconnue():
    """Cas limite : une variable non prévue doit rester lisible dans le message
    d'erreur, pas disparaître en silence."""
    assert resoudre("{inconnue}\\X", {"{outils}": "E:"}) == "{inconnue}\\X"


def test_aucun_chemin_absolu_dans_le_ini_livre():
    """Le .ini livré ne doit contenir aucune lettre de lecteur en dur.

    C'est l'invariant de portabilité : le fichier voyage avec le disque et doit
    fonctionner quelle que soit la lettre que Windows lui attribue.
    """
    livre = Path(__file__).resolve().parent / "rad_config.ini"
    for numero, ligne in enumerate(livre.read_text(encoding="utf-8").splitlines(), 1):
        nue = ligne.strip()
        if not nue or nue.startswith(";"):
            continue
        # Un chemin absolu Windows commence par « X:\ » quelque part dans la valeur.
        assert ":\\" not in nue, f"chemin absolu ligne {numero} : {nue}"


# =============================================================================
# Chargement nominal
# =============================================================================

def test_ini_livre_sans_cle_python():
    """Chantier R (rad_config.ini 0.15) : RadEdit tourne sur le Python de SimulHub.

    Les clés `python` et `python_console` ont été retirées du fichier livré :
    une clé restée là ferait croire qu'elle est encore lue par les .bat.
    Cas limite : le fichier livré se charge quand même sans elles.
    """
    import configparser
    livre = Path(__file__).resolve().parent / "rad_config.ini"
    lecteur = configparser.ConfigParser(interpolation=None)
    lecteur.read(livre, encoding="utf-8")
    assert "python" not in lecteur["chemins"]
    assert "python_console" not in lecteur["chemins"]
    assert charger(livre).version_radioss


def test_charger_nominal(tmp_path):
    reglages = charger(ecrire_ini(tmp_path))
    assert isinstance(reglages, Reglages)
    assert reglages.version_radioss == "radioss2026"
    assert reglages.chaine_versions == ["radioss41", "radioss2026"]
    assert reglages.taille_police == 12
    assert str(reglages.cfg_radioss).endswith("CFG")
    # Le chemin est bien résolu : plus aucune accolade.
    assert "{" not in str(reglages.cfg_radioss)


def test_charger_conserve_l_ordre_de_la_chaine(tmp_path):
    """C2 : l'ordre est significatif et ne doit jamais être trié."""
    ini = INI_VALIDE.replace(
        "    radioss41\n    radioss2026",
        "    radioss2017\n    radioss2612\n    radioss2026",
    ).replace("version_radioss = radioss2026", "version_radioss = radioss2026")
    reglages = charger(ecrire_ini(tmp_path, ini))
    assert reglages.chaine_versions == ["radioss2017", "radioss2612", "radioss2026"]


def test_charger_lit_les_cartes_moteur(tmp_path):
    reglages = charger(ecrire_ini(tmp_path))
    assert reglages.cartes_moteur["END"] == ["END", "ENDSUB"]


def test_corpus_vide_donne_none(tmp_path):
    """Cas limite : le corpus est facultatif, l'éditeur n'en dépend pas."""
    assert charger(ecrire_ini(tmp_path)).corpus_essai is None


# =============================================================================
# Refus explicites (N3)
# =============================================================================

def test_fichier_absent(tmp_path):
    with pytest.raises(ErreurConfiguration, match="introuvable"):
        charger(tmp_path / "nulle_part.ini")


def test_version_anterieure_refusee(tmp_path):
    ini = INI_VALIDE.replace("version = 0.9", "version = 0.8")
    with pytest.raises(ErreurConfiguration, match="version"):
        charger(ecrire_ini(tmp_path, ini))


def test_version_illisible_refusee(tmp_path):
    """Cas limite : plutôt refuser que tenter de deviner."""
    ini = INI_VALIDE.replace("version = 0.9", "version = experimentale")
    with pytest.raises(ErreurConfiguration, match="version"):
        charger(ecrire_ini(tmp_path, ini))


def test_comparaison_de_version_numerique():
    """« 0.10 » est POSTÉRIEUR à « 0.2 », contrairement à l'ordre alphabétique.

    Le piège ne se déclencherait qu'à la dixième version du fichier, longtemps
    après qu'on l'ait oublié : un .ini plus récent serait refusé au démarrage.
    """
    from radcoeur.rad_config import _rang_version

    assert _rang_version("0.10") > _rang_version("0.2")
    assert _rang_version("1.0") > _rang_version("0.99")


def test_nouveaux_reglages_d_affichage(tmp_path):
    reglages = charger(ecrire_ini(tmp_path))
    assert reglages.colonnes_max == 100
    assert reglages.repli_auto == 12
    assert reglages.seuil_analyse == 1000
    assert reglages.grille_colonnes == 10
    assert reglages.delai_reanalyse == 250
    assert reglages.analyse_en_fond is True
    assert reglages.repli_actif is True
    assert reglages.mode_sauvegarde == "dossier_cache"
    assert reglages.afficher_fins_de_ligne is False


def test_affichage_des_fins_de_ligne_activable(tmp_path):
    """Sert à déboguer un deck que le starter refuse sans raison visible."""
    ini = INI_VALIDE.replace("afficher_fins_de_ligne = non",
                             "afficher_fins_de_ligne = oui")
    assert charger(ecrire_ini(tmp_path, ini)).afficher_fins_de_ligne is True


def test_mode_de_sauvegarde_inconnu_refuse(tmp_path):
    """Une faute de frappe ne doit pas se solder par un mode qu'on n'a pas choisi.

    Retomber en silence sur le défaut donnerait des sauvegardes qu'on croyait
    désactivées, ou l'inverse.
    """
    ini = INI_VALIDE.replace("mode_sauvegarde = dossier_cache",
                             "mode_sauvegarde = dossier_chache")
    with pytest.raises(ErreurConfiguration, match="mode_sauvegarde"):
        charger(ecrire_ini(tmp_path, ini))


def test_section_fichiers_absente_prend_le_defaut(tmp_path):
    """Cas limite : un .ini sans section [fichiers]."""
    ini = INI_VALIDE.split("[fichiers]")[0]
    assert charger(ecrire_ini(tmp_path, ini)).mode_sauvegarde == "dossier_cache"


def test_analyse_en_fond_desactivable(tmp_path):
    """Secours si la tâche de fond posait problème : on revient au synchrone."""
    ini = INI_VALIDE.replace("analyse_en_fond = oui", "analyse_en_fond = non")
    assert charger(ecrire_ini(tmp_path, ini)).analyse_en_fond is False


def test_repli_desactivable(tmp_path):
    """L'interrupteur qui permet d'isoler le repli en cas de lenteur."""
    ini = INI_VALIDE.replace("repli_auto = 12", "repli_auto = 12\nrepli_actif = non")
    assert charger(ecrire_ini(tmp_path, ini)).repli_actif is False


def test_repli_actif_par_defaut_si_valeur_incomprise(tmp_path):
    """Cas limite : une faute de frappe ne doit pas désactiver en silence."""
    ini = INI_VALIDE.replace("repli_auto = 12", "repli_auto = 12\nrepli_actif = oiu")
    assert charger(ecrire_ini(tmp_path, ini)).repli_actif is True


def test_reglages_d_affichage_absents_prennent_leur_defaut(tmp_path):
    """Cas limite : un .ini de version 0.2 sans la section [affichage]."""
    ini = INI_VALIDE.split("[affichage]")[0]
    reglages = charger(ecrire_ini(tmp_path, ini))
    assert reglages.colonnes_max == 100
    assert reglages.repli_auto == 12
    assert reglages.police == "Consolas"


def test_section_manquante(tmp_path):
    ini = INI_VALIDE.split("[versions]")[0]
    with pytest.raises(ErreurConfiguration, match=r"\[versions\]"):
        charger(ecrire_ini(tmp_path, ini))


def test_chaine_vide(tmp_path):
    ini = INI_VALIDE.replace("    radioss41\n    radioss2026", "")
    with pytest.raises(ErreurConfiguration, match="chaîne de versions est vide"):
        charger(ecrire_ini(tmp_path, ini))


def test_version_cible_hors_chaine(tmp_path):
    """Erreur la plus probable à l'usage : on change la cible sans la déclarer."""
    ini = INI_VALIDE.replace("version_radioss = radioss2026", "version_radioss = radioss2612")
    with pytest.raises(ErreurConfiguration, match="ne figure pas dans la chaîne"):
        charger(ecrire_ini(tmp_path, ini))


def test_cfg_radioss_vide(tmp_path):
    ini = INI_VALIDE.replace(
        "cfg_radioss = {outils}\\OpenRADIOSS\\hm_cfg_files\\config\\CFG",
        "cfg_radioss =",
    )
    with pytest.raises(ErreurConfiguration, match="cfg_radioss"):
        charger(ecrire_ini(tmp_path, ini))


def test_valeur_numerique_illisible(tmp_path):
    """Cas limite : plutôt refuser que retomber sur une valeur par défaut."""
    ini = INI_VALIDE.replace("taille_police = 12", "taille_police = grand")
    with pytest.raises(ErreurConfiguration, match="taille_police"):
        charger(ecrire_ini(tmp_path, ini))


# =============================================================================
# 0.10 — chemins de la bibliothèque de matériaux
# =============================================================================

def test_chemins_materiaux_absents_valent_none(tmp_path):
    """Clés absentes (ini 0.9) : None, les fichiers livrés seront utilisés."""
    reglages = charger(ecrire_ini(tmp_path))
    assert reglages.lois_materiaux is None
    assert reglages.bibliotheque_materiaux is None


def test_chemin_bibliotheque_resolu(tmp_path):
    """Les variables de chemin s'appliquent aussi à ces clés (N2)."""
    contenu = INI_VALIDE.replace(
        "corpus_essai =",
        "corpus_essai =\nbibliotheque_materiaux = {simulhub}\\\\materiaux\\\\b.json\n"
        "lois_materiaux =",
    )
    reglages = charger(ecrire_ini(tmp_path, contenu))
    assert reglages.lois_materiaux is None                  # vide -> défaut
    assert "SimulHub" in str(reglages.bibliotheque_materiaux)
    assert str(reglages.bibliotheque_materiaux).endswith("b.json")


def test_ini_livre_accepte():
    """Le rad_config.ini livré (0.10) passe le contrôle de version (N3)."""
    from pathlib import Path as _P
    assert charger(_P(__file__).resolve().parent / "rad_config.ini").version_radioss


# =============================================================================
# 0.11 — unités d'entrée proposées par défaut
# =============================================================================

def test_unites_par_defaut_lues(tmp_path):
    contenu = INI_VALIDE.replace(
        "version_radioss = radioss2026",
        "version_radioss = radioss2026\nunites_par_defaut = Mg mm s",
    )
    assert charger(ecrire_ini(tmp_path, contenu)).unites_par_defaut == ("Mg", "mm", "s")


def test_unites_par_defaut_absentes_valent_rien(tmp_path):
    """Clé absente (ini 0.10) : aucune unité proposée, comme avant."""
    assert charger(ecrire_ini(tmp_path)).unites_par_defaut == ()


@pytest.mark.parametrize("valeur", ["", "Mg mm", "Mg mm s ms"])
def test_unites_par_defaut_incompletes_ignorees(tmp_path, valeur):
    """Deux codes ne sont pas complétés d'un troisième supposé : on n'en garde
    aucun (U3 de rad_unites)."""
    contenu = INI_VALIDE.replace(
        "version_radioss = radioss2026",
        f"version_radioss = radioss2026\nunites_par_defaut = {valeur}",
    )
    assert charger(ecrire_ini(tmp_path, contenu)).unites_par_defaut == ()


def test_ini_livre_propose_mg_mm_s():
    """Le rad_config.ini livré cible radioss2026 et le système Mg-mm-s."""
    from pathlib import Path as _P
    reglages = charger(_P(__file__).resolve().parent / "rad_config.ini")
    assert reglages.version_radioss == "radioss2026"
    assert reglages.unites_par_defaut == ("Mg", "mm", "s")


# =============================================================================
# 0.12 — section [contacts] (N5)
# =============================================================================

SECTION_CONTACTS = """
[contacts]
base_id_surf = 100
base_id_grnod = 1000
base_id_inter = 200
mots_cles_groupes =
    /SURF/PART/EXT
    surf/part/all
"""


def test_section_contacts_absente_desactive_sans_bloquer(tmp_path):
    """N5 : un ini 0.11 démarre, sans bibliothèque de contacts, avec un motif."""
    reglages = charger(ecrire_ini(tmp_path))
    assert reglages.contacts is None
    assert "[contacts]" in reglages.motif_contacts


def test_section_contacts_lue(tmp_path):
    """Bases lues telles quelles ; mots-clés normalisés en « /MAJUSCULES »."""
    reglages = charger(ecrire_ini(tmp_path, INI_VALIDE + SECTION_CONTACTS))
    c = reglages.contacts
    assert (c.base_id_surf, c.base_id_grnod, c.base_id_inter) == (100, 1000, 200)
    assert c.mots_cles_groupes == ("/SURF/PART/EXT", "/SURF/PART/ALL", "/GRBRIC/PART")
    assert c.base_id_grbric is None
    assert c.bibliotheque is None and reglages.motif_contacts == ""


@pytest.mark.parametrize("remplacement, cle", [
    ("base_id_surf = cent", "base_id_surf"),
    ("base_id_surf = -1", "base_id_surf"),
])
def test_base_invalide_refusee(tmp_path, remplacement, cle):
    """N3/N5 : une base mal lue donnerait des identifiants en collision."""
    contenu = INI_VALIDE + SECTION_CONTACTS.replace("base_id_surf = 100", remplacement)
    with pytest.raises(ErreurConfiguration, match=cle):
        charger(ecrire_ini(tmp_path, contenu))


def test_base_absente_refusee(tmp_path):
    """Cas limite : section présente mais clé oubliée. Pas de valeur supposée."""
    contenu = INI_VALIDE + SECTION_CONTACTS.replace("base_id_inter = 200\n", "")
    with pytest.raises(ErreurConfiguration, match="base_id_inter"):
        charger(ecrire_ini(tmp_path, contenu))


@pytest.mark.parametrize("mots_cles, motif", [
    ("", "vide"),
    ("\n    /PART", "ni une surface"),
    ("\n    /SURF/PART/EXT/101", "identifiant"),
])
def test_mots_cles_groupes_invalides(tmp_path, mots_cles, motif):
    contenu = INI_VALIDE + SECTION_CONTACTS.replace(
        "\n    /SURF/PART/EXT\n    surf/part/all", mots_cles
    )
    with pytest.raises(ErreurConfiguration, match=motif):
        charger(ecrire_ini(tmp_path, contenu))


def test_ini_livre_bases_de_l_utilisateur():
    """Le .ini livré porte les bases de l'utilisateur : 100, 1000, 200."""
    from pathlib import Path as _P
    c = charger(_P(__file__).resolve().parent / "rad_config.ini").contacts
    assert (c.base_id_surf, c.base_id_grnod, c.base_id_inter) == (100, 1000, 200)
    assert "/SURF/PART/EXT" in c.mots_cles_groupes

