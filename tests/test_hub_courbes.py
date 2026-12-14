# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4
================================================================================

CE QUE CE FICHIER VERIFIE
-------------------------
hub_courbes.py, sans interface : lecture des CSV et des xlsx (T2, T3),
résolution des colonnes par nom ET position (T4), calcul des séries et filtre
CFC (T5, T6), format des modèles (T7, T8), export autonome (T9) et export CSV.

Chaque test construit ses propres fichiers dans tmp_path : aucune dépendance au
disque de la machine ni à l'ordre des tests.

JEUX D'ESSAI REELS
------------------
La plupart des CSV ci-dessous sont FABRIQUES. Un fichier réel de th_to_csv est
conservé dans jeux_essai/courbes/ (SIR-XT01_Recale1.csv, fourni par Louis le
2026-11-18 : tir sur mur, impulsions de réaction REACX/REACY/REACZ, en-têtes
complétés d'espaces, Windows-1252, pas de temps irrégulier d'environ 3 %).
Les tests « réels » le lisent ; tout nouveau CSV posé dans ce dossier est lu
par `test_jeu_essai_reel_th_to_csv`.

VERSION 1.4 : plusieurs graphes par modèle (T15), spectre FFT (T16),
description du filtre CFC, texte des méthodes, format 5. Les valeurs du
spectre sont vérifiées sur des signaux dont on connaît la réponse (sinusoïde
centrée sur une raie, égalité de Parseval) et, si scipy est installé, contre
scipy.signal (scipy n'est PAS une dépendance de SimulHub : ces comparaisons
sont sautées sans lui).

VERSION 1.3 : grille des axes Y supplémentaires, alignement sur y1 (T14),
format 4.

VERSION 1.2 : plusieurs axes Y (T12), positions de légende (T13), format 3.

VERSION 1.1 : traitements (dérivée, intégrale, moyenne glissante, remise à
zéro, valeur absolue), courbes calculées (T10), format 2 et lecture du format
1, méthode de dérivée enregistrée par courbe (T11).
================================================================================
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from coeur import hub_courbes as hc
from coeur.hub_courbes import Courbe, ErreurCourbes, Modele, RefColonne

__version__ = "1.4"


def ecrire(chemin: Path, texte: str, encodage: str = "utf-8") -> Path:
    chemin.write_bytes(texte.encode(encodage))
    return chemin


# =============================================================================
# Lecture des CSV (T2, T3)
# =============================================================================

def test_csv_point_virgule_et_virgule_decimale(tmp_path):
    chemin = ecrire(tmp_path / "a.csv", "temps;force\n0,0;1,5\n0,1;2,5\n0,2;3,5\n")
    table = hc.lire_source(chemin)
    assert table.separateur == ";" and table.decimale == ","
    assert table.colonnes == ["temps", "force"]
    assert table.valeurs.tolist() == [[0.0, 1.5], [0.1, 2.5], [0.2, 3.5]]
    assert table.ligne_entete == 1


def test_csv_virgule_et_point_decimal(tmp_path):
    chemin = ecrire(tmp_path / "a.csv", "t,F,v\n0.0,1e3,2\n1.0,2E+03,3\n2.0,3.5e3,4\n")
    table = hc.lire_source(chemin)
    assert table.separateur == "," and table.decimale == "."
    assert table.valeurs[:, 1].tolist() == [1000.0, 2000.0, 3500.0]


def test_csv_tabulations(tmp_path):
    chemin = ecrire(tmp_path / "a.csv", "a\tb\n1\t2\n3\t4\n")
    assert hc.lire_source(chemin).separateur == "\t"


def test_colonnes_alignees_par_des_espaces_avec_diese(tmp_path):
    """Forme « listing » : blancs multiples et en-tête commenté par #."""
    texte = "#   temps     force\n  0.0   1.0\n  0.5   2.0\n  1.0   3.0\n"
    table = hc.lire_source(ecrire(tmp_path / "a.txt", texte))
    assert table.separateur == " "
    assert table.colonnes == ["temps", "force"]


def test_diese_colle_au_premier_nom(tmp_path):
    table = hc.lire_source(ecrire(tmp_path / "a.csv", "#time;F\n0;1\n1;2\n"))
    assert table.colonnes == ["time", "F"]


def test_preambule_avant_l_en_tete(tmp_path):
    """Titre, date, ligne vide avant les noms : le début des valeurs est trouvé."""
    texte = "Essai 3 du mur\nDate : 18/11/2026\n\ntemps;force\n0;1\n1;2\n2;3\n"
    table = hc.lire_source(ecrire(tmp_path / "a.csv", texte))
    assert table.colonnes == ["temps", "force"]
    assert table.premiere_ligne_donnees == 5
    assert table.nombre_lignes == 3


def test_sans_en_tete_noms_generiques(tmp_path):
    table = hc.lire_source(ecrire(tmp_path / "a.csv", "0;1\n1;2\n2;4\n"))
    assert table.colonnes == ["Colonne 1", "Colonne 2"]
    assert table.ligne_entete is None


def test_lignes_ecartees_comptees_et_signalees(tmp_path):
    """T3 : une ligne d'une autre largeur est écartée, et c'est dit."""
    texte = "a;b\n0;1\n1;2\n2;3;99\nFIN DU FICHIER\n3;4\n"
    table = hc.lire_source(ecrire(tmp_path / "a.csv", texte))
    assert table.nombre_lignes == 3
    assert table.lignes_ignorees == 2
    assert any("écartée" in m for m in table.avertissements)


def test_cellule_illisible_devient_nan_et_comptee(tmp_path):
    table = hc.lire_source(ecrire(tmp_path / "a.csv", "a;b\n0;1\n1;erreur\n2;3\n"))
    assert math.isnan(table.valeurs[1, 1])
    assert table.cellules_illisibles == 1
    assert any("non numériques" in m for m in table.avertissements)


def test_separateur_final_colonne_vide_retiree(tmp_path):
    table = hc.lire_source(ecrire(tmp_path / "a.csv", "a;b;\n0;1;\n1;2;\n"))
    assert table.colonnes == ["a", "b"]
    assert any("Dernière colonne vide" in m for m in table.avertissements)


def test_encodage_windows_1252(tmp_path):
    chemin = ecrire(tmp_path / "a.csv", "durée;contrainte\n0;1\n1;2\n", "cp1252")
    table = hc.lire_source(chemin)
    assert table.colonnes == ["durée", "contrainte"]
    assert table.encodage == "windows-1252"
    assert any("windows-1252" in m for m in table.avertissements)


def test_utf8_avec_bom(tmp_path):
    chemin = tmp_path / "a.csv"
    chemin.write_bytes("﻿durée;F\n0;1\n1;2\n".encode("utf-8"))
    assert hc.lire_source(chemin).colonnes == ["durée", "F"]


def test_notation_fortran(tmp_path):
    table = hc.lire_source(ecrire(tmp_path / "a.csv", "a;b\n1.0D+00;2.5D-01\n2.0D+00;3.0D-01\n"))
    assert table.valeurs[0].tolist() == [1.0, 0.25]


def test_reglages_imposes_par_l_appelant(tmp_path):
    """T3 : une décimale imposée l'emporte sur la détection, et ses effets se voient."""
    chemin = ecrire(tmp_path / "a.csv", "a;b\n1,5;2\n2,5;3\n")
    assert hc.lire_source(chemin).decimale == ","
    table = hc.lire_source(chemin, separateur=";", decimale=".")
    assert table.decimale == "."
    assert table.cellules_illisibles == 2        # « 1,5 » n'est pas lisible avec « . »


def test_colonne_unique(tmp_path):
    """Cas limite : un fichier d'une seule colonne reste lisible."""
    table = hc.lire_source(ecrire(tmp_path / "a.csv", "force\n1.5\n2.5\n3.5\n"))
    assert table.colonnes == ["force"]
    assert table.separateur is None


def test_noms_en_double_conserves(tmp_path):
    """Les doublons ne sont pas renommés : T4 les traite par la position."""
    table = hc.lire_source(ecrire(tmp_path / "a.csv", "t;F;F\n0;1;2\n1;2;3\n"))
    assert table.colonnes == ["t", "F", "F"]


def test_fichier_vide_refuse(tmp_path):
    with pytest.raises(ErreurCourbes, match="vide"):
        hc.lire_source(ecrire(tmp_path / "a.csv", "\n\n"))


def test_fichier_sans_nombre_refuse(tmp_path):
    with pytest.raises(ErreurCourbes, match="Aucune ligne"):
        hc.lire_source(ecrire(tmp_path / "a.csv", "a;b\nc;d\n"))


def test_fichier_absent(tmp_path):
    with pytest.raises(ErreurCourbes, match="introuvable"):
        hc.lire_source(tmp_path / "rien.csv")


def test_xls_refuse_avec_explication(tmp_path):
    chemin = tmp_path / "ancien.xls"
    chemin.write_bytes(b"\xd0\xcf\x11\xe0")
    with pytest.raises(ErreurCourbes, match="xlsx"):
        hc.lire_source(chemin)


def test_jeu_essai_reel_th_to_csv():
    """Extrait réel de th_to_csv, s'il a été déposé (voir l'en-tête)."""
    dossier = Path(__file__).resolve().parents[1] / "jeux_essai" / "courbes"
    extraits = sorted(dossier.glob("*.csv")) if dossier.is_dir() else []
    if not extraits:
        pytest.skip("aucun extrait réel dans jeux_essai/courbes/")
    for extrait in extraits:
        table = hc.lire_source(extrait)
        assert table.nombre_lignes > 0 and len(table.colonnes) >= 2, extrait.name


# =============================================================================
# Lecture des xlsx
# =============================================================================

try:
    import openpyxl
except ImportError:  # le reste du fichier doit rester testable sans openpyxl
    openpyxl = None
avec_openpyxl = pytest.mark.skipif(openpyxl is None, reason="openpyxl non installé")


def classeur(chemin: Path, feuilles: dict[str, list[list]]) -> Path:
    livre = openpyxl.Workbook()
    livre.remove(livre.active)
    for nom, lignes in feuilles.items():
        feuille = livre.create_sheet(nom)
        for ligne in lignes:
            feuille.append(ligne)
    livre.save(chemin)
    return chemin


@avec_openpyxl
def test_xlsx_premiere_feuille_par_defaut(tmp_path):
    chemin = classeur(tmp_path / "a.xlsx", {
        "mesures": [["Essai 1"], [], ["t", "F"], [0, 1.5], [1, 2.5]],
        "autre": [["x"], [1], [2]],
    })
    table = hc.lire_source(chemin)
    assert table.feuille == "mesures"
    assert table.feuilles == ["mesures", "autre"]
    assert table.colonnes == ["t", "F"]
    assert table.valeurs.tolist() == [[0.0, 1.5], [1.0, 2.5]]


@avec_openpyxl
def test_xlsx_feuille_choisie(tmp_path):
    chemin = classeur(tmp_path / "a.xlsx", {"a": [["x"], [1], [2]], "b": [["y", "z"], [3, 4], [5, 6]]})
    assert hc.lire_source(chemin, feuille="b").colonnes == ["y", "z"]


@avec_openpyxl
def test_xlsx_feuille_absente(tmp_path):
    chemin = classeur(tmp_path / "a.xlsx", {"a": [[1], [2]]})
    with pytest.raises(ErreurCourbes, match="absente"):
        hc.lire_source(chemin, feuille="zz")


@avec_openpyxl
def test_xlsx_nombres_saisis_en_texte_et_lignes_courtes(tmp_path):
    """Nombres stockés comme texte (« 1,5 ») et cellule vide en fin de ligne."""
    chemin = classeur(tmp_path / "a.xlsx", {"f": [["t", "F", "G"], ["0", "1,5", 2],
                                                 ["1", "2,5"], ["2", "3,5", 4]]})
    table = hc.lire_source(chemin)
    assert table.decimale == ","
    assert table.valeurs[0, 1] == 1.5
    assert math.isnan(table.valeurs[1, 2])


@avec_openpyxl
def test_xlsx_booleens_et_dates_non_convertis(tmp_path):
    from datetime import datetime
    chemin = classeur(tmp_path / "a.xlsx", {"f": [["t", "d"], [0, datetime(2026, 1, 1)],
                                                 [1, datetime(2026, 1, 2)], [2, 3]]})
    table = hc.lire_source(chemin)
    assert math.isnan(table.valeurs[0, 1])
    assert any("date" in m for m in table.avertissements)


# =============================================================================
# Résolution des colonnes (T4)
# =============================================================================

def table_simple(colonnes, valeurs=None) -> hc.Table:
    valeurs = valeurs if valeurs is not None else [[float(i) for i in range(len(colonnes))]] * 3
    return hc.Table(chemin=Path("essai.csv"), colonnes=list(colonnes),
                    valeurs=np.array(valeurs, dtype=float))


def test_meme_nom_meme_place():
    assert hc.resoudre_colonne(table_simple(["t", "F"]), RefColonne("F", 1)) == (1, "")


def test_colonne_deplacee_retrouvee_avec_avertissement():
    indice, message = hc.resoudre_colonne(table_simple(["t", "G", "F"]), RefColonne("F", 1))
    assert indice == 2
    assert "changé de place" in message


def test_colonne_disparue_refusee_sans_repli_sur_la_position():
    """Le cas que T4 interdit : la colonne 1 existe, mais ce n'est plus « F »."""
    with pytest.raises(ErreurCourbes, match="introuvable"):
        hc.resoudre_colonne(table_simple(["t", "G"]), RefColonne("F", 1))


def test_nom_ambigu_tranche_par_la_position():
    table = table_simple(["t", "F", "F"])
    assert hc.resoudre_colonne(table, RefColonne("F", 2))[0] == 2


def test_nom_ambigu_sans_position_valable_refuse():
    with pytest.raises(ErreurCourbes, match="Plusieurs"):
        hc.resoudre_colonne(table_simple(["F", "t", "F"]), RefColonne("F", 1))


def test_pseudo_colonne_numero_de_ligne():
    table = table_simple(["F"])
    assert hc.resoudre_colonne(table, RefColonne(hc.NOM_LIGNE, hc.INDICE_LIGNE))[0] == -1
    assert hc.valeurs_colonne(table, -1).tolist() == [1.0, 2.0, 3.0]


# =============================================================================
# Calcul des séries (T5)
# =============================================================================

def test_facteurs_et_decalages_apres_lecture():
    table = table_simple(["t", "F"], [[0, 10], [1, 20], [2, 30]])
    courbe = Courbe("s1", RefColonne("t", 0), RefColonne("F", 1),
                    facteur_x=1000.0, decalage_x=5.0, facteur_y=-0.001, decalage_y=1.0)
    serie = hc.calculer_courbe(courbe, table)
    assert serie.x.tolist() == [5.0, 1005.0, 2005.0]
    assert serie.y.tolist() == pytest.approx([0.99, 0.98, 0.97])
    # T5 : la table n'a pas bougé.
    assert table.valeurs[:, 1].tolist() == [10.0, 20.0, 30.0]


def test_points_incomplets_ecartes_et_signales():
    table = table_simple(["t", "F"], [[0, 1], [1, math.nan], [2, 3]])
    serie = hc.calculer_courbe(Courbe("s1", RefColonne("t", 0), RefColonne("F", 1)), table)
    assert len(serie.x) == 2
    assert any("écartés" in m for m in serie.avertissements)


def test_moins_de_deux_points_refuse():
    table = table_simple(["t", "F"], [[0, 1], [1, math.nan]])
    with pytest.raises(ErreurCourbes, match="deux points"):
        hc.calculer_courbe(Courbe("s1", RefColonne("t", 0), RefColonne("F", 1)), table)


def test_libelle_par_defaut_nom_de_colonne_et_fichier():
    modele = Modele()
    source = modele.ajouter_source(Path("mur.csv"))
    table = table_simple(["t", "F"])
    serie = hc.calculer_courbe(Courbe(source.identifiant, RefColonne("t", 0),
                                      RefColonne("F", 1)), table, source=source)
    assert serie.libelle == "F (mur.csv)"


def test_calculer_explique_chaque_courbe_absente():
    """W4 côté logique : une courbe non tracée produit toujours un message."""
    modele = Modele()
    s1 = modele.ajouter_source(Path("a.csv"))
    s2 = modele.ajouter_source(Path("b.csv"))
    modele.courbes = [
        Courbe(s1.identifiant, RefColonne("t", 0), RefColonne("F", 1), libelle="bonne"),
        Courbe(s1.identifiant, RefColonne("t", 0), RefColonne("Z", 1), libelle="colonne perdue"),
        Courbe(s2.identifiant, RefColonne("t", 0), RefColonne("F", 1), libelle="non lue"),
        Courbe(s1.identifiant, RefColonne("t", 0), RefColonne("F", 1), visible=False),
    ]
    series, messages = hc.calculer(modele, {s1.identifiant: table_simple(["t", "F"])})
    assert [s.libelle for s in series] == ["bonne"]
    assert any("colonne perdue" in m and "introuvable" in m for m in messages)
    assert any("non lue" in m and "pas chargé" in m for m in messages)


# =============================================================================
# Filtre CFC (T6)
# =============================================================================

def sinus(frequence: float, duree: float = 0.2, echantillonnage: float = 20000.0):
    t = np.arange(0.0, duree, 1.0 / echantillonnage)
    return t, np.sin(2 * math.pi * frequence * t)


def test_gain_statique_unitaire():
    """Un signal constant traverse le filtre sans changer (gain 1 à fréquence nulle)."""
    t = np.arange(0, 0.1, 1e-4)
    _, y, _ = hc.filtrer_cfc(t, np.full_like(t, 7.5), 60)
    assert np.allclose(y, 7.5, atol=1e-9)


def test_basse_frequence_conservee():
    t, y = sinus(10.0)
    _, filtre, _ = hc.filtrer_cfc(t, y, 180)
    milieu = slice(len(t) // 4, 3 * len(t) // 4)
    assert np.max(np.abs(filtre[milieu])) == pytest.approx(1.0, abs=0.02)


def test_haute_frequence_attenuee():
    t, y = sinus(2000.0)
    _, filtre, _ = hc.filtrer_cfc(t, y, 60)
    milieu = slice(len(t) // 4, 3 * len(t) // 4)
    assert np.max(np.abs(filtre[milieu])) < 0.01


def test_sans_dephasage():
    """Aller-retour : le pic filtré reste à la même date que le pic d'origine."""
    t = np.arange(0, 0.1, 1e-5)
    y = np.exp(-((t - 0.05) / 0.005) ** 2)
    _, filtre, _ = hc.filtrer_cfc(t, y, 180)
    assert abs(t[np.argmax(filtre)] - 0.05) < 2e-5


def test_temps_en_millisecondes():
    """Même signal, temps en ms avec temps_en_s = 1e-3 : même résultat."""
    t, y = sinus(10.0)
    _, en_s, _ = hc.filtrer_cfc(t, y, 180)
    t_ms, en_ms, _ = hc.filtrer_cfc(t * 1000.0, y, 180, temps_en_s=1e-3)
    assert np.allclose(en_s, en_ms)
    assert np.allclose(t_ms, t * 1000.0)


def test_pas_irregulier_reechantillonne_et_signale():
    t = np.cumsum(np.r_[0.0, np.full(500, 1e-4), np.full(500, 2e-4)])
    _, _, messages = hc.filtrer_cfc(t, np.sin(t * 50), 60)
    assert any("rééchantillonné" in m for m in messages)


def test_temps_non_croissant_refuse():
    with pytest.raises(ErreurCourbes, match="croissante"):
        hc.filtrer_cfc(np.array([0.0, 1.0, 1.0, 2.0]), np.zeros(4), 60)


def test_echantillonnage_insuffisant_refuse():
    """Cas limite : 200 Hz d'échantillonnage pour un CFC 60 (limite 249 Hz)."""
    t = np.arange(0, 1, 1 / 200.0)
    with pytest.raises(ErreurCourbes, match="impossible"):
        hc.filtrer_cfc(t, np.zeros_like(t), 60)


def test_echantillonnage_faible_signale():
    t = np.arange(0, 1, 1 / 400.0)
    _, _, messages = hc.filtrer_cfc(t, np.zeros_like(t), 60)
    assert any("faible" in m for m in messages)


def test_cfc_dans_le_calcul_avant_les_facteurs():
    """T5 : facteur appliqué APRES le filtre. Constante 2, facteur 3 → 6."""
    t = np.arange(0, 0.05, 1e-4)
    table = table_simple(["t", "F"], np.c_[t, np.full_like(t, 2.0)])
    courbe = Courbe("s1", RefColonne("t", 0), RefColonne("F", 1), cfc=60, facteur_y=3.0)
    assert np.allclose(hc.calculer_courbe(courbe, table).y, 6.0)


# =============================================================================
# Modèles (T7, T8)
# =============================================================================

def modele_exemple(source_chemin: Path) -> Modele:
    modele = Modele()
    modele.titre = "Effort sur le mur"       # titre du graphe actif (T15)
    modele.axe_x.libelle = "temps [ms]"
    modele.axe_y.minimum = 0.0
    source = modele.ajouter_source(source_chemin)
    source.separateur = ";"
    modele.courbes.append(Courbe(source.identifiant, RefColonne("t", 0), RefColonne("F", 1),
                                 libelle="F mur", cfc=180, temps_en_s=1e-3, couleur="red"))
    return modele


def test_aller_retour_modele(tmp_path):
    modele = modele_exemple(tmp_path / "resultats" / "mur.csv")
    texte = hc.modele_vers_texte(modele, tmp_path)
    relu = hc.texte_vers_modele(texte, tmp_path)
    assert not relu.autonome
    assert relu.modele == modele


def test_chemin_relatif_au_dossier_du_modele(tmp_path):
    """T7 : le modèle déplacé avec son étude retrouve ses sources."""
    modele = modele_exemple(tmp_path / "etude" / "resultats" / "mur.csv")
    objet = json.loads(hc.modele_vers_texte(modele, tmp_path / "etude"))
    assert objet["sources"][0]["chemin"] == "resultats/mur.csv"
    ailleurs = tmp_path / "copie" / "etude"
    relu = hc.texte_vers_modele(json.dumps(objet), ailleurs)
    assert relu.modele.sources[0].chemin == ailleurs / "resultats" / "mur.csv"


def test_source_dans_un_dossier_voisin(tmp_path):
    modele = modele_exemple(tmp_path / "essais" / "mesure.csv")
    objet = json.loads(hc.modele_vers_texte(modele, tmp_path / "etude"))
    assert objet["sources"][0]["chemin"] == "../essais/mesure.csv"


def test_signature_absente_refusee():
    with pytest.raises(ErreurCourbes, match="signature"):
        hc.texte_vers_modele('{"titre": "x"}', None)


def test_version_plus_recente_refusee():
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": hc.VERSION_FORMAT + 1})
    with pytest.raises(ErreurCourbes, match="plus récente"):
        hc.texte_vers_modele(texte, None)


def test_json_invalide_refuse():
    with pytest.raises(ErreurCourbes, match="JSON"):
        hc.texte_vers_modele("{pas du json", None)


def test_mauvais_type_refuse_avec_la_cle():
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 1, "grille": "oui"})
    with pytest.raises(ErreurCourbes, match="grille"):
        hc.texte_vers_modele(texte, None)


def test_modele_minimal_ecrit_a_la_main():
    """Cas limite : seules les clés obligatoires, tout le reste par défaut."""
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 1})
    ouvert = hc.texte_vers_modele(texte, None)
    assert ouvert.modele.courbes == [] and ouvert.modele.grille is True


def test_courbe_vers_source_inconnue_refusee():
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 1, "courbes": [
        {"source": "s9", "x": {"nom": "t", "indice": 0}, "y": {"nom": "F", "indice": 1}}]})
    with pytest.raises(ErreurCourbes, match="source inconnue"):
        hc.texte_vers_modele(texte, None)


def test_est_texte_modele():
    assert hc.est_texte_modele(json.dumps({"format": hc.FORMAT_MODELE}))
    assert not hc.est_texte_modele("temps;force\n0;1\n")
    assert not hc.est_texte_modele("[1, 2]")


def test_ouvrir_modele_depuis_le_disque(tmp_path):
    modele = modele_exemple(tmp_path / "mur.csv")
    chemin = tmp_path / f"m{hc.EXTENSION_MODELE}"
    chemin.write_bytes(hc.octets_modele(modele, chemin))
    assert hc.ouvrir_modele(chemin).modele.sources[0].chemin == tmp_path / "mur.csv"


def test_retirer_une_source_retire_ses_courbes(tmp_path):
    modele = modele_exemple(tmp_path / "mur.csv")
    assert modele.retirer_source("s1") == 1
    assert modele.sources == [] and modele.courbes == []


def test_identifiants_de_source_jamais_reutilises_pendant_l_usage():
    modele = Modele()
    a = modele.ajouter_source(Path("a.csv"))
    b = modele.ajouter_source(Path("b.csv"))
    assert (a.identifiant, b.identifiant) == ("s1", "s2")


# =============================================================================
# Export autonome (T9)
# =============================================================================

def test_export_autonome_se_rouvre_sans_les_sources(tmp_path):
    source = ecrire(tmp_path / "mur.csv", "t;inutile;F\n0;9;1\n1;9;2\n2;9;3\n")
    modele = Modele()
    s = modele.ajouter_source(source)
    modele.courbes.append(Courbe(s.identifiant, RefColonne("t", 0), RefColonne("F", 2),
                                 facteur_y=2.0))
    table = hc.lire_source(source)
    chemin = tmp_path / f"export{hc.EXTENSION_MODELE}"
    chemin.write_bytes(hc.octets_export_autonome(modele, {s.identifiant: table}, chemin))
    source.unlink()                              # la source disparaît

    ouvert = hc.ouvrir_modele(chemin)
    assert ouvert.autonome
    integree = ouvert.tables_integrees[s.identifiant]
    assert integree.colonnes == ["t", "F"]       # seules les colonnes utilisées
    assert ouvert.modele.courbes[0].y == RefColonne("F", 1)   # renumérotée
    serie = hc.calculer_courbe(ouvert.modele.courbes[0], integree)
    assert serie.y.tolist() == [2.0, 4.0, 6.0]   # données BRUTES, facteur rejoué


def test_export_autonome_porte_l_empreinte(tmp_path):
    source = ecrire(tmp_path / "mur.csv", "t;F\n0;1\n1;2\n")
    modele = Modele()
    s = modele.ajouter_source(source)
    modele.courbes.append(Courbe(s.identifiant, RefColonne("t", 0), RefColonne("F", 1)))
    texte = hc.export_autonome_vers_texte(modele, {s.identifiant: hc.lire_source(source)}, tmp_path)
    origine = json.loads(texte)["donnees"][s.identifiant]["origine"]
    assert origine["sha256"] == hc.empreinte_fichier(source)["sha256"]
    assert origine["taille"] == source.stat().st_size


def test_export_autonome_nan_ecrit_null(tmp_path):
    """NaN n'est pas du JSON valide : il doit sortir en null et revenir en NaN."""
    source = ecrire(tmp_path / "a.csv", "t;F\n0;1\n1;x\n2;3\n")
    modele = Modele()
    s = modele.ajouter_source(source)
    modele.courbes.append(Courbe(s.identifiant, RefColonne("t", 0), RefColonne("F", 1)))
    texte = hc.export_autonome_vers_texte(modele, {s.identifiant: hc.lire_source(source)}, tmp_path)
    assert "NaN" not in texte
    relu = hc.texte_vers_modele(texte, tmp_path)
    assert math.isnan(relu.tables_integrees[s.identifiant].valeurs[1, 1])


def test_export_autonome_refuse_une_source_non_lue(tmp_path):
    modele = modele_exemple(tmp_path / "mur.csv")
    with pytest.raises(ErreurCourbes, match="pas chargé"):
        hc.export_autonome_vers_texte(modele, {}, tmp_path)


# =============================================================================
# Export CSV des séries tracées
# =============================================================================

def serie(libelle, x, y):
    return hc.SerieCalculee(rang=0, libelle=libelle, x=np.array(x, float), y=np.array(y, float))


def test_csv_cote_a_cote_longueurs_differentes():
    octets = hc.octets_csv([serie("A", [0, 1, 2], [1.5, 2, 3]), serie("B", [0], [9])])
    assert octets.startswith(b"\xef\xbb\xbf")                 # BOM pour Excel
    lignes = octets.decode("utf-8-sig").split("\r\n")
    assert lignes[0] == "A [X];A [Y];B [X];B [Y]"
    assert lignes[1] == "0,0;1,5;0,0;9,0"
    assert lignes[2] == "1,0;2,0;;"


def test_csv_point_decimal():
    octets = hc.octets_csv([serie("A", [0.5], [1])], separateur=",", decimale=".")
    assert octets.decode("utf-8-sig").split("\r\n")[1] == "0.5,1.0"


def test_csv_separateur_egal_decimale_refuse():
    with pytest.raises(ErreurCourbes, match="différents"):
        hc.octets_csv([serie("A", [0], [1])], separateur=",", decimale=",")


def test_csv_sans_serie_refuse():
    with pytest.raises(ErreurCourbes, match="Aucune"):
        hc.octets_csv([])


def test_reconnaissance_des_noms():
    assert hc.est_source_lisible(Path("a.CSV")) and hc.est_source_lisible(Path("b.xlsx"))
    assert not hc.est_source_lisible(Path("c.rad"))
    assert hc.est_nom_de_modele(Path("mur.courbes.json"))
    assert not hc.est_nom_de_modele(Path("mur.json"))


# =============================================================================
# Version 1.1 — traitements (T5)
# =============================================================================

def test_derivee_points_milieux_exacte_sur_une_parabole():
    """d(t²)/dt = 2t ; la différence entre deux points vaut 2t au milieu, exactement."""
    t = np.array([0.0, 1.0, 3.0, 4.0])            # pas irrégulier exprès
    x, y = hc.deriver(t, t ** 2, "milieux")
    assert x.tolist() == [0.5, 2.0, 3.5]
    assert y.tolist() == pytest.approx([1.0, 4.0, 7.0])


def test_derivee_d_une_impulsion_donne_la_force_moyenne():
    """Le cas de Louis : impulsion cumulée, la dérivée rend la force de chaque pas."""
    t = np.array([0.0, 1e-6, 2e-6, 3e-6])
    impulsion = np.array([0.0, 2e-6, 2e-6, 5e-6])  # forces 2, 0, 3
    _, force = hc.deriver(t, impulsion, "milieux")
    assert force.tolist() == pytest.approx([2.0, 0.0, 3.0])


def test_derivee_differences_centrees_garde_tous_les_points():
    t = np.linspace(0, 1, 11)
    x, y = hc.deriver(t, t ** 2, "centrees")
    assert len(x) == 11
    assert y[1:-1] == pytest.approx(2 * t[1:-1])


def test_derivee_refuse_un_x_non_croissant():
    with pytest.raises(ErreurCourbes, match="strictement croissant"):
        hc.deriver(np.array([0.0, 1.0, 1.0]), np.zeros(3))


def test_derivee_methode_inconnue():
    with pytest.raises(ErreurCourbes, match="inconnue"):
        hc.deriver(np.array([0.0, 1.0]), np.zeros(2), "spline")


def test_integrale_trapezes_nulle_au_depart():
    t = np.array([0.0, 1.0, 2.0])
    _, y = hc.integrer(t, np.array([2.0, 2.0, 4.0]))
    assert y.tolist() == [0.0, 2.0, 5.0]


def test_integrale_puis_derivee_redonne_le_signal():
    t = np.linspace(0, 1, 101)
    signal = np.sin(3 * t)
    x, integrale = hc.integrer(t, signal)
    xm, retour = hc.deriver(x, integrale, "milieux")
    assert retour == pytest.approx((signal[1:] + signal[:-1]) / 2)


def test_integrale_le_long_d_un_chemin_qui_revient():
    """Cas limite : X non monotone (force en fonction d'un déplacement qui
    revient en arrière). Aller puis retour à force constante : travail nul."""
    x = np.array([0.0, 1.0, 2.0, 1.0, 0.0])
    _, travail = hc.integrer(x, np.full(5, 3.0))
    assert travail[2] == 6.0 and travail[-1] == 0.0


def test_moyenne_glissante_centree():
    x = np.arange(6, dtype=float)
    y = np.array([0.0, 0.0, 3.0, 0.0, 0.0, 0.0])
    xm, ym = hc.moyenne_glissante(x, y, 3)
    assert xm.tolist() == pytest.approx([1.0, 2.0, 3.0, 4.0])
    assert ym.tolist() == pytest.approx([1.0, 1.0, 1.0, 0.0])


def test_moyenne_glissante_trop_large_refusee():
    with pytest.raises(ErreurCourbes, match="Moyenne glissante"):
        hc.moyenne_glissante(np.arange(3.0), np.arange(3.0), 5)


def test_ordre_fixe_derivee_avant_les_facteurs():
    """T5 : le facteur sur X (s → ms) est appliqué APRES la dérivée. Sinon la
    force serait divisée par 1000 sans aucun message."""
    t = np.array([0.0, 1.0, 2.0])                 # secondes
    courbe = Courbe(operation=hc.OPERATION_DERIVEE, facteur_x=1000.0)
    x, y, _ = hc.appliquer_traitement(t, 5.0 * t, courbe)
    assert y.tolist() == pytest.approx([5.0, 5.0])  # et non 0,005
    assert x.tolist() == [500.0, 1500.0]


def test_remise_a_zero_puis_valeur_absolue_puis_facteur():
    courbe = Courbe(remise_a_zero=True, valeur_absolue=True, facteur_y=2.0)
    _, y, _ = hc.appliquer_traitement(np.arange(3.0), np.array([5.0, 3.0, 8.0]), courbe)
    assert y.tolist() == [0.0, 4.0, 6.0]


def test_traitement_ne_modifie_pas_les_tableaux_recus():
    x, y = np.arange(4.0), np.array([1.0, 2.0, 4.0, 7.0])
    hc.appliquer_traitement(x, y, Courbe(operation=hc.OPERATION_INTEGRALE,
                                          remise_a_zero=True, valeur_absolue=True))
    assert y.tolist() == [1.0, 2.0, 4.0, 7.0]


def test_resume_du_traitement_dans_l_ordre():
    courbe = Courbe(operation=hc.OPERATION_DERIVEE, cfc=180, moyenne_glissante=5,
                    facteur_y=0.001)
    assert hc.resume_traitement(courbe) == \
        "dérivée (points milieux) → CFC 180 (Butterworth passe-bas, −3 dB ≈ 300 Hz) " \
        "→ moyenne sur 5 pts → Y × 0.001"
    assert hc.resume_traitement(Courbe()) == "—"


def test_methodes_de_derivee_identiques_a_hub_reglages():
    """La liste est recopiée dans hub_reglages pour qu'il n'importe pas numpy."""
    from coeur import hub_reglages
    assert tuple(hub_reglages.METHODES_DERIVEE) == hc.METHODES_DERIVEE


# =============================================================================
# Version 1.1 — courbes calculées (T10)
# =============================================================================

def modele_deux_colonnes(tmp_path, lignes="t;A;B\n0;1;10\n1;2;20\n2;3;30\n3;4;40\n"):
    source = ecrire(tmp_path / "a.csv", lignes)
    modele = Modele()
    s = modele.ajouter_source(source)
    ca = modele.ajouter_courbe(Courbe(s.identifiant, RefColonne("t", 0), RefColonne("A", 1),
                                      libelle="A"))
    cb = modele.ajouter_courbe(Courbe(s.identifiant, RefColonne("t", 0), RefColonne("B", 2),
                                      libelle="B"))
    return modele, {s.identifiant: hc.lire_source(source)}, ca, cb


@pytest.mark.parametrize("operateur, attendu", [
    ("+", [11.0, 22.0, 33.0, 44.0]), ("-", [-9.0, -18.0, -27.0, -36.0]),
    ("*", [10.0, 40.0, 90.0, 160.0]), ("/", [0.1, 0.1, 0.1, 0.1]),
])
def test_operations_entre_courbes(tmp_path, operateur, attendu):
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path)
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant,
                                 b=cb.identifiant, operateur=operateur))
    series, messages = hc.calculer(modele, tables)
    assert series[2].y.tolist() == pytest.approx(attendu)
    assert series[2].libelle == f"A {hc.SYMBOLES_OPERATEURS[operateur]} B"


def test_division_par_zero_ecarte_le_point(tmp_path):
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path, "t;A;B\n0;1;0\n1;2;1\n2;3;2\n3;4;4\n")
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant,
                                 b=cb.identifiant, operateur="/"))
    series, messages = hc.calculer(modele, tables)
    assert series[2].x.tolist() == [1.0, 2.0, 3.0]
    assert any("division par zéro" in m for m in messages)


def test_combinaison_sur_les_courbes_tracees_et_interpolee(tmp_path):
    """T10 : B (traitée, × 2) est interpolée sur les X de A ; les X de A hors de
    l'étendue de B sont écartés, et c'est dit."""
    sa = ecrire(tmp_path / "a.csv", "t;A\n0;1\n1;1\n2;1\n3;1\n")
    sb = ecrire(tmp_path / "b.csv", "t;B\n0.5;0\n2.5;2\n")
    modele = Modele()
    s1, s2 = modele.ajouter_source(sa), modele.ajouter_source(sb)
    ca = modele.ajouter_courbe(Courbe(s1.identifiant, RefColonne("t", 0), RefColonne("A", 1)))
    cb = modele.ajouter_courbe(Courbe(s2.identifiant, RefColonne("t", 0), RefColonne("B", 1),
                                      facteur_y=2.0))
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant,
                                 b=cb.identifiant, operateur="+"))
    tables = {s1.identifiant: hc.lire_source(sa), s2.identifiant: hc.lire_source(sb)}
    series, messages = hc.calculer(modele, tables)
    assert series[2].x.tolist() == [1.0, 2.0]
    assert series[2].y.tolist() == pytest.approx([2.0, 4.0])   # 1 + 2×0.5, 1 + 2×1.5
    assert any("hors de l'étendue" in m for m in messages)


def test_courbe_croisee_force_deplacement_et_travail(tmp_path):
    """Y de B en fonction du Y de A, puis intégrale : le travail de la force."""
    modele, tables, ca, cb = modele_deux_colonnes(
        tmp_path, "t;A;B\n0;0;5\n1;1;5\n2;2;5\n3;3;5\n")
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_CROISEE, a=ca.identifiant,
                                 b=cb.identifiant, operation=hc.OPERATION_INTEGRALE))
    series, _ = hc.calculer(modele, tables)
    assert series[2].x.tolist() == [0.0, 1.0, 2.0, 3.0]
    assert series[2].y.tolist() == [0.0, 5.0, 10.0, 15.0]
    assert series[2].libelle == "B = f(A)"


def test_facteurs_x_differents_signales(tmp_path):
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path)
    cb.facteur_x = 1000.0
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant, b=cb.identifiant))
    _, messages = hc.calculer(modele, tables)
    assert any("même unité" in m for m in messages)


def test_b_non_croissante_refusee(tmp_path):
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path, "t;A;B\n0;1;1\n1;2;2\n0.5;3;3\n")
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant,
                                 b=cb.identifiant, libelle="somme"))
    _, messages = hc.calculer(modele, tables)
    assert any("somme" in m and "strictement croissants" in m for m in messages)


def test_reference_circulaire_signalee(tmp_path):
    modele, tables, ca, _ = modele_deux_colonnes(tmp_path)
    c3 = modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant, b="c4",
                                      libelle="boucle"))
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=c3.identifiant, b=ca.identifiant))
    _, messages = hc.calculer(modele, tables)
    assert any("boucle" in m and "circulaire" in m for m in messages)


def test_courbe_masquee_calculee_si_utilisee(tmp_path):
    """T10 : on peut masquer l'impulsion et ne montrer que la force dérivée."""
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path)
    ca.visible = cb.visible = False
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant, b=cb.identifiant))
    series, messages = hc.calculer(modele, tables)
    assert len(series) == 1 and messages == []


def test_erreur_d_une_dependance_nommee(tmp_path):
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path)
    cb.y = RefColonne("disparue", 2)
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant,
                                 b=cb.identifiant, libelle="somme"))
    _, messages = hc.calculer(modele, tables)
    assert any("somme" in m and "courbe B" in m and "introuvable" in m for m in messages)


def test_retirer_une_courbe_retire_ses_dependants(tmp_path):
    modele, _, ca, cb = modele_deux_colonnes(tmp_path)
    c3 = modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant, b=cb.identifiant))
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_CROISEE, a=c3.identifiant, b=cb.identifiant))
    assert modele.dependants({ca.identifiant}) == {"c3", "c4"}
    assert modele.retirer_courbes({ca.identifiant}) == 3
    assert [c.identifiant for c in modele.courbes] == [cb.identifiant]


def test_resume_de_la_definition(tmp_path):
    modele, _, ca, _ = modele_deux_colonnes(tmp_path)
    assert hc.resume_definition(ca, modele) == "a.csv : t → A"
    assert hc.resume_definition(Courbe(nature=hc.NATURE_OPERATION, a="c1", b="c2",
                                       operateur="/"), modele) == "c1 ÷ c2"


# =============================================================================
# Version 1.1 — format 2, lecture du format 1, méthode par courbe (T11)
# =============================================================================

def test_aller_retour_avec_courbe_calculee(tmp_path):
    modele, _, ca, cb = modele_deux_colonnes(tmp_path)
    ca.operation, ca.methode_derivee, ca.moyenne_glissante = hc.OPERATION_DERIVEE, "centrees", 3
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_CROISEE, a=ca.identifiant, b=cb.identifiant,
                                 valeur_absolue=True, remise_a_zero=True))
    texte = hc.modele_vers_texte(modele, tmp_path)
    assert json.loads(texte)["version_format"] == hc.VERSION_FORMAT
    assert hc.texte_vers_modele(texte, tmp_path).modele == modele


def test_lecture_d_un_modele_au_format_1():
    """Un modèle écrit par la version 1.0 s'ouvre : courbes c1, c2… de nature
    « colonnes », sans opération, avec le filtre et les facteurs d'origine."""
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 1,
                        "sources": [{"id": "s1", "chemin": "a.csv"}],
                        "courbes": [{"source": "s1", "x": {"nom": "t", "indice": 0},
                                     "y": {"nom": "F", "indice": 1}, "cfc": 60,
                                     "facteur_y": 2.0}]})
    courbe = hc.texte_vers_modele(texte, None).modele.courbes[0]
    assert (courbe.identifiant, courbe.nature, courbe.operation) == ("c1", "colonnes", "aucune")
    assert courbe.cfc == 60 and courbe.facteur_y == 2.0


def test_methode_de_derivee_enregistree_dans_la_courbe(tmp_path):
    """T11 : la méthode voyage avec la courbe, pas avec la préférence du poste."""
    modele, _, ca, _ = modele_deux_colonnes(tmp_path)
    ca.operation, ca.methode_derivee = hc.OPERATION_DERIVEE, "centrees"
    relu = hc.texte_vers_modele(hc.modele_vers_texte(modele, tmp_path), tmp_path).modele
    assert relu.courbe(ca.identifiant).methode_derivee == "centrees"


@pytest.mark.parametrize("modification, motif", [
    ({"nature": "polaire"}, "nature"),
    ({"nature": "operation", "a": "c1", "b": "c9"}, "inconnue"),
    ({"nature": "operation", "a": "c1", "b": "c1", "operateur": "^"}, "opérateur"),
    ({"operation": "laplacien"}, "opération"),
    ({"methode_derivee": "spline"}, "méthode"),
    ({"moyenne_glissante": -2}, "négative"),
])
def test_courbe_invalide_refusee(modification, motif):
    courbe = {"id": "c1", "source": "s1", "x": {"nom": "t", "indice": 0},
              "y": {"nom": "F", "indice": 1}}
    autre = {"id": "c2", "source": "s1", "x": {"nom": "t", "indice": 0},
             "y": {"nom": "F", "indice": 1}, **modification}
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 2,
                        "sources": [{"id": "s1", "chemin": "a.csv"}], "courbes": [courbe, autre]})
    with pytest.raises(ErreurCourbes, match=motif):
        hc.texte_vers_modele(texte, None)


def test_identifiant_de_courbe_repete_refuse():
    courbe = {"id": "c1", "source": "s1", "x": {"nom": "t", "indice": 0},
              "y": {"nom": "F", "indice": 1}}
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 2,
                        "sources": [{"id": "s1", "chemin": "a.csv"}], "courbes": [courbe, courbe]})
    with pytest.raises(ErreurCourbes, match="répété"):
        hc.texte_vers_modele(texte, None)


def test_export_autonome_avec_courbe_calculee(tmp_path):
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path)
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=ca.identifiant,
                                 b=cb.identifiant, operateur="*"))
    chemin = tmp_path / f"fige{hc.EXTENSION_MODELE}"
    chemin.write_bytes(hc.octets_export_autonome(modele, tables, chemin))
    (tmp_path / "a.csv").unlink()
    ouvert = hc.ouvrir_modele(chemin)
    series, _ = hc.calculer(ouvert.modele, ouvert.tables_integrees)
    assert series[2].y.tolist() == [10.0, 40.0, 90.0, 160.0]


# =============================================================================
# Version 1.1 — fichier réel de th_to_csv (jeux_essai/courbes/)
# =============================================================================

REEL = Path(__file__).resolve().parents[1] / "jeux_essai" / "courbes" / "SIR-XT01_Recale1.csv"
avec_reel = pytest.mark.skipif(not REEL.is_file(), reason="jeu d'essai réel absent")


@avec_reel
def test_reel_lecture_et_noms_de_colonnes():
    table = hc.lire_source(REEL)
    assert (table.nombre_lignes, len(table.colonnes)) == (4000, 59)
    assert table.separateur == "," and table.encodage == "windows-1252"
    assert table.colonnes[0] == "time"
    assert hc.nom_affiche(table.colonnes[47]) == \
        "Reaction mur (noeud principal RBODY) 52630 REACX 1ªS"


@avec_reel
def test_reel_derivee_de_l_impulsion_rearx():
    """Dérivée de l'impulsion REACX : force finie, une valeur par intervalle,
    et son intégrale redonne l'impulsion finale (à l'impulsion initiale près)."""
    table = hc.lire_source(REEL)
    t, impulsion = table.valeurs[:, 0], table.valeurs[:, 47]
    x, force = hc.deriver(t, impulsion, "milieux")
    assert len(force) == 3999 and np.all(np.isfinite(force))
    _, retour = hc.integrer(x, force)
    # L'intégrale des forces moyennes sur les points milieux n'est pas
    # exactement la somme des impulsions élémentaires, mais très proche.
    assert retour[-1] == pytest.approx(impulsion[-1] - impulsion[0], rel=0.05, abs=1e-6)


@avec_reel
def test_reel_force_filtree_avec_reechantillonnage_signale():
    table = hc.lire_source(REEL)
    courbe = Courbe("s1", RefColonne(table.colonnes[0], 0), RefColonne(table.colonnes[47], 47),
                    operation=hc.OPERATION_DERIVEE, cfc=1000)
    serie = hc.calculer_courbe(courbe, table)
    assert np.all(np.isfinite(serie.y))
    assert any("rééchantillonné" in m for m in serie.avertissements)


# =============================================================================
# Version 1.2 — plusieurs axes Y (T12), positions de légende (T13)
# =============================================================================

def test_axe_y1_toujours_present_et_axe_y_compatible():
    modele = Modele()
    assert [a.identifiant for a in modele.axes_y] == ["y1"]
    modele.axe_y.libelle = "force"                # usage de la version 1.1
    assert modele.axes_y[0].libelle == "force"


def test_ajouter_des_axes_jusqu_au_maximum():
    modele = Modele()
    ajoutes = [modele.ajouter_axe_y().identifiant for _ in range(hc.MAX_AXES_Y - 1)]
    assert ajoutes == ["y2", "y3", "y4"]
    assert modele.axe("y2").cote == "droite"
    with pytest.raises(ErreurCourbes, match="au plus"):
        modele.ajouter_axe_y()


def test_retirer_un_axe_ramene_ses_courbes_sur_y1():
    modele = Modele()
    modele.ajouter_axe_y()
    modele.ajouter_courbe(Courbe(axe="y2"))
    modele.ajouter_courbe(Courbe(axe="y1"))
    assert modele.retirer_axe_y("y2") == 1
    assert [c.axe for c in modele.courbes] == ["y1", "y1"]
    assert modele.axe("y2") is None


def test_l_axe_principal_ne_se_retire_pas():
    with pytest.raises(ErreurCourbes, match="principal"):
        Modele().retirer_axe_y("y1")


def test_l_axe_ne_change_pas_le_calcul(tmp_path):
    """T12 : l'axe est une affaire d'affichage ; la série est la même."""
    modele, tables, ca, cb = modele_deux_colonnes(tmp_path)
    avant, _ = hc.calculer(modele, tables)
    modele.ajouter_axe_y()
    cb.axe = "y2"
    apres, _ = hc.calculer(modele, tables)
    assert apres[1].y.tolist() == avant[1].y.tolist()
    assert (apres[0].axe, apres[1].axe) == ("y1", "y2")


def test_aller_retour_axes_et_legende(tmp_path):
    modele, _, ca, cb = modele_deux_colonnes(tmp_path)
    axe = modele.ajouter_axe_y()
    axe.libelle, axe.log, axe.minimum, axe.cote = "vitesse", True, 1.0, "gauche"
    cb.axe = axe.identifiant
    modele.position_legende = "dehors_dessous"
    texte = hc.modele_vers_texte(modele, tmp_path)
    assert json.loads(texte)["version_format"] == hc.VERSION_FORMAT
    assert hc.texte_vers_modele(texte, tmp_path).modele == modele


def test_modele_au_format_2_lu_avec_un_seul_axe():
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 2,
                        "axe_y": {"libelle": "force", "maximum": 10.0},
                        "sources": [{"id": "s1", "chemin": "a.csv"}],
                        "courbes": [{"id": "c1", "source": "s1", "x": {"nom": "t", "indice": 0},
                                     "y": {"nom": "F", "indice": 1}}]})
    modele = hc.texte_vers_modele(texte, None).modele
    assert [(a.identifiant, a.libelle, a.maximum) for a in modele.axes_y] == [("y1", "force", 10.0)]
    assert modele.courbes[0].axe == "y1"


@pytest.mark.parametrize("modification, motif", [
    ({"axes_y": [{"id": "y1"}, {"id": "y1"}]}, "répété"),
    ({"axes_y": [{"id": "y2"}]}, "premier axe"),
    ({"axes_y": [{"id": "y1", "cote": "haut"}]}, "côté"),
    ({"axes_y": [{"id": f"y{i}"} for i in range(1, 6)]}, "au plus"),
    ({"position_legende": "dans le coin"}, "position de légende"),
    ({"courbes": [{"id": "c1", "source": "s1", "x": {"nom": "t", "indice": 0},
                   "y": {"nom": "F", "indice": 1}, "axe": "y7"}]}, "axe Y inconnu"),
])
def test_axes_ou_legende_invalides_refuses(modification, motif):
    contenu = {"format": hc.FORMAT_MODELE, "version_format": 3,
               "sources": [{"id": "s1", "chemin": "a.csv"}], **modification}
    with pytest.raises(ErreurCourbes, match=motif):
        hc.texte_vers_modele(json.dumps(contenu), None)


# =============================================================================
# Version 1.3 — alignement des graduations sur y1 (T14)
# =============================================================================

GRADUATIONS_FORCE = [0.0, 500.0, 1000.0, 1500.0, 2000.0, 2500.0]


def hauteurs(bas, haut, graduations):
    return [(g - bas) / (haut - bas) for g in graduations]


def test_graduations_alignees_aux_memes_hauteurs():
    """Le cas de Louis : force de 0 à 2500 sur y1, impulsion de 0 à 1,31."""
    a = hc.aligner_axe(-125.0, 2625.0, GRADUATIONS_FORCE, 0.0, 1.31)
    assert a.pas == 0.25 and a.zero_aligne
    assert a.graduations == [0.0, 0.25, 0.5, 0.75, 1.0, 1.25]
    assert hauteurs(a.bas, a.haut, a.graduations) == pytest.approx(
        hauteurs(-125.0, 2625.0, GRADUATIONS_FORCE))
    assert a.bas <= 0.0 and a.haut >= 1.31


def test_plus_petit_pas_rond_qui_contient_les_donnees():
    a = hc.aligner_axe(-125.0, 2625.0, GRADUATIONS_FORCE, 13000.0, 14000.0)
    assert a.pas == 200.0 and not a.zero_aligne
    assert a.bas <= 13000.0 and a.haut >= 14000.0
    assert hauteurs(a.bas, a.haut, a.graduations) == pytest.approx(
        hauteurs(-125.0, 2625.0, GRADUATIONS_FORCE))


def test_zero_non_aligne_si_les_donnees_ne_le_contiennent_pas():
    """Aligner le zéro d'une énergie de 13 000 à 14 000 l'écraserait en haut du cadre."""
    a = hc.aligner_axe(-125.0, 2625.0, GRADUATIONS_FORCE, 13000.0, 14000.0, aligner_zero=True)
    assert not a.zero_aligne


def test_zero_aligne_avec_des_donnees_negatives():
    a = hc.aligner_axe(-1200.0, 1200.0, [-1000.0, -500.0, 0.0, 500.0, 1000.0], -3.0, 7.0)
    assert a.zero_aligne
    zero_y1 = (0.0 + 1200.0) / 2400.0
    assert (0.0 - a.bas) / (a.haut - a.bas) == pytest.approx(zero_y1)
    assert a.bas <= -3.0 and a.haut >= 7.0


def test_sans_alignement_du_zero_le_pas_peut_etre_plus_fin():
    avec = hc.aligner_axe(-1200.0, 1200.0, [-1000.0, -500.0, 0.0, 500.0, 1000.0], -3.0, 7.0)
    sans = hc.aligner_axe(-1200.0, 1200.0, [-1000.0, -500.0, 0.0, 500.0, 1000.0], -3.0, 7.0,
                          aligner_zero=False)
    assert sans.pas <= avec.pas and not sans.zero_aligne


def test_pas_d_arrondi_parasite_dans_les_graduations():
    a = hc.aligner_axe(0.0, 1.0, [0.0, 0.2, 0.4, 0.6, 0.8, 1.0], 0.0, 0.3)
    assert all(repr(g).count("0000000") == 0 for g in a.graduations)


def test_donnees_constantes():
    """Cas limite : une courbe plate (étendue nulle) reçoit quand même un axe."""
    a = hc.aligner_axe(-125.0, 2625.0, GRADUATIONS_FORCE, 5.0, 5.0)
    assert a is not None and a.bas < 5.0 < a.haut


@pytest.mark.parametrize("graduations, donnees", [
    ([0.0], (0.0, 1.0)),                         # une seule graduation
    (GRADUATIONS_FORCE, (float("nan"), 1.0)),    # données non finies
])
def test_alignement_impossible(graduations, donnees):
    assert hc.aligner_axe(-125.0, 2625.0, graduations, *donnees) is None


def test_pas_ronds():
    assert hc.pas_ronds(0.3, 6) == [0.5, 1.0, 2.0, 2.5, 5.0, 10.0]


def test_format_4_grille_et_zeros(tmp_path):
    modele, _, _, cb = modele_deux_colonnes(tmp_path)
    axe = modele.ajouter_axe_y()
    axe.grille = hc.GRILLE_POINTILLES
    modele.aligner_zeros = False
    texte = hc.modele_vers_texte(modele, tmp_path)
    relu = hc.texte_vers_modele(texte, tmp_path).modele
    assert relu.axe("y2").grille == "pointilles" and relu.aligner_zeros is False


def test_modele_au_format_3_ouvert_avec_l_alignement():
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 3,
                        "axes_y": [{"id": "y1"}, {"id": "y2", "cote": "droite"}]})
    modele = hc.texte_vers_modele(texte, None).modele
    assert modele.axe("y2").grille == "alignee" and modele.aligner_zeros is True


def test_grille_inconnue_refusee():
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 4,
                        "axes_y": [{"id": "y1"}, {"id": "y2", "grille": "hachuree"}]})
    with pytest.raises(ErreurCourbes, match="grille"):
        hc.texte_vers_modele(texte, None)


# =============================================================================
# Version 1.4 — filtre CFC décrit (W16)
# =============================================================================

def gain_cfc_complet(cfc: float, frequence: float, pas: float) -> float:
    """Gain en puissance du filtre CFC discret, deux passes (|H|⁴)."""
    a0, a1, a2, b1, b2 = hc.coefficients_cfc(cfc, pas)
    z = np.exp(-2j * math.pi * frequence * pas)
    h = (a0 + a1 * z + a2 * z ** 2) / (1 - b1 * z - b2 * z ** 2)
    return abs(h) ** 4


@pytest.mark.parametrize("cfc, attendu", [(60, 100.0), (180, 300.0), (600, 1000.0),
                                          (1000, 1667.0)])
def test_coupure_cfc_aux_valeurs_de_la_norme(cfc, attendu):
    coupure = hc.frequence_coupure_cfc(cfc)
    assert coupure == pytest.approx(attendu, rel=2e-3)
    # Le filtre discret réel, bien échantillonné, est à −3 dB à cette fréquence.
    assert gain_cfc_complet(cfc, coupure, 1e-5) == pytest.approx(0.5, abs=0.01)


def test_description_cfc_nomme_le_filtre():
    texte = hc.description_cfc(600)
    for morceau in ("Butterworth passe-bas", "4 pôles", "phase nulle", "1000 Hz"):
        assert morceau in texte
    assert hc.description_cfc(600, courte=True) == "Butterworth passe-bas, −3 dB ≈ 1000 Hz"


def test_texte_des_methodes():
    texte = hc.texte_methodes()
    for morceau in ("Butterworth passe-bas", "1000 Hz", "trapèzes", "Δf", hc.__version__):
        assert morceau in texte


# =============================================================================
# Version 1.4 — spectre (T16)
# =============================================================================

FE = 10_000.0      # Hz
N = 1000           # Δf = 10 Hz : 500 Hz tombe sur une raie


def sinusoide(amplitude=3.0, frequence=500.0, moyenne=1.0, nombre=N, fe=FE):
    x = np.arange(nombre) / fe
    return x, moyenne + amplitude * np.sin(2 * math.pi * frequence * x)


@pytest.mark.parametrize("fenetre", hc.FENETRES_FFT)
def test_amplitude_d_une_sinusoide_sur_une_raie(fenetre):
    x, y = sinusoide()
    f, a, messages = hc.spectre(x, y, fenetre=fenetre)
    raie = int(np.argmax(a))
    assert f[raie] == pytest.approx(500.0)
    assert a[raie] == pytest.approx(3.0, rel=1e-6)
    assert a[0] == pytest.approx(0.0, abs=1e-9)          # moyenne retirée
    assert "Δf = 10 Hz" in messages[0] and "1000 points" in messages[0]


def test_moyenne_gardee_si_demande():
    x, y = sinusoide()
    f, a, _ = hc.spectre(x, y, fenetre="rectangulaire", retrait_moyenne=False)
    assert a[0] == pytest.approx(1.0)


def test_flat_top_juste_entre_deux_raies():
    """505 Hz tombe entre deux raies : seule la flat top reste juste en amplitude."""
    x, y = sinusoide(frequence=505.0)
    _, a_flat, _ = hc.spectre(x, y, fenetre="flattop")
    _, a_hann, _ = hc.spectre(x, y, fenetre="hann")
    assert a_flat.max() == pytest.approx(3.0, rel=2e-3)
    assert a_hann.max() < 0.9 * 3.0


def test_dsp_egalite_de_parseval():
    rng = np.random.default_rng(1)
    x = np.arange(N) / FE
    y = rng.normal(size=N)
    f, p, _ = hc.spectre(x, y, grandeur=hc.GRANDEUR_DSP, fenetre="rectangulaire")
    assert float(np.sum(p) * (f[1] - f[0])) == pytest.approx(float(np.var(y)), rel=1e-9)


def test_dsp_identique_a_scipy():
    signal = pytest.importorskip("scipy.signal")
    x, y = sinusoide()
    y = y + np.random.default_rng(2).normal(scale=0.3, size=N)
    f, p, _ = hc.spectre(x, y, grandeur=hc.GRANDEUR_DSP, fenetre="hann")
    fs, ps = signal.periodogram(y, FE, window="hann", detrend="constant", scaling="density")
    assert f == pytest.approx(fs) and p == pytest.approx(ps, rel=1e-9, abs=1e-15)


@pytest.mark.parametrize("fenetre", ["hann", "hamming", "flattop"])
def test_fenetres_identiques_a_scipy(fenetre):
    signal = pytest.importorskip("scipy.signal")
    assert hc.fenetre_ponderation(fenetre, 64) == pytest.approx(
        signal.get_window(fenetre, 64), abs=1e-9)


def test_x_en_millisecondes():
    """temps_en_s convertit le X tracé en secondes : les fréquences restent en Hz."""
    x, y = sinusoide()
    f, a, _ = hc.spectre(x * 1000.0, y, temps_en_s=1e-3)
    assert f[int(np.argmax(a))] == pytest.approx(500.0)


def test_plage_analysee():
    x, y = sinusoide()
    f, _, messages = hc.spectre(x, y, debut=0.02, fin=0.0599)
    assert "400 points" in messages[0] and "Δf = 25 Hz" in messages[0]


def test_spectre_pas_irregulier_reechantillonne():
    x, y = sinusoide()
    x = x.copy()
    x[1::2] += 0.3 / FE                       # pas alternés : 0,13 et 0,07 ms
    _, _, messages = hc.spectre(x, y)
    assert any("rééchantillonné" in m for m in messages)


@pytest.mark.parametrize("options, morceau", [
    ({"debut": 0.05, "fin": 0.01}, "inversée"),
    ({"debut": 0.0, "fin": 0.0005}, "au moins"),
    ({"grandeur": "phase"}, "Grandeur"),
    ({"fenetre": "kaiser"}, "Fenêtre"),
])
def test_spectre_refuse(options, morceau):
    x, y = sinusoide()
    with pytest.raises(ErreurCourbes, match=morceau):
        hc.spectre(x, y, **options)


def test_spectre_x_non_croissant_refuse():
    x, y = sinusoide()
    with pytest.raises(ErreurCourbes, match="strictement croissant"):
        hc.spectre(x[::-1], y)


def modele_sinus(tmp_path, **options_spectre):
    x, y = sinusoide()
    lignes = ["t;y"] + [f"{float(a)!r};{float(b)!r}" for a, b in zip(x, y)]
    source = ecrire(tmp_path / "sinus.csv", "\n".join(lignes) + "\n")
    modele = Modele()
    s = modele.ajouter_source(source)
    signal = modele.ajouter_courbe(Courbe(s.identifiant, RefColonne("t", 0), RefColonne("y", 1),
                                          libelle="signal"))
    graphe = modele.ajouter_graphe("Spectre")
    spectre = modele.ajouter_courbe(Courbe(nature=hc.NATURE_SPECTRE, a=signal.identifiant,
                                           graphe=graphe.identifiant, **options_spectre))
    return modele, {s.identifiant: hc.lire_source(source)}, signal, spectre


def test_courbe_spectre_calculee_dans_son_graphe(tmp_path):
    modele, tables, signal, spectre = modele_sinus(tmp_path)
    series, messages = hc.calculer(modele, tables)
    s = next(s for s in series if s.identifiant == spectre.identifiant)
    assert s.graphe == "g2" and s.libelle == "Spectre de signal"
    assert s.y.max() == pytest.approx(3.0, rel=1e-6)
    assert any("[Spectre] « Spectre de signal » : spectre sur 1000 points" in m
               for m in messages)
    assert [x.identifiant for x in hc.series_du_graphe(series, "g1")] == [signal.identifiant]


def test_spectre_d_une_courbe_masquee(tmp_path):
    """T10 : une courbe masquée reste calculée si une courbe visible en dépend."""
    modele, tables, signal, spectre = modele_sinus(tmp_path)
    signal.visible = False
    series, _ = hc.calculer(modele, tables)
    assert [s.identifiant for s in series] == [spectre.identifiant]


def test_spectre_refuse_cfc_et_derivee_mais_accepte_la_moyenne(tmp_path):
    modele, tables, _, spectre = modele_sinus(tmp_path, cfc=60)
    series, messages = hc.calculer(modele, tables)
    assert len(series) == 1 and any("ne s'appliquent pas à un spectre" in m for m in messages)
    spectre.cfc = None
    spectre.moyenne_glissante = 3
    series, _ = hc.calculer(modele, tables)
    assert len(series) == 2


def test_combiner_spectre_et_courbe_en_temps_refuse(tmp_path):
    modele, tables, signal, spectre = modele_sinus(tmp_path)
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a=spectre.identifiant,
                                 b=signal.identifiant, libelle="mélange"))
    _, messages = hc.calculer(modele, tables)
    assert any("« mélange » non tracée" in m and "spectre" in m for m in messages)


def test_graphe_qui_melange_spectre_et_temps_signale(tmp_path):
    modele, tables, signal, spectre = modele_sinus(tmp_path)
    modele.deplacer_vers_graphe(spectre, "g1")
    _, messages = hc.calculer(modele, tables)
    assert any(m.startswith("Graphe 1 : spectres (X en Hz)") for m in messages)


def test_resume_d_un_spectre():
    courbe = Courbe(nature=hc.NATURE_SPECTRE, a="c1", fft_grandeur=hc.GRANDEUR_DSP,
                    fft_fenetre="flattop", fft_debut=1.0)
    assert hc.resume_definition(courbe, Modele()) == "DSP de c1 (flat top, X de 1 à fin)"


# =============================================================================
# Version 1.4 — plusieurs graphes (T15)
# =============================================================================

def test_mise_en_forme_du_graphe_actif():
    modele = Modele()
    modele.titre = "temps"
    g2 = modele.ajouter_graphe()
    assert g2.identifiant == "g2" and modele.titre == "temps"   # ajouter n'active pas
    modele.actif = "g2"
    modele.titre = "spectre"
    modele.export.dpi = 300
    assert modele.graphes[0].titre == "temps" and g2.titre == "spectre"
    assert modele.graphes[0].export.dpi == 200
    assert g2.nom_affiche == "Graphe 2"


def test_courbe_ajoutee_dans_le_graphe_actif():
    modele = Modele()
    modele.ajouter_graphe()
    modele.actif = "g2"
    assert modele.ajouter_courbe(Courbe()).graphe == "g2"


def test_actif_inconnu_designe_le_premier_graphe():
    modele = Modele()
    modele.actif = "g9"
    assert modele.graphe_actif is modele.graphes[0]


def test_retirer_un_graphe_garde_ses_courbes_masquees():
    modele = Modele()
    g2 = modele.ajouter_graphe()
    modele.actif = "g2"
    axe = modele.ajouter_axe_y()
    courbe = modele.ajouter_courbe(Courbe(axe=axe.identifiant))
    assert modele.retirer_graphe("g2") == 1
    assert (courbe.graphe, courbe.axe, courbe.visible) == ("g1", "y1", False)
    assert modele.actif == "g1" and modele.graphe(g2.identifiant) is None


def test_dernier_graphe_et_graphe_inconnu_refuses():
    modele = Modele()
    with pytest.raises(ErreurCourbes, match="au moins un graphe"):
        modele.retirer_graphe("g1")
    with pytest.raises(ErreurCourbes, match="inconnu"):
        modele.retirer_graphe("g7")


def test_retirer_un_axe_ne_touche_que_le_graphe_actif():
    """« y2 » du graphe 2 n'est pas « y2 » du graphe 1."""
    modele = Modele()
    modele.ajouter_axe_y()
    c1 = modele.ajouter_courbe(Courbe(axe="y2"))
    modele.ajouter_graphe()
    modele.actif = "g2"
    modele.ajouter_axe_y()
    c2 = modele.ajouter_courbe(Courbe(axe="y2"))
    assert modele.retirer_axe_y("y2") == 1
    assert (c1.axe, c2.axe) == ("y2", "y1")
    assert modele.graphes[0].axe("y2") is not None


def test_deplacer_vers_un_graphe_sans_cet_axe():
    modele = Modele()
    modele.ajouter_axe_y()
    courbe = modele.ajouter_courbe(Courbe(axe="y2"))
    modele.ajouter_graphe()
    modele.deplacer_vers_graphe(courbe, "g2")
    assert (courbe.graphe, courbe.axe) == ("g2", "y1")
    with pytest.raises(ErreurCourbes):
        modele.deplacer_vers_graphe(courbe, "g5")


def test_format_5_aller_retour_graphes_et_spectre(tmp_path):
    modele, _, _, spectre = modele_sinus(tmp_path, fft_grandeur=hc.GRANDEUR_DSP,
                                         fft_fenetre="hamming", fft_debut=0.01,
                                         fft_retrait_moyenne=False, temps_en_s=1e-3)
    modele.graphes[0].titre = "Signal"
    modele.actif = "g2"
    modele.axe_x.libelle = "Fréquence [Hz]"
    texte = hc.modele_vers_texte(modele, tmp_path)
    objet = json.loads(texte)
    assert objet["version_format"] == 5 and "titre" not in objet
    relu = hc.texte_vers_modele(texte, tmp_path).modele
    assert [g.nom_affiche for g in relu.graphes] == ["Graphe 1", "Spectre"]
    assert relu.actif == "g2" and relu.axe_x.libelle == "Fréquence [Hz]"
    assert relu.graphes[0].titre == "Signal"
    c = relu.courbe(spectre.identifiant)
    assert (c.nature, c.graphe, c.fft_grandeur, c.fft_fenetre, c.fft_debut, c.fft_fin,
            c.fft_retrait_moyenne, c.temps_en_s) == (
        "spectre", "g2", "dsp", "hamming", 0.01, None, False, 1e-3)


def test_modele_au_format_4_ouvert_en_un_graphe():
    texte = json.dumps({"format": hc.FORMAT_MODELE, "version_format": 4, "titre": "Mur",
                        "axes_y": [{"id": "y1"}, {"id": "y2", "cote": "droite"}],
                        "courbes": [{"id": "c1", "nature": "operation", "a": "c1",
                                     "b": "c1", "axe": "y2"}]})
    modele = hc.texte_vers_modele(texte, None).modele
    assert len(modele.graphes) == 1 and modele.graphes[0].identifiant == "g1"
    assert modele.titre == "Mur" and modele.courbes[0].graphe == "g1"


@pytest.mark.parametrize("modification, morceau", [
    (lambda o: o["courbes"][0].update(graphe="g9"), "graphe inconnu"),
    (lambda o: o["graphes"].append(dict(o["graphes"][0])), "répété"),
    (lambda o: o["courbes"][0].update(graphe="g2", axe="y2"), "axe Y inconnu"),
    (lambda o: o["courbes"][1].update(fft_fenetre="blackman"), "fenêtre"),
    (lambda o: o.update(graphes=[]), "aucun graphe"),
])
def test_format_5_invalide_refuse(tmp_path, modification, morceau):
    modele, _, _, _ = modele_sinus(tmp_path)
    modele.graphes[0].ajouter_axe_y()
    objet = json.loads(hc.modele_vers_texte(modele, tmp_path))
    modification(objet)
    with pytest.raises(ErreurCourbes, match=morceau):
        hc.texte_vers_modele(json.dumps(objet), tmp_path)


def test_export_autonome_avec_spectre_rouvert_sans_source(tmp_path):
    modele, tables, _, spectre = modele_sinus(tmp_path)
    texte = hc.export_autonome_vers_texte(modele, tables, tmp_path)
    (tmp_path / "sinus.csv").unlink()
    ouvert = hc.texte_vers_modele(texte, tmp_path)
    series, _ = hc.calculer(ouvert.modele, ouvert.tables_integrees)
    s = next(s for s in series if s.identifiant == spectre.identifiant)
    assert s.y.max() == pytest.approx(3.0, rel=1e-6)


def test_spectre_du_jeu_essai_reel():
    """Impulsion REACY du tir réel → force dérivée → spectre : X en Hz, Δf annoncé."""
    chemin = Path(__file__).resolve().parents[1] / "jeux_essai" / "courbes" / "SIR-XT01_Recale1.csv"
    if not chemin.exists():
        pytest.skip("jeu d'essai réel absent")
    table = hc.lire_source(chemin)
    iy = next(i for i, n in enumerate(table.colonnes) if n.split()[-2:-1] == ["REACY"])
    modele = Modele()
    s = modele.ajouter_source(chemin)
    force = modele.ajouter_courbe(Courbe(s.identifiant, RefColonne(table.colonnes[0], 0),
                                         RefColonne(table.colonnes[iy], iy),
                                         operation=hc.OPERATION_DERIVEE, libelle="F"))
    modele.ajouter_courbe(Courbe(nature=hc.NATURE_SPECTRE, a=force.identifiant))
    series, messages = hc.calculer(modele, {s.identifiant: table})
    assert len(series) == 2
    assert any("rééchantillonné" in m for m in messages)
    assert any("résolution Δf" in m for m in messages)
    assert series[1].x[0] == 0.0 and np.all(np.isfinite(series[1].y))
