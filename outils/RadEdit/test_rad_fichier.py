"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_fichier.py
================================================================================

Ces tests portent sur l'invariant le plus important de RadEdit : F1, l'aller-
retour exact. Un fichier lu puis réécrit sans modification doit être identique
octet pour octet.

C'est cette garantie qui autorise l'éditeur à sortir de la lecture seule. Si un
seul de ces tests casse, l'enregistrement doit être désactivé jusqu'à réparation
plutôt que livré : une déformation silencieuse d'un `.rad` ne se voit pas à
l'œil et fait échouer le starter avec un message sans rapport.

Les cas couverts sont ceux rencontrés en vrai : decks Windows en CRLF, decks Git
en LF, fichiers sans saut de ligne final, octets non décodables en UTF-8, et
fins de ligne mélangées par des outils successifs.
================================================================================
"""

from __future__ import annotations


import pytest

from radcoeur.rad_fichier import (
    MODE_A_COTE,
    MODE_AUCUNE,
    MODE_DOSSIER_CACHE,
    MODE_EFFACEE,
    chemin_de_sauvegarde,
    controler_fidelite,
    effacer_sauvegarde,
    normaliser,
    ENCODAGE,
    ErreurFichier,
    aller_retour_identique,
    ecrire,
    lire,
    rendre_octets,
)

# Cas d'entrée nommés, tous rencontrés sur des fichiers réels ou plausibles.
CAS = {
    "unix": b"/BEGIN\nessai\n",
    "windows": b"/BEGIN\r\nessai\r\n",
    "sans saut final": b"/BEGIN\r\nessai",
    "une seule ligne": b"/END",
    "vide": b"",
    "lignes vides": b"/BEGIN\n\n\nessai\n",
    "espaces de fin": b"/BEGIN   \nessai      \n",
    # Un « é » en latin-1 : invalide en UTF-8, fréquent dans un titre de deck
    # produit par un outil ancien.
    "accent latin-1": b"/BEGIN\nacier doux tr\xe8s ductile\n",
    "melange": b"/BEGIN\r\nessai\nfin\r\n",
    "tabulation": b"/BEGIN\n\tessai\n",
}

# Le cas « melange » est la SEULE entorse à F1, et elle est volontaire : un
# fichier aux fins de ligne mélangées est déjà abîmé, et RadEdit l'uniformise en
# le signalant. Il est donc exclu des tests d'aller-retour exact.
CAS_EXACTS = {nom: octets for nom, octets in CAS.items() if nom != "melange"}


# =============================================================================
# F1 — aller-retour exact
# =============================================================================

@pytest.mark.parametrize("nom", sorted(CAS_EXACTS))
def test_aller_retour_identique_octet_pour_octet(tmp_path, nom):
    """L'invariant central, sur chaque forme de fichier rencontrée."""
    chemin = tmp_path / "essai_0000.rad"
    chemin.write_bytes(CAS[nom])
    assert rendre_octets(lire(chemin)) == CAS[nom], nom


@pytest.mark.parametrize("nom", sorted(CAS_EXACTS))
def test_aller_retour_par_le_disque(tmp_path, nom):
    """Même vérification en passant réellement par `ecrire()`."""
    chemin = tmp_path / "essai_0000.rad"
    chemin.write_bytes(CAS[nom])
    ecrire(lire(chemin), mode=MODE_A_COTE)
    assert chemin.read_bytes() == CAS[nom], nom


def test_aller_retour_identique_sur_fichier(tmp_path):
    """La fonction de contrôle utilisée par le rapport de couverture."""
    chemin = tmp_path / "essai_0000.rad"
    chemin.write_bytes(CAS["windows"])
    assert aller_retour_identique(chemin) is True


def test_aller_retour_identique_fichier_absent(tmp_path):
    """Cas limite : la fonction de contrôle ne doit pas lever d'exception."""
    assert aller_retour_identique(tmp_path / "absent.rad") is False


# =============================================================================
# Détection des fins de ligne
# =============================================================================

def test_fin_de_ligne_windows_detectee(tmp_path):
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(CAS["windows"])
    document = lire(chemin)
    assert document.fin_de_ligne == "\r\n"
    assert document.melange is False


def test_fin_de_ligne_unix_detectee(tmp_path):
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(CAS["unix"])
    assert lire(chemin).fin_de_ligne == "\n"


def test_melange_uniformise_et_signale(tmp_path):
    """Cas limite : un deck édité par deux outils différents.

    C'est la seule entorse assumée à F1. Le fichier ressort uniformisé sur la
    forme majoritaire — ici CRLF — et `melange` vaut True pour que l'interface
    prévienne avant d'enregistrer. Un fichier aux fins de ligne mélangées est
    déjà abîmé : l'uniformiser est un service, à condition de le dire.
    """
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(CAS["melange"])
    document = lire(chemin)
    assert document.melange is True
    assert document.fin_de_ligne == "\r\n"
    assert rendre_octets(document) == b"/BEGIN\r\nessai\r\nfin\r\n"


def test_tampon_ne_contient_que_des_sauts_simples(tmp_path):
    """Le texte manipulé par l'éditeur est normalisé : rad_deck compte dessus."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(CAS["windows"])
    assert "\r" not in lire(chemin).texte


def test_pas_de_ligne_vide_fantome(tmp_path):
    """Un saut final ne doit pas produire une dernière ligne vide.

    Sans cette précaution, le plan du fichier et le comptage des lignes
    afficheraient une ligne de plus que l'éditeur.
    """
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"/BEGIN\nessai\n")
    document = lire(chemin)
    assert document.texte.split("\n") == ["/BEGIN", "essai"]
    assert document.nombre_de_lignes == 2


def test_saut_final_absent_memorise(tmp_path):
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(CAS["sans saut final"])
    assert lire(chemin).saut_final is False


# =============================================================================
# F2 — encodage
# =============================================================================

def test_octet_non_utf8_survit(tmp_path):
    """Un fichier qui n'est pas de l'UTF-8 valide doit se lire et se réécrire.

    Lire en UTF-8 avec errors="replace" détruirait irrémédiablement cet octet.
    """
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(CAS["accent latin-1"])
    document = lire(chemin)
    assert "\xe8" in document.texte
    assert rendre_octets(document) == CAS["accent latin-1"]


def test_un_octet_vaut_un_caractere(tmp_path):
    """La raison d'être du choix latin-1 : les colonnes restent justes.

    RADIOSS compte les colonnes en octets. Si un caractère accentué occupait
    deux caractères Python, toutes les positions calculées seraient décalées à
    partir de lui.
    """
    ligne = b"acier tr\xe8s ductile"
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(ligne)
    assert len(lire(chemin).texte) == len(ligne)


def test_encodage_declare():
    """Garde-fou : ce choix ne doit pas changer par inadvertance."""
    assert ENCODAGE == "latin-1"


# =============================================================================
# Écriture avec modification
# =============================================================================

def test_ecrire_un_texte_modifie_conserve_les_fins_de_ligne(tmp_path):
    """Une modification ne doit pas convertir tout le fichier en LF."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"/BEGIN\r\nessai\r\n")
    document = lire(chemin)
    ecrire(document, "/BEGIN\nessai\n/END")
    assert chemin.read_bytes() == b"/BEGIN\r\nessai\r\n/END\r\n"


def test_ecrire_conserve_l_absence_de_saut_final(tmp_path):
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"/BEGIN")
    document = lire(chemin)
    ecrire(document, "/BEGIN\n/END")
    assert chemin.read_bytes() == b"/BEGIN\n/END"


# =============================================================================
# F3, F4 — atomicité et sauvegarde
# =============================================================================

def test_sauvegarde_creee(tmp_path):
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"avant\n")
    document = lire(chemin)
    sauvegarde = ecrire(document, "apres", mode=MODE_A_COTE)
    assert sauvegarde.name == "a.rad.sauvegarde"
    assert sauvegarde.read_bytes() == b"avant\n"
    assert chemin.read_bytes() == b"apres\n"


def test_sauvegarde_ecrasee_une_seule_generation(tmp_path):
    """F4 : RadEdit n'accumule pas les sauvegardes dans un dossier d'étude."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"v1\n")
    ecrire(lire(chemin), "v2", mode=MODE_A_COTE)
    ecrire(lire(chemin), "v3", mode=MODE_A_COTE)
    assert (tmp_path / "a.rad.sauvegarde").read_bytes() == b"v2\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.rad", "a.rad.sauvegarde"]


def test_aucun_fichier_temporaire_laisse(tmp_path):
    """Un temporaire oublié serait classé par SimulHub comme fichier inconnu."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"x\n")
    ecrire(lire(chemin), "y", mode=MODE_A_COTE)
    assert not any(p.name.endswith(".temporaire") for p in tmp_path.iterdir())


def test_ecrire_dans_un_dossier_inexistant(tmp_path):
    """Cas limite : l'erreur doit être une ErreurFichier, pas une OSError brute."""
    from radcoeur.rad_fichier import Document

    document = Document(chemin=tmp_path / "absent" / "a.rad", texte="x")
    with pytest.raises(ErreurFichier, match="Enregistrement impossible"):
        ecrire(document)


def test_lire_fichier_absent(tmp_path):
    with pytest.raises(ErreurFichier, match="Lecture impossible"):
        lire(tmp_path / "absent.rad")


# =============================================================================
# Modes de sauvegarde (F4)
# =============================================================================

def test_mode_dossier_cache_est_le_defaut(tmp_path):
    """Le préfixe « _ » n'est pas décoratif : SimulHub ignore ces dossiers."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"avant\n")
    sauvegarde = ecrire(lire(chemin), "apres")
    assert sauvegarde.parent.name == "_radedit"
    assert sauvegarde.read_bytes() == b"avant\n"
    # Rien n'est laissé à côté du deck.
    assert sorted(p.name for p in tmp_path.iterdir()) == ["_radedit", "a.rad"]


def test_mode_aucune_n_ecrit_pas_de_sauvegarde(tmp_path):
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"avant\n")
    assert ecrire(lire(chemin), "apres", mode=MODE_AUCUNE) is None
    assert [p.name for p in tmp_path.iterdir()] == ["a.rad"]
    assert chemin.read_bytes() == b"apres\n"      # le fichier est bien écrit


def test_mode_effacee_ecrit_dans_le_dossier_cache(tmp_path):
    """Le mode « effacée » n'agit qu'à la fermeture : ici la sauvegarde existe."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"avant\n")
    sauvegarde = ecrire(lire(chemin), "apres", mode=MODE_EFFACEE)
    assert sauvegarde.parent.name == "_radedit"
    assert sauvegarde.is_file()


def test_chemin_de_sauvegarde_ne_cree_rien(tmp_path):
    """La fonction sert aussi à DIRE où la sauvegarde ira : elle ne doit rien créer."""
    chemin_de_sauvegarde(tmp_path / "a.rad", MODE_DOSSIER_CACHE)
    assert not (tmp_path / "_radedit").exists()


def test_chemin_de_sauvegarde_mode_aucune(tmp_path):
    assert chemin_de_sauvegarde(tmp_path / "a.rad", MODE_AUCUNE) is None


def test_effacer_sauvegarde_retire_aussi_le_dossier_vide(tmp_path):
    """Un dossier _radedit vide serait un résidu inutile dans l'étude."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"avant\n")
    sauvegarde = ecrire(lire(chemin), "apres", mode=MODE_EFFACEE)
    assert effacer_sauvegarde(sauvegarde) is True
    assert not (tmp_path / "_radedit").exists()


def test_effacer_sauvegarde_absente(tmp_path):
    """Cas limite : effacer deux fois ne doit pas lever."""
    assert effacer_sauvegarde(tmp_path / "absent.sauvegarde") is False


def test_effacer_sauvegarde_conserve_le_dossier_non_vide(tmp_path):
    """Cas limite : deux decks édités dans la même étude."""
    for nom in ("a.rad", "b.rad"):
        (tmp_path / nom).write_bytes(b"x\n")
    premiere = ecrire(lire(tmp_path / "a.rad"), "y", mode=MODE_EFFACEE)
    ecrire(lire(tmp_path / "b.rad"), "y", mode=MODE_EFFACEE)
    effacer_sauvegarde(premiere)
    assert (tmp_path / "_radedit").exists()


# =============================================================================
# Fins de ligne doublées — le bug qui a corrompu un deck réel
# =============================================================================

def test_un_crlf_dans_le_tampon_ne_devient_pas_un_double(tmp_path):
    """LE test de non-régression de ce fichier.

    Scintilla est en mode CRLF sous Windows (LF sous Linux, ce qui masquait
    complètement le problème en développement). Chaque touche Entrée insérait un
    « \r\n » dans un tampon en « \n », et la conversion finale le transformait
    en « \r\r\n ». Rien ne se voyait à l'écran ; le starter refusait le deck.
    """
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"/BEGIN\r\nessai\r\n")
    document = lire(chemin)
    # Tampon tel que Scintilla le rendait : un mélange.
    tampon = "/BEGIN\nessai\r\n/MAT/LAW2/1"
    assert rendre_octets(document, tampon) == b"/BEGIN\r\nessai\r\n/MAT/LAW2/1\r\n"


def test_un_cr_isole_ne_cree_pas_de_ligne_vide(tmp_path):
    """Cas limite : un « \r » venu d'un copier-coller depuis une autre application."""
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"/BEGIN\n")
    document = lire(chemin)
    assert rendre_octets(document, "a\rb") == b"a\nb\n"


def test_normaliser_traite_crlf_avant_cr():
    """L'ordre compte : l'inverse fabriquerait une ligne vide par fin de ligne."""
    assert normaliser("a\r\nb") == "a\nb"
    assert normaliser("a\rb") == "a\nb"
    assert normaliser("a\nb") == "a\nb"


# =============================================================================
# F6 — contrôle de fidélité avant écriture
# =============================================================================

def test_controle_de_fidelite_passe_sur_un_tampon_sain(tmp_path):
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"/BEGIN\r\nessai\r\n")
    assert controler_fidelite(lire(chemin), "/BEGIN\nessai") == ""


def test_controle_de_fidelite_accepte_un_tampon_avec_cr(tmp_path):
    """Un « \r » est normalisé, donc le texte écrit correspond à ce qui s'affiche.

    Scintilla montre « a\rb » sur deux lignes ; le fichier en contiendra deux
    aussi. Il n'y a pas de tromperie, donc pas de refus.
    """
    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"/BEGIN\n")
    assert controler_fidelite(lire(chemin), "a\rb") == ""


def test_ecrire_refuse_un_resultat_infidele(tmp_path, monkeypatch):
    """F6 : le garde-fou qui aurait empêché la corruption.

    On simule une déformation en faisant mentir `rendre_octets`. Le principe
    testé est celui-ci : si ce qui partirait sur le disque ne correspond pas au
    texte affiché, RIEN n'est écrit.
    """
    from radcoeur import rad_fichier

    chemin = tmp_path / "a.rad"
    chemin.write_bytes(b"original\n")
    document = lire(chemin)

    monkeypatch.setattr(rad_fichier, "rendre_octets",
                        lambda doc, txt=None: b"contenu deforme\n")
    with pytest.raises(ErreurFichier, match="ne correspond pas"):
        rad_fichier.ecrire(document, "attendu")
    assert chemin.read_bytes() == b"original\n"      # rien n'a bougé
