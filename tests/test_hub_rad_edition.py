# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_rad_edition.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-18, lot 6b : matériau de la bibliothèque,
          ED8–ED10, et radcoeur/rad_ressources RS1–RS3) ; 1.0 (lot 6a)
================================================================================

Tests de radcoeur/rad_edition.py (ED1–ED7) : changer le matériau ou la
propriété d'une pièce dans un starter .rad, aperçu, enregistrement protégé,
original dans `_inp2rad/`. Le starter de l'étude exemple (bille, 2 pièces,
2 /MAT, 2 /PROP) est copié dans un dossier temporaire : l'exemple livré
n'est jamais modifié.
================================================================================
"""

from __future__ import annotations

import importlib.util
import os
import shutil
from pathlib import Path

import pytest

from radcoeur import rad_edition as ed
from radcoeur import rad_fichier

__version__ = "1.1"

RACINE = Path(__file__).resolve().parents[1]
BILLE = RACINE / "exemples" / "Exemple SimulHub" / "Etude 1" / "modele" / "bille_0000.rad"

PETIT = """#RADIOSS STARTER
/BEGIN
petit
      2025         0
                  Mg                  mm                   s
                  Mg                  mm                   s
/MAT/ELAST/2
acier
#              RHO_I
             7.8e-09
/MAT/LAW2/7
alu
             2.7e-09
/PART/1
mur
#     prop       mat    subset
         1         2         0
/PART/2
libre
1, 2, 0
/PART/3
sans donnees
/PROP/SOLID/1
plein
/PROP/SHELL/4
coque
#include autre.inc
/END
/PART/9
apres la fin
         1         2
"""


@pytest.fixture
def petit(tmp_path):
    chemin = tmp_path / "petit_0000.rad"
    chemin.write_bytes(PETIT.replace("\n", "\r\n").encode("latin-1"))
    return chemin


@pytest.fixture
def bille(tmp_path):
    chemin = tmp_path / "bille_0000.rad"
    shutil.copy2(BILLE, chemin)
    return chemin


# --- lecture (ED2) -------------------------------------------------------------

def test_releve_pieces_materiaux_proprietes(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    assert sorted(modele.materiaux) == [2, 7]
    assert modele.materiaux[7].genre == "LAW2" and modele.materiaux[7].titre == "alu"
    assert sorted(modele.proprietes) == [1, 4]
    assert modele.proprietes[4].libelle() == "4 · SHELL · coque"
    piece = modele.pieces[1]
    assert (piece.titre, piece.propriete, piece.materiau, piece.modifiable) == ("mur", 1, 2, True)
    # Après /END : ignoré, comme par le starter.
    assert 9 not in modele.pieces


def test_pieces_non_modifiables_avec_raison(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    assert not modele.pieces[2].modifiable and "virgules" in modele.pieces[2].raison
    assert not modele.pieces[3].modifiable and modele.pieces[3].raison
    with pytest.raises(ed.ErreurEdition, match="non modifiable"):
        modele.verifier(ed.Changement(2, "materiau", 7))


def test_bille_deux_pieces(bille):
    modele = ed.ModeleEditable.ouvrir(bille)
    assert {n: (p.propriete, p.materiau) for n, p in modele.pieces.items()} == {1: (1, 2), 2: (2, 1)}
    assert modele.materiaux[1].genre == "OGDEN"


# --- changements (ED1, ED3) ----------------------------------------------------------

def test_un_changement_un_champ(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    attente = modele.ajouter([], ed.Changement(1, "materiau", 7))
    assert modele.apercu(attente) == [(17, "         1         2         0",
                                       "         1         7         0")]
    attente = modele.ajouter(attente, ed.Changement(1, "propriete", 4))
    assert modele.apercu(attente)[0][2] == "         4         7         0"


def test_ajouter_remplace_puis_retire(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    attente = modele.ajouter([], ed.Changement(1, "materiau", 7))
    attente = modele.ajouter(attente, ed.Changement(1, "materiau", 7))
    assert len(attente) == 1
    # Revenir à la valeur du fichier retire le changement.
    assert modele.ajouter(attente, ed.Changement(1, "materiau", 2)) == []


def test_identifiant_absent_refuse(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    with pytest.raises(ed.ErreurEdition, match="/MAT"):
        modele.ajouter([], ed.Changement(1, "materiau", 99))
    with pytest.raises(ed.ErreurEdition, match="/PROP"):
        modele.ajouter([], ed.Changement(1, "propriete", 2))


def test_remplacer_champ_ligne_courte():
    """Cas limite : une ligne plus courte que le champ est complétée."""
    assert ed.remplacer_champ("         1", 1, 12) == "         1        12"
    with pytest.raises(ed.ErreurEdition):
        ed.remplacer_champ("", 0, 12345678901)


# --- enregistrement (ED4, ED5, ED6) ----------------------------------------------------

def test_enregistrer_garde_le_reste_octet_pour_octet(petit):
    avant = petit.read_bytes()
    modele = ed.ModeleEditable.ouvrir(petit)
    sauvegarde = modele.enregistrer([ed.Changement(1, "materiau", 7)])
    apres = petit.read_bytes()
    assert apres == avant.replace(b"         1         2         0\r\n",
                                  b"         1         7         0\r\n")
    assert sauvegarde == petit.parent / "_radedit" / "petit_0000.rad.sauvegarde"
    assert sauvegarde.read_bytes() == avant
    # L'original est l'état d'avant la première modification.
    assert ed.chemin_original(petit).read_bytes() == avant
    assert modele.pieces[1].materiau == 7
    assert ed.etat_copie(petit) == ed.MODIFIEE


def test_conflit_si_le_fichier_a_change(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    petit.write_bytes(petit.read_bytes() + b"# ajout\r\n")
    with pytest.raises(ed.ErreurConflit):
        modele.enregistrer([ed.Changement(1, "materiau", 7)])
    assert not ed.chemin_original(petit).exists()
    assert not (petit.parent / "_radedit").exists()


def test_rien_a_enregistrer(petit):
    with pytest.raises(ed.ErreurEdition):
        ed.ModeleEditable.ouvrir(petit).enregistrer([])


def test_original_existant_jamais_remplace(petit):
    original = ed.chemin_original(petit)
    original.parent.mkdir()
    original.write_bytes(b"CONVERSION\r\n")
    ed.ModeleEditable.ouvrir(petit).enregistrer([ed.Changement(1, "materiau", 7)])
    assert original.read_bytes() == b"CONVERSION\r\n"


def test_etats_et_reprendre_l_original(petit):
    assert ed.etat_copie(petit) == ed.SANS_ORIGINAL
    ed.garder_original(petit)
    assert ed.etat_copie(petit) == ed.IDENTIQUE
    ed.ModeleEditable.ouvrir(petit).enregistrer([ed.Changement(1, "materiau", 7)])
    original = ed.chemin_original(petit)
    # Une reconversion dépose un original plus récent (lancer_inp2rad, code 4).
    original.write_bytes(original.read_bytes() + b"# nouvelle conversion\r\n")
    futur = petit.stat().st_mtime + 60
    os.utime(original, (futur, futur))
    assert ed.etat_copie(petit) == ed.CONVERSION_PLUS_RECENTE
    modifiee = petit.read_bytes()
    sauvegarde = ed.reprendre_original(petit)
    assert petit.read_bytes() == original.read_bytes()
    assert sauvegarde.read_bytes() == modifiee
    assert ed.etat_copie(petit) == ed.IDENTIQUE


def test_reprendre_sans_original_refuse(petit):
    with pytest.raises(ed.ErreurEdition):
        ed.reprendre_original(petit)


def test_bille_enregistree_puis_relue_par_le_maillage(bille):
    """La géométrie relue après écriture donne le nouveau matériau."""
    from vue3d import hub_maillage
    ed.ModeleEditable.ouvrir(bille).enregistrer([ed.Changement(1, "materiau", 1)])
    maillage = hub_maillage.lire_modele(bille)
    assert maillage.pieces[1].materiau == 1
    assert rad_fichier.aller_retour_identique(bille)


# =============================================================================
# 0.2 (lot 6b) : matériau de la bibliothèque (ED8–ED10)
# =============================================================================
# Les .cfg d'OpenRADIOSS ne sont pas dans le dépôt (licence) : le catalogue
# et le matériau d'essai viennent des tests de RadEdit, chargés sous un nom
# propre (importlib) pour ne pas dépendre de sys.path.

DOSSIER_RADEDIT = RACINE / "outils" / "RadEdit"


def _module_d_essai(nom: str):
    spec = importlib.util.spec_from_file_location(f"_essai_{nom}", DOSSIER_RADEDIT / f"{nom}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def essais():
    """(module test_rad_materiaux, catalogue avec /BEGIN et les lois)."""
    materiaux = _module_d_essai("test_rad_materiaux")
    unites = _module_d_essai("test_rad_unites")
    catalogue = materiaux.catalogue()
    carte = unites.catalogue_begin().cartes["BEGIN"]
    catalogue.cartes["BEGIN"] = carte
    catalogue._par_alias["BEGIN"] = carte
    catalogue._par_famille[("CARDS", "BEGIN")] = carte
    return materiaux, catalogue


def _ajout(modele, attente, essais, **options):
    materiaux, catalogue = essais
    return ed.composer_materiau(modele, attente, materiaux.SCHEMA, catalogue,
                                materiaux.acier(), "johnson_cook", **options)


def test_composer_materiau_ids_libres_et_unites_du_begin(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = _ajout(modele, [], essais)
    assert ajout.id_materiau == 8                       # au-dessus de /MAT/LAW2/7
    assert ajout.genre and ajout.nom == "S355 essai"
    assert ajout.texte.startswith("/MAT/")
    # Mg mm s : la masse volumique 7850 kg/m3 s'écrit 7.85e-09 (ED9).
    assert "7.85e-09" in ajout.texte.lower() or "7.85E-09" in ajout.texte


def test_ajout_insere_avant_end_et_affecte(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = _ajout(modele, [], essais)
    attente = modele.ajouter([], ajout)
    attente = modele.ajouter(attente, ed.Changement(1, "materiau", ajout.id_materiau))
    texte = modele.texte_modifie(attente)
    lignes = texte.split("\n")
    debut = lignes.index(ajout.texte.split("\n")[0])
    assert lignes[debut + len(ajout.texte.rstrip("\n").split("\n"))] == "/END"     # ED8
    apercu = modele.apercu(attente)
    assert apercu[0][1] is not None and apercu[0][2].endswith("         8         0")
    ajoutees = [ligne for ligne in apercu if ligne[1] is None]
    assert ajoutees[0] == (debut + 1, None, lignes[debut])
    modele.enregistrer(attente)
    relu = ed.ModeleEditable.ouvrir(petit)
    assert relu.pieces[1].materiau == 8 and 8 in relu.materiaux
    assert rad_fichier.aller_retour_identique(petit)
    assert b"\r\n" in petit.read_bytes() and b"\n/" not in petit.read_bytes().replace(b"\r\n", b"")


def test_second_ajout_prend_les_ids_suivants(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    premier = _ajout(modele, [], essais)
    attente = modele.ajouter([], premier)
    second = _ajout(modele, attente, essais)
    assert second.id_materiau == premier.id_materiau + 1        # ED10
    assert not set(second.ids_fonctions) & set(premier.ids_fonctions)
    with pytest.raises(ed.ErreurEdition, match="existe déjà"):
        modele.ajouter(attente, premier)                         # cas limite : doublon


def test_retirer_un_ajout_retire_l_affectation(petit, essais):
    modele = ed.ModeleEditable.ouvrir(petit)
    ajout = _ajout(modele, [], essais)
    attente = modele.ajouter([], ajout)
    attente = modele.ajouter(attente, ed.Changement(1, "materiau", ajout.id_materiau))
    attente = modele.ajouter(attente, ed.Changement(1, "propriete", 4))
    assert modele.retirer(attente, ajout) == [ed.Changement(1, "propriete", 4)]


def test_affecter_un_materiau_absent_refuse(petit):
    modele = ed.ModeleEditable.ouvrir(petit)
    with pytest.raises(ed.ErreurEdition, match="Aucun matériau"):
        modele.ajouter([], ed.Changement(1, "materiau", 8))


def test_unites_illisibles_refusees(tmp_path, essais):
    """Cas limite (ED9) : sans /BEGIN, rien n'est supposé."""
    chemin = tmp_path / "inclus.rad"
    chemin.write_text("/MAT/ELAST/2\nacier\n/PART/1\nmur\n         1         2\n",
                      encoding="latin-1")
    modele = ed.ModeleEditable.ouvrir(chemin)
    with pytest.raises(ed.ErreurEdition, match="Unités du fichier illisibles"):
        _ajout(modele, [], essais)


def test_sans_end_ajout_en_fin_de_fichier(tmp_path, essais):
    chemin = tmp_path / "sans_end_0000.rad"
    chemin.write_text(PETIT.split("#include")[0], encoding="latin-1")
    modele = ed.ModeleEditable.ouvrir(chemin)
    ajout = _ajout(modele, [], essais)
    assert modele.texte_modifie([ajout]).endswith(ajout.texte.rstrip("\n"))
    modele.enregistrer([ajout])
    assert chemin.read_bytes().endswith(b"\n")            # saut final gardé (F1)


# --- radcoeur/rad_ressources (RS1–RS3) ------------------------------------------

def test_ressources_ini_absent_donne_un_motif(tmp_path):
    from radcoeur import rad_ressources
    ressources = rad_ressources.charger(tmp_path / "absent.ini")       # RS1
    assert not ressources.materiaux_disponibles
    assert "absent.ini" in ressources.motif_materiaux


def test_ressources_cfg_introuvables_donne_un_motif():
    """Le .ini livré pointe vers des .cfg absents de ce poste : motif, pas d'exception."""
    from radcoeur import rad_config, rad_ressources
    reglages = rad_config.charger()
    if reglages.cfg_radioss.is_dir():
        pytest.skip(".cfg d'OpenRADIOSS présents sur ce poste")
    ressources = rad_ressources.charger()
    assert ressources.reglages is not None and ressources.catalogue is None
    assert "Catalogue des cartes indisponible" in ressources.motif_materiaux
