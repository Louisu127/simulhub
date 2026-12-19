# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_rad_edition.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-18, lot 6a)
================================================================================

Tests de radcoeur/rad_edition.py (ED1–ED7) : changer le matériau ou la
propriété d'une pièce dans un starter .rad, aperçu, enregistrement protégé,
original dans `_inp2rad/`. Le starter de l'étude exemple (bille, 2 pièces,
2 /MAT, 2 /PROP) est copié dans un dossier temporaire : l'exemple livré
n'est jamais modifié.
================================================================================
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from radcoeur import rad_edition as ed
from radcoeur import rad_fichier

__version__ = "1.0"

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
