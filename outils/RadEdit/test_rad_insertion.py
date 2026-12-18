"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_insertion.py
================================================================================

Ces tests protègent surtout l'invariant S1 : aucune troncature silencieuse.
Une valeur trop longue pour son champ doit faire échouer la composition, jamais
être raccourcie. Une valeur tronquée est acceptée par le starter sans erreur et
produit un calcul faux qui tourne jusqu'au bout.

Le second invariant surveillé de près est S2 : les valeurs sont du texte, jamais
converties en nombre puis reformatées. « 1E30 » doit ressortir « 1E30 » et
« .29 » doit ressortir « .29 ».

Le test le plus utile de ce fichier est `test_boucle_composition_appariement` :
il vérifie qu'une carte composée par ce module est relue correctement par
rad_deck. C'est ce qui garantit que les deux modules parlent des mêmes colonnes.
================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests : celle du module qu'il protège.
__version__ = "0.4"  # 0.4 (2026-12-18) : imports vers radcoeur, chantier R

import pytest

from radcoeur.rad_cartes import Carte, Gabarit, analyser_format, nommer_champs
from radcoeur.rad_insertion import (
    ErreurInsertion,
    LigneProposee,
    composer,
    formater_ligne,
    sequence_proposee,
    valider_valeur,
)


def gabarit(format_brut: str, noms: list[str], commentaire: str = "") -> Gabarit:
    champs = analyser_format(format_brut)
    assert champs is not None
    return Gabarit(
        format=format_brut,
        champs=nommer_champs(champs, noms, commentaire),
        commentaire=commentaire,
    )


COMMENTAIRE_E_NU = "#                  E                  Nu"
G_TITRE = gabarit("%-100s", ["TITLE"])
G_E_NU = gabarit("%20lg%20lg", ["MAT_E", "MAT_NU"], COMMENTAIRE_E_NU)
G_ENTIERS = gabarit("%10d%10d", ["A", "B"], "#         A         B")


# =============================================================================
# S1 — pas de troncature
# =============================================================================

def test_valeur_trop_longue_refusee():
    champ = G_ENTIERS.champs[0]          # largeur 10
    with pytest.raises(ErreurInsertion, match="10"):
        valider_valeur("12345678901", champ)


def test_valeur_exactement_a_la_largeur_acceptee():
    """Cas limite : la valeur remplit le champ sans le dépasser."""
    champ = G_ENTIERS.champs[0]
    assert valider_valeur("1234567890", champ) == "1234567890"


def test_message_d_erreur_nomme_le_champ():
    """Le message doit être utilisable tel quel dans une boîte de dialogue."""
    champ = G_E_NU.champs[0]             # étiquette « E »
    with pytest.raises(ErreurInsertion, match="E"):
        valider_valeur("1" * 30, champ)


# =============================================================================
# S2 — les valeurs ne sont pas reformatées
# =============================================================================

@pytest.mark.parametrize("valeur", ["1E30", ".29", "1.0D-3", "1.0-3", "-4", "+7"])
def test_valeur_numerique_conservee_telle_quelle(valeur):
    """Passer par un float changerait 1E30 en 1e+30 et .29 en 0.29."""
    ligne = formater_ligne(LigneProposee(G_E_NU, (valeur, "")))
    assert ligne[:20].strip() == valeur


def test_espaces_de_bord_retires():
    """Seul le nettoyage des bords est admis, pas la reformulation du contenu."""
    assert valider_valeur("  210000  ", G_E_NU.champs[0]) == "210000"


# =============================================================================
# S3 — champ vide laissé blanc
# =============================================================================

def test_champ_vide_reste_blanc():
    """Écrire un zéro à la place d'un blanc modifierait le modèle : la valeur
    par défaut de RADIOSS n'est pas toujours zéro."""
    ligne = formater_ligne(LigneProposee(G_E_NU, ("210000", "")))
    assert ligne == "210000".rjust(20) + " " * 20


def test_valeurs_manquantes_completees_en_blanc():
    """Cas limite : moins de valeurs que de champs."""
    ligne = formater_ligne(LigneProposee(G_E_NU, ("210000",)))
    assert len(ligne) == 40


def test_aucune_valeur():
    """Cas limite : une ligne entièrement vide reste à la bonne largeur."""
    assert formater_ligne(LigneProposee(G_E_NU)) == " " * 40


# =============================================================================
# S4 — alignement
# =============================================================================

def test_champ_numerique_aligne_a_droite():
    ligne = formater_ligne(LigneProposee(G_ENTIERS, ("12", "3")))
    assert ligne == "        12         3"


def test_champ_a_gauche_aligne_a_gauche():
    """Une largeur négative dans le .cfg signifie « aligné à gauche »."""
    ligne = formater_ligne(LigneProposee(G_TITRE, ("acier doux",)))
    assert ligne.startswith("acier doux")
    assert len(ligne) == 100


# =============================================================================
# Contrôles de type
# =============================================================================

def test_texte_dans_un_champ_entier_refuse():
    with pytest.raises(ErreurInsertion, match="entier"):
        valider_valeur("douze", G_ENTIERS.champs[0])


def test_reel_dans_un_champ_entier_refuse():
    """Cas limite : 2.5 dans un champ entier serait lu 2 par le starter."""
    with pytest.raises(ErreurInsertion, match="entier"):
        valider_valeur("2.5", G_ENTIERS.champs[0])


def test_texte_accepte_dans_un_champ_texte():
    assert valider_valeur("acier 1E30 !", G_TITRE.champs[0]) == "acier 1E30 !"


# =============================================================================
# Séquence proposée
# =============================================================================

def test_sequence_carte_complete_sans_avertissement():
    carte = Carte(cle="X", gabarits=(G_E_NU, G_ENTIERS), complete=True)
    lignes, avertissement = sequence_proposee(carte)
    assert [l.gabarit.format for l in lignes] == ["%20lg%20lg", "%10d%10d"]
    assert avertissement == ""


def test_sequence_carte_conditionnelle_avertit():
    carte = Carte(cle="X", gabarits=(G_E_NU,), complete=False)
    _, avertissement = sequence_proposee(carte)
    assert "variantes" in avertissement


def test_sequence_dedoublonne():
    """L'expansion des sous-objets fait apparaître deux fois la ligne de titre."""
    carte = Carte(cle="X", gabarits=(G_TITRE, G_E_NU, G_TITRE), complete=True)
    lignes, _ = sequence_proposee(carte)
    assert len(lignes) == 2


def test_sequence_carte_sans_gabarit():
    """Cas limite : carte reconnue mais non décrite (carte moteur)."""
    carte = Carte(cle="RUN", gabarits=(), complete=False)
    lignes, avertissement = sequence_proposee(carte)
    assert lignes == []
    assert "mot-clé sera inséré seul" in avertissement


# =============================================================================
# Composition complète
# =============================================================================

def test_composer_avec_commentaires():
    texte = composer("/MAT/PLAS_JOHNS/1", [
        LigneProposee(G_TITRE, ("acier",)),
        LigneProposee(G_E_NU, ("210000", ".29")),
    ])
    lignes = texte.split("\n")
    assert lignes[0] == "/MAT/PLAS_JOHNS/1"
    assert lignes[1].startswith("acier")
    assert lignes[2] == COMMENTAIRE_E_NU
    assert lignes[3] == "210000".rjust(20) + ".29".rjust(20)


def test_composer_sans_commentaires():
    texte = composer("/MAT/X/1", [LigneProposee(G_E_NU, ("1", "2"))],
                     avec_commentaires=False)
    assert COMMENTAIRE_E_NU not in texte


def test_composer_ne_repete_pas_un_commentaire_identique():
    """Deux lignes consécutives de même forme ne portent qu'un en-tête."""
    texte = composer("/X", [
        LigneProposee(G_E_NU, ("1", "2")),
        LigneProposee(G_E_NU, ("3", "4")),
    ])
    assert texte.count(COMMENTAIRE_E_NU) == 1


def test_composer_sans_ligne_de_donnees():
    """Cas limite : carte non décrite, seul le mot-clé est produit."""
    assert composer("/END", []) == "/END"


def test_composer_ne_termine_pas_par_un_saut():
    """C'est l'appelant qui décide de l'insertion dans le tampon."""
    assert not composer("/X", [LigneProposee(G_E_NU, ("1", "2"))]).endswith("\n")


def test_composer_propage_l_erreur_de_champ():
    with pytest.raises(ErreurInsertion):
        composer("/X", [LigneProposee(G_ENTIERS, ("1" * 20, ""))])


# =============================================================================
# Boucle composition -> appariement
# =============================================================================

def test_boucle_composition_appariement():
    """Une carte composée ici doit être relue correctement par rad_deck.

    C'est le test qui garantit que les deux modules parlent des mêmes colonnes.
    S'il casse, l'un des deux a changé sa convention d'alignement ou de largeur.
    """
    from radcoeur.rad_cartes import Catalogue
    from radcoeur.rad_deck import analyser_texte

    carte = Carte(
        cle="MAT_ELASTO",
        alias=("PLAS_JOHNS",),
        famille="MAT",
        chemin_relatif="MAT/matl2.cfg",
        gabarits=(G_TITRE, G_E_NU),
    )
    catalogue = Catalogue(version="test", racine=None)  # type: ignore[arg-type]
    catalogue.cartes[carte.cle] = carte
    catalogue._par_alias["PLAS_JOHNS"] = carte
    catalogue._par_famille[("MAT", "PLAS_JOHNS")] = carte

    texte = composer("/MAT/PLAS_JOHNS/1", [
        LigneProposee(G_TITRE, ("acier",)),
        LigneProposee(G_E_NU, ("210000", ".29")),
    ])

    deck = analyser_texte(texte, catalogue)
    assert deck.blocs[0].reconnu

    # La dernière ligne est celle des données numériques.
    derniere = deck.lignes[-1]
    assert derniere.appariement is not None
    champs = derniere.appariement.gabarit.champs
    assert [c.etiquette for c in champs] == ["E", "Nu"]
    # Et les valeurs se relisent bien dans les colonnes annoncées.
    assert derniere.texte[champs[0].debut:champs[0].fin].strip() == "210000"
    assert derniere.texte[champs[1].debut:champs[1].fin].strip() == ".29"


# =============================================================================
# 0.2 — colonnes réservées (S6) et point d'insertion (S7)
# =============================================================================

from radcoeur.rad_insertion import ligne_d_insertion      # noqa: E402


def test_formater_ligne_respecte_les_colonnes_reservees():
    """S6 : un gabarit avec dix colonnes vides écrit le champ suivant après.

    Gabarit réel de /FAIL/BIQUAD (radioss2018 à 2025) : FCT_IDEL commence en
    colonne 70, pas en colonne 60.
    """
    from radcoeur.rad_cartes import analyser_format
    champs = analyser_format("%20lg%10d%10d%20lg          %10d%20lg")
    gabarit = Gabarit(format="x", champs=champs)
    ligne = formater_ligne(LigneProposee(gabarit, ("", "", "", "", "7", "")))
    assert ligne[70:80] == "         7"
    assert ligne[:70].strip() == ""
    assert len(ligne) == 100


DECK = [
    "#RADIOSS STARTER",       # 0
    "/BEGIN",                 # 1
    "essai",                  # 2
    "/NODE",                  # 3
    "  1  0.0  0.0  0.0",     # 4
    "  2  1.0  0.0  0.0",     # 5
    "  3  2.0  0.0  0.0",     # 6
    "/PART/1",                # 7
    "partie",                 # 8
    "/END",                   # 9
]


def test_curseur_en_milieu_de_ligne_insere_apres_cette_ligne():
    """S7 : curseur dans le 2e nœud (ligne 4) -> la carte passe en ligne 5."""
    assert ligne_d_insertion(DECK, 4, colonne=6) == 5


def test_curseur_en_colonne_zero_insere_avant_la_ligne():
    """Seul moyen de poser une carte AVANT la ligne où l'on est."""
    assert ligne_d_insertion(DECK, 4, colonne=0) == 4


def test_curseur_sur_la_premiere_ligne_en_colonne_zero():
    """Cas limite : insérer tout en haut du fichier."""
    assert ligne_d_insertion(DECK, 0, colonne=0) == 0


def test_curseur_sur_une_ligne_de_mot_cle():
    """Curseur dans « /NODE » : la carte se pose juste après, avant les nœuds."""
    assert ligne_d_insertion(DECK, 3, colonne=3) == 4


def test_curseur_sur_la_derniere_ligne():
    """Rien après : on insère à la fin du texte (len(lignes))."""
    assert ligne_d_insertion(DECK, 9, colonne=4) == 10


def test_ligne_courante_hors_bornes_ramenee():
    """Cas limite : un indice de ligne au-delà du texte ne lève pas d'erreur."""
    assert ligne_d_insertion(DECK, 99, colonne=1) == 10


def test_insertion_texte_vide():
    assert ligne_d_insertion([], 0) == 0
