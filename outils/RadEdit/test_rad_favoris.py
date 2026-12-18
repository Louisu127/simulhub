"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_favoris.py ET rad_reglages.py
================================================================================

Deux modules qui ÉCRIVENT sur le disque, donc deux modules où une erreur coûte
cher : perdre la bibliothèque de favoris, ou rendre `rad_config.ini` illisible
et RadEdit impossible à démarrer.

Ce que ces tests protègent en priorité :

  - V3 : un favori dont les gabarits ont changé n'est jamais appliqué en
    silence. C'est le seul défaut de cette fonctionnalité qui produirait un deck
    accepté par le starter et faux ;
  - V4 : un fichier de favoris corrompu ne bloque pas le démarrage ;
  - R2 : l'édition du `.ini` ne détruit aucun commentaire. Ces commentaires sont
    la documentation de référence de RadEdit ;
  - R4 : une valeur qui casserait la configuration n'est pas enregistrée.

================================================================================
"""

from __future__ import annotations

import json

import pytest

import rad_favoris
from radcoeur.rad_cartes import Carte, Gabarit, analyser_format, nommer_champs
from radcoeur.rad_config import ErreurConfiguration, charger
from rad_favoris import ErreurFavoris, Favori, LigneFavorite, verifier
from rad_reglages import ErreurReglages, definir_valeurs


def gabarit(format_brut: str) -> Gabarit:
    champs = analyser_format(format_brut)
    assert champs is not None
    return Gabarit(format=format_brut, champs=nommer_champs(champs, []))


def carte_de_test(*formats: str) -> Carte:
    return Carte(cle="MAT_ELASTO", alias=("PLAS_JOHNS",), famille="MAT",
                 gabarits=tuple(gabarit(f) for f in formats))


def favori_de_test(**remplacements) -> Favori:
    base = {
        "nom": "acier doux",
        "alias": "PLAS_JOHNS",
        "mot_cle": "/MAT/PLAS_JOHNS/1",
        "version_radioss": "radioss2026",
        "lignes": [LigneFavorite(format="%20lg%20lg", valeurs=["210000", ".29"])],
    }
    base.update(remplacements)
    return Favori(**base)


# =============================================================================
# V3 — vérification avant application
# =============================================================================

def test_favori_applicable():
    assert verifier(favori_de_test(), carte_de_test("%20lg%20lg"), "radioss2026") == ""


def test_favori_refuse_si_le_gabarit_a_disparu():
    """LE test important de ce fichier.

    Si la mise en page de la carte a changé, appliquer les valeurs les placerait
    dans les mauvaises colonnes. Le starter accepterait le fichier sans broncher
    et le calcul serait faux.
    """
    motif = verifier(favori_de_test(), carte_de_test("%20lg%20lg%10d"), "radioss2027")
    assert "mauvaises colonnes" in motif


def test_favori_refuse_si_le_mot_cle_n_existe_plus():
    motif = verifier(favori_de_test(), None, "radioss2026")
    assert "n'existe pas dans le catalogue" in motif


def test_version_differente_mais_gabarits_identiques_reste_applicable():
    """Une version plus récente qui n'a pas touché à cette carte ne pose pas
    de problème : ce sont les gabarits qui comptent, pas le numéro de version."""
    favori = favori_de_test(version_radioss="radioss2024")
    assert verifier(favori, carte_de_test("%20lg%20lg"), "radioss2026") == ""


def test_favori_sans_ligne_est_applicable():
    """Cas limite : un favori qui ne retient que le mot-clé."""
    assert verifier(favori_de_test(lignes=[]), carte_de_test("%20lg"), "radioss2026") == ""


# =============================================================================
# Lecture et écriture des favoris
# =============================================================================

def test_aller_retour_des_favoris(tmp_path):
    chemin = tmp_path / "rad_favoris.json"
    rad_favoris.enregistrer([favori_de_test()], chemin)
    relus, message = rad_favoris.charger(chemin)
    assert message == ""
    assert len(relus) == 1
    assert relus[0].nom == "acier doux"
    assert relus[0].lignes[0].valeurs == ["210000", ".29"]


def test_fichier_absent_donne_une_liste_vide(tmp_path):
    """Cas normal au premier lancement."""
    assert rad_favoris.charger(tmp_path / "absent.json") == ([], "")


def test_fichier_corrompu_ne_bloque_pas_le_demarrage(tmp_path):
    """V4 : perdre ses favoris est ennuyeux, ne plus démarrer le serait plus."""
    chemin = tmp_path / "rad_favoris.json"
    chemin.write_text("{ceci n'est pas du json", encoding="utf-8")
    favoris, message = rad_favoris.charger(chemin)
    assert favoris == []
    assert "illisible" in message
    # Le fichier n'est pas effacé : il reste réparable à la main.
    assert chemin.is_file()


def test_entree_abimee_n_efface_pas_les_autres(tmp_path):
    """Cas limite : une seule entrée corrompue dans un fichier par ailleurs sain."""
    chemin = tmp_path / "rad_favoris.json"
    chemin.write_text(json.dumps({
        "format": 1,
        "favoris": [
            {"pas_de_nom": True},
            {"nom": "bon", "alias": "PLAS_JOHNS", "lignes": []},
        ],
    }), encoding="utf-8")
    favoris, _ = rad_favoris.charger(chemin)
    assert [f.nom for f in favoris] == ["bon"]


def test_ajouter_remplace_le_favori_de_meme_nom():
    """Réenregistrer « acier doux » corrigé doit mettre à jour, pas dupliquer."""
    liste = rad_favoris.ajouter([], favori_de_test())
    liste = rad_favoris.ajouter(liste, favori_de_test(mot_cle="/MAT/PLAS_JOHNS/7"))
    assert len(liste) == 1
    assert liste[0].mot_cle == "/MAT/PLAS_JOHNS/7"


def test_ajouter_trie_par_nom():
    liste = rad_favoris.ajouter([], favori_de_test(nom="zinc"))
    liste = rad_favoris.ajouter(liste, favori_de_test(nom="Alu"))
    assert [f.nom for f in liste] == ["Alu", "zinc"]


def test_retirer():
    liste = rad_favoris.ajouter([], favori_de_test())
    assert rad_favoris.retirer(liste, "acier doux") == []
    assert rad_favoris.retirer(liste, "inconnu") == liste


def test_ecriture_impossible(tmp_path):
    """Cas limite : dossier inexistant. L'erreur doit être une ErreurFavoris."""
    with pytest.raises(ErreurFavoris):
        rad_favoris.enregistrer([favori_de_test()], tmp_path / "absent" / "f.json")


def test_aucun_fichier_temporaire_laisse(tmp_path):
    chemin = tmp_path / "rad_favoris.json"
    rad_favoris.enregistrer([favori_de_test()], chemin)
    assert [p.name for p in tmp_path.iterdir()] == ["rad_favoris.json"]


# =============================================================================
# Édition de rad_config.ini
# =============================================================================

INI = """; Fichier de configuration, très commenté.
[general]
; Ce commentaire doit survivre à toute modification.
version = 0.9
version_radioss = radioss2026

[chemins]
python =
python_console =
cfg_radioss = {radedit}/cfg
corpus_essai =

[versions]
chaine =
    radioss41
    radioss2026

[affichage]
; Commentaire sur la police.
police = Consolas
taille_police = 11
pas_regle = 10
colonnes_max = 100
grille_colonnes = 10
repli_auto = 12
repli_actif = oui
seuil_analyse = 40000
analyse_en_fond = oui
delai_reanalyse = 300

[fichiers]
mode_sauvegarde = dossier_cache
"""


def ecrire_ini(tmp_path, contenu: str = INI):
    chemin = tmp_path / "rad_config.ini"
    chemin.write_text(contenu, encoding="utf-8")
    return chemin


def test_modification_simple(tmp_path):
    chemin = ecrire_ini(tmp_path)
    definir_valeurs(chemin, [("affichage", "taille_police", "14")])
    assert charger(chemin).taille_police == 14


def test_les_commentaires_survivent(tmp_path):
    """R2 : c'est la raison d'être de ce module.

    Relire le .ini avec configparser puis le réécrire détruirait deux cents
    lignes de commentaires qui sont la documentation de RadEdit.
    """
    chemin = ecrire_ini(tmp_path)
    definir_valeurs(chemin, [("affichage", "police", "Courier New")])
    texte = chemin.read_text(encoding="utf-8")
    assert "; Ce commentaire doit survivre à toute modification." in texte
    assert "; Commentaire sur la police." in texte
    assert "; Fichier de configuration, très commenté." in texte


def test_seule_la_ligne_visee_change(tmp_path):
    chemin = ecrire_ini(tmp_path)
    avant = chemin.read_text(encoding="utf-8").splitlines()
    definir_valeurs(chemin, [("affichage", "taille_police", "14")])
    apres = chemin.read_text(encoding="utf-8").splitlines()
    differentes = [i for i, (a, b) in enumerate(zip(avant, apres)) if a != b]
    assert len(differentes) == 1
    assert apres[differentes[0]] == "taille_police = 14"


def test_plusieurs_modifications_en_une_ecriture(tmp_path):
    chemin = ecrire_ini(tmp_path)
    definir_valeurs(chemin, [
        ("affichage", "taille_police", "13"),
        ("affichage", "grille_colonnes", "20"),
        ("fichiers", "mode_sauvegarde", "aucune"),
    ])
    reglages = charger(chemin)
    assert reglages.taille_police == 13
    assert reglages.grille_colonnes == 20
    assert reglages.mode_sauvegarde == "aucune"


def test_cle_absente_inseree_dans_sa_section(tmp_path):
    """R5 : jamais ailleurs que dans la section demandée."""
    chemin = ecrire_ini(tmp_path, INI.replace("grille_colonnes = 10\n", ""))
    definir_valeurs(chemin, [("affichage", "grille_colonnes", "25")])
    assert charger(chemin).grille_colonnes == 25
    texte = chemin.read_text(encoding="utf-8")
    debut = texte.index("[affichage]")
    fin = texte.index("[fichiers]")
    assert "grille_colonnes = 25" in texte[debut:fin]


def test_section_absente_refusee(tmp_path):
    """R5 : créer une section demanderait aussi d'écrire ses commentaires."""
    chemin = ecrire_ini(tmp_path)
    with pytest.raises(ErreurReglages, match="absente"):
        definir_valeurs(chemin, [("inexistante", "cle", "valeur")])


def test_valeur_invalide_ne_casse_pas_le_fichier(tmp_path):
    """R4 : le contrôle qui empêche de rendre RadEdit impossible à démarrer."""
    chemin = ecrire_ini(tmp_path)
    avant = chemin.read_text(encoding="utf-8")
    with pytest.raises(ErreurReglages, match="invalide"):
        definir_valeurs(chemin, [("affichage", "taille_police", "grand")])
    assert chemin.read_text(encoding="utf-8") == avant     # rien n'a bougé
    charger(chemin)                                        # et il se recharge


def test_mode_de_sauvegarde_invalide_refuse(tmp_path):
    """Même protection, sur un réglage que le dialogue peut écrire."""
    chemin = ecrire_ini(tmp_path)
    with pytest.raises(ErreurReglages):
        definir_valeurs(chemin, [("fichiers", "mode_sauvegarde", "n_importe_quoi")])
    assert charger(chemin).mode_sauvegarde == "dossier_cache"


def test_aucun_fichier_temporaire_apres_echec(tmp_path):
    """Un temporaire oublié à côté du .ini serait déroutant."""
    chemin = ecrire_ini(tmp_path)
    with pytest.raises(ErreurReglages):
        definir_valeurs(chemin, [("affichage", "taille_police", "grand")])
    assert [p.name for p in tmp_path.iterdir()] == ["rad_config.ini"]


def test_ligne_commentee_non_reactivee(tmp_path):
    """R6 : deviner si un réglage a été désactivé exprès n'est pas notre rôle."""
    chemin = ecrire_ini(tmp_path, INI.replace("repli_actif = oui",
                                              "; repli_actif = non"))
    definir_valeurs(chemin, [("affichage", "repli_actif", "oui")])
    texte = chemin.read_text(encoding="utf-8")
    assert "; repli_actif = non" in texte        # la ligne commentée est intacte
    assert "repli_actif = oui" in texte          # la nouvelle a été insérée


def test_fichier_absent(tmp_path):
    with pytest.raises(ErreurReglages, match="Lecture impossible"):
        definir_valeurs(tmp_path / "absent.ini", [("general", "version", "0.8")])


def test_configuration_rechargee_apres_modification(tmp_path):
    """Cas limite : vérifier que le .ini modifié reste lisible par rad_config."""
    chemin = ecrire_ini(tmp_path)
    definir_valeurs(chemin, [("affichage", "repli_actif", "non")])
    with pytest.raises(ErreurConfiguration):
        charger(tmp_path / "absent.ini")         # garde-fou du test lui-même
    assert charger(chemin).repli_actif is False
