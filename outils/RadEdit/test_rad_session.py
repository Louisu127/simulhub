# -*- coding: utf-8 -*-
"""
================================================================================
RadEdit — test_rad_session.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 0.1 (2026-12-14)
================================================================================
Tests de rad_session (H1–H4), la logique de RadEdit web. Aucun Qt, aucun
navigateur : tout se passe dans tmp_path.
================================================================================
"""

from __future__ import annotations

import pytest

from radcoeur import rad_fichier
import rad_session as s

__version__ = "0.2"  # 0.2 (2026-12-18) : imports vers radcoeur, chantier R

DECK = "#RADIOSS STARTER\r\n/BEGIN\r\nchute\r\n# commentaire\r\n/PART/1\r\npiece\r\n/END\r\n"


@pytest.fixture
def lieux(tmp_path):
    racine = tmp_path / "etudes"
    deck = racine / "p" / "e" / "calcul" / "chute_0000.rad"
    deck.parent.mkdir(parents=True)
    deck.write_bytes(DECK.encode("latin-1"))
    return racine, deck


def test_ouvrir_et_sommaire(lieux):
    racine, deck = lieux
    session = s.ouvrir(deck, racine)
    assert [(e.ligne, e.mot_cle) for e in session.entrees] == \
        [(2, "/BEGIN"), (5, "/PART/1"), (7, "/END")]


@pytest.mark.parametrize("chemin", ["relatif.rad", "{r}/../dehors.rad", "{r}/p/e/absent.rad"])
def test_chemins_refuses(lieux, tmp_path, chemin):
    racine, _ = lieux
    (tmp_path / "dehors.rad").write_text("/BEGIN")
    with pytest.raises(s.ErreurSession):
        s.ouvrir(chemin.format(r=racine), racine)


def test_lien_qui_sort_refuse(lieux, tmp_path):
    racine, _ = lieux
    dehors = tmp_path / "dehors.rad"
    dehors.write_text("/BEGIN")
    lien = racine / "p" / "lien.rad"
    lien.symlink_to(dehors)
    with pytest.raises(s.ErreurSession):
        s.ouvrir(lien, racine)


def test_extension_refusee(lieux):
    racine, deck = lieux
    autre = deck.with_suffix(".out")
    autre.write_text("listing")
    with pytest.raises(s.ErreurSession, match="n'ouvre que"):
        s.ouvrir(autre, racine)


def test_enregistrer_garde_les_fins_de_ligne(lieux):
    """H2 : passe par rad_fichier, donc CRLF restitué et sauvegarde faite."""
    racine, deck = lieux
    session = s.ouvrir(deck, racine)
    texte = session.document.texte.replace("piece", "piece_modifiee")
    sauvegarde = s.enregistrer(session, texte)
    assert deck.read_bytes() == DECK.replace("piece", "piece_modifiee").encode("latin-1")
    assert sauvegarde is not None and sauvegarde.read_bytes() == DECK.encode("latin-1")
    assert not s.a_change_sur_le_disque(session)


def test_texte_du_navigateur_en_crlf_normalise(lieux):
    racine, deck = lieux
    session = s.ouvrir(deck, racine)
    s.enregistrer(session, session.document.texte.replace("\n", "\r\n"))
    assert deck.read_bytes() == DECK.encode("latin-1")


def test_caractere_hors_latin1_refuse_par_F6(lieux):
    racine, deck = lieux
    session = s.ouvrir(deck, racine)
    with pytest.raises(rad_fichier.ErreurFichier):
        s.enregistrer(session, session.document.texte + "\n# 10 €")
    assert deck.read_bytes() == DECK.encode("latin-1")


def test_conflit_si_le_fichier_a_change(lieux):
    """H3."""
    racine, deck = lieux
    session = s.ouvrir(deck, racine)
    deck.write_bytes(DECK.replace("chute", "autre").encode("latin-1"))
    with pytest.raises(s.ErreurConflit):
        s.enregistrer(session, session.document.texte)
    assert b"autre" in deck.read_bytes()
    s.enregistrer(session, session.document.texte, forcer=True)
    assert b"chute" in deck.read_bytes()


def test_sommaire_tronque_et_ligne_vide():
    longue = "/PART/1 " + "x" * 100
    entrees = s.sommaire(f"\n{longue}\n/\n")
    assert entrees[0].ligne == 2 and len(entrees[0].libelle) == s.LONGUEUR_LIBELLE
    assert entrees[1].mot_cle == "/"
    assert s.sommaire("") == []
