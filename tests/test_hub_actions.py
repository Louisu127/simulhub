# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_actions.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-25 : première racine absente, A11) ; avant : non numérotée
================================================================================

ROLE DU MODULE
--------------
Tests du seul module qui écrit sur le disque. Chaque test travaille dans un
dossier temporaire fourni par pytest : rien n'est écrit ailleurs.

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
L'invariant A2 : SimulHub n'écrase JAMAIS un fichier existant. C'est le seul
endroit du projet où l'utilisateur pourrait perdre du travail, donc c'est le
test qui compte le plus ici. Viennent ensuite A3 (aucune écriture hors des
racines déclarées) et la validation des noms.
================================================================================
"""

from __future__ import annotations

import zipfile

import pytest

from coeur.hub_actions import ErreurAction, creer_etude, creer_projet, importer_fichier, valider_nom
from coeur.hub_core import charger_configuration

INI = """
[general]
profondeur_etude = 3
prefixe_ignore = _

[racines]
r1 = {racine}

[nouvelle_etude]
sous_dossiers = geometrie, modele, calcul, resultats

[etape:modele]
libelle = Modèle
motif = (?P<base>.+)\\.pmx
ordre = 10
depart = non
outil_defaut = systeme
"""


@pytest.fixture
def contexte(tmp_path):
    """Prépare une racine vide et la configuration qui la déclare.

    Retourne (racine, config). La racine est créée : hub_actions refuse
    d'écrire sous une racine inexistante, ce qui est le comportement voulu.
    """
    racine = tmp_path / "simu"
    racine.mkdir()
    chemin_ini = tmp_path / "config.ini"
    chemin_ini.write_text(INI.format(racine=racine), encoding="utf-8")
    return racine, charger_configuration(chemin_ini)


# =============================================================================
# Validation des noms
# =============================================================================

def test_noms_valides_acceptes():
    assert valider_nom("  chute_1m  ") == "chute_1m"
    assert valider_nom("boîtier v2") == "boîtier v2"


@pytest.mark.parametrize(
    "nom",
    [
        "",                 # vide
        "   ",              # espaces seulement
        "..",               # remontée d'arborescence
        "../ailleurs",      # remontée déguisée
        "sous/dossier",     # séparateur de chemin
        "sous\\dossier",    # séparateur Windows
        "fichier:1",        # caractère interdit sous Windows
        "CON",              # nom réservé Windows
        "essai.",           # point final, supprimé silencieusement par Windows
    ],
)
def test_noms_invalides_refuses(nom):
    """A3 : tout ce qui pourrait sortir de l'arborescence est refusé d'emblée."""
    with pytest.raises(ErreurAction):
        valider_nom(nom)


# =============================================================================
# Création de projets et d'études
# =============================================================================

def test_creer_projet(contexte):
    racine, config = contexte
    chemin = creer_projet("boitier", config)
    assert chemin == racine / "boitier"
    assert chemin.is_dir()


def test_creer_projet_existant_refuse(contexte):
    """A2 : on ne fusionne pas silencieusement avec un projet existant."""
    _, config = contexte
    creer_projet("boitier", config)
    with pytest.raises(ErreurAction):
        creer_projet("boitier", config)


def test_creer_projet_premiere_racine_absente(tmp_path):
    """A11 : pas de repli silencieux sur la racine suivante (exemples)."""
    absente, exemples = tmp_path / "Simulations", tmp_path / "exemples"
    exemples.mkdir()
    chemin_ini = tmp_path / "config.ini"
    chemin_ini.write_text(
        INI.format(racine=f"{absente}\nr2 = {exemples}"), encoding="utf-8")
    config = charger_configuration(chemin_ini)

    with pytest.raises(ErreurAction, match="Simulations"):
        creer_projet("boitier", config)
    assert not absente.exists()            # rien n'est créé d'office
    assert list(exemples.iterdir()) == []

    # Une racine choisie explicitement reste acceptée ; et la première
    # redevient la destination par défaut dès qu'elle existe.
    assert creer_projet("a", config, racine=exemples).parent == exemples
    absente.mkdir()
    assert creer_projet("b", config).parent == absente


def test_creer_etude_avec_squelette(contexte):
    """A4 : le squelette vient du .ini, pas du code."""
    _, config = contexte
    projet = creer_projet("boitier", config)
    etude = creer_etude("chute_1m", projet, config)

    assert etude.is_dir()
    attendus = {"geometrie", "modele", "calcul", "resultats"}
    assert {d.name for d in etude.iterdir()} == attendus


def test_creer_etude_hors_racine_refusee(tmp_path, contexte):
    """A3 : même avec un chemin parent valide sur le disque, on refuse.

    Ce test protège contre une interface qui passerait par erreur un dossier
    choisi n'importe où : hub_actions ne doit créer que sous une racine
    déclarée.
    """
    _, config = contexte
    ailleurs = tmp_path / "ailleurs"
    ailleurs.mkdir()
    with pytest.raises(ErreurAction):
        creer_etude("chute_1m", ailleurs, config)


def test_creer_etude_sous_projet_inexistant(contexte):
    """Cas limite : le projet a été supprimé entre-temps dans l'explorateur."""
    racine, config = contexte
    with pytest.raises(ErreurAction):
        creer_etude("chute_1m", racine / "jamais_cree", config)


# =============================================================================
# Import de fichiers — le test le plus important du module
# =============================================================================

def test_importer_fichier_dans_un_sous_dossier(contexte, tmp_path):
    _, config = contexte
    projet = creer_projet("boitier", config)
    etude = creer_etude("chute_1m", projet, config)

    source = tmp_path / "boitier.stp"
    source.write_text("geometrie", encoding="utf-8")

    destination = importer_fichier(source, etude, config, sous_dossier="geometrie")
    assert destination == etude / "geometrie" / "boitier.stp"
    assert destination.read_text(encoding="utf-8") == "geometrie"
    # A1 : la source n'est pas déplacée, elle est copiée.
    assert source.is_file()


def test_import_n_ecrase_jamais(contexte, tmp_path):
    """A2, l'invariant le plus important du module.

    Si ce test casse, SimulHub peut détruire du travail. On vérifie non
    seulement que l'erreur est levée, mais que le fichier déjà en place est
    intact.
    """
    _, config = contexte
    projet = creer_projet("boitier", config)
    etude = creer_etude("chute_1m", projet, config)

    existant = etude / "geometrie" / "boitier.stp"
    existant.write_text("ORIGINAL", encoding="utf-8")

    source = tmp_path / "boitier.stp"
    source.write_text("NOUVEAU", encoding="utf-8")

    with pytest.raises(ErreurAction):
        importer_fichier(source, etude, config, sous_dossier="geometrie")

    assert existant.read_text(encoding="utf-8") == "ORIGINAL"


def test_importer_dans_le_projet(contexte, tmp_path):
    """Une géométrie partagée s'importe au niveau du projet, pas de l'étude."""
    _, config = contexte
    projet = creer_projet("boitier", config)

    source = tmp_path / "boitier.stp"
    source.write_text("geometrie", encoding="utf-8")

    destination = importer_fichier(source, projet, config)
    assert destination == projet / "boitier.stp"


def test_import_dans_sous_dossier_inexistant_refuse(contexte, tmp_path):
    """Une copie ne crée pas de dossier : le rangement reste explicite."""
    _, config = contexte
    projet = creer_projet("boitier", config)
    etude = creer_etude("chute_1m", projet, config)

    source = tmp_path / "boitier.stp"
    source.write_text("x", encoding="utf-8")

    with pytest.raises(ErreurAction):
        importer_fichier(source, etude, config, sous_dossier="inexistant")


def test_import_source_absente(contexte, tmp_path):
    """Cas limite : le fichier a disparu entre la boîte de dialogue et la copie."""
    _, config = contexte
    projet = creer_projet("boitier", config)
    with pytest.raises(ErreurAction):
        importer_fichier(tmp_path / "fantome.stp", projet, config)


def test_import_hors_racine_refuse(tmp_path, contexte):
    """A3 : la destination doit être sous une racine déclarée."""
    _, config = contexte
    ailleurs = tmp_path / "ailleurs"
    ailleurs.mkdir()
    source = tmp_path / "boitier.stp"
    source.write_text("x", encoding="utf-8")

    with pytest.raises(ErreurAction):
        importer_fichier(source, ailleurs, config)


# =============================================================================
# Sous-dossiers de sortie (version 2.1)
# =============================================================================

def test_sous_dossier_cree_puis_reutilise(contexte):
    """Appele avant chaque conversion : il doit etre idempotent."""
    from coeur.hub_actions import assurer_sous_dossier
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    etude.mkdir(parents=True)

    premier = assurer_sous_dossier(etude, "resultats/vtk", config)
    assert premier.is_dir()
    (premier / "deja_la.vtk").write_text("x", encoding="utf-8")

    second = assurer_sous_dossier(etude, "resultats/vtk", config)
    assert second == premier
    # A1 : un dossier existant n'est jamais vide ni recree.
    assert (premier / "deja_la.vtk").read_text(encoding="utf-8") == "x"


def test_sous_dossier_hors_racine_refuse(contexte):
    """A3 : aucune ecriture ne doit sortir des racines declarees."""
    from coeur.hub_actions import assurer_sous_dossier
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    etude.mkdir(parents=True)
    with pytest.raises(ErreurAction):
        assurer_sous_dossier(etude, "../../ailleurs", config)


def test_sous_dossier_sur_un_fichier_existant_refuse(contexte):
    """Cas limite : un fichier porte deja le nom voulu pour le dossier."""
    from coeur.hub_actions import assurer_sous_dossier
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m" / "resultats"
    etude.mkdir(parents=True)
    (etude / "vtk").write_text("je suis un fichier", encoding="utf-8")
    with pytest.raises(ErreurAction):
        assurer_sous_dossier(etude.parent, "resultats/vtk", config)


# =============================================================================
# Export d'une etude (version 2.2)
# =============================================================================

def test_export_contient_toute_l_etude(contexte, tmp_path):
    """L'archive doit etre rouvrable telle quelle, dossier d'etat compris."""
    from coeur.hub_actions import exporter_etude
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    (etude / "calcul").mkdir(parents=True)
    (etude / "calcul" / "m_0000.rad").write_text("starter", encoding="utf-8")
    (etude / "_simulhub").mkdir()
    (etude / "_simulhub" / "etat.json").write_text("{}", encoding="utf-8")

    cible = tmp_path / "export" / "chute_1m.zip"
    chemin, nombre = exporter_etude(etude, cible)
    assert chemin.is_file()
    assert nombre == 2
    with zipfile.ZipFile(chemin) as archive:
        noms = sorted(archive.namelist())
    assert noms == ["chute_1m/_simulhub/etat.json", "chute_1m/calcul/m_0000.rad"]


def test_export_n_ecrase_pas(contexte, tmp_path):
    """A2 : meme hors des racines, aucun ecrasement silencieux."""
    from coeur.hub_actions import exporter_etude
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    etude.mkdir(parents=True)
    (etude / "note.txt").write_text("x", encoding="utf-8")

    cible = tmp_path / "chute_1m.zip"
    cible.write_text("archive precedente", encoding="utf-8")
    with pytest.raises(ErreurAction):
        exporter_etude(etude, cible)
    assert cible.read_text(encoding="utf-8") == "archive precedente"
    # Avec l'option explicite, le remplacement est possible.
    exporter_etude(etude, cible, ecraser=True)
    assert zipfile.is_zipfile(cible)


def test_export_avec_exclusions(contexte, tmp_path):
    """Laisser de cote les animations brutes, qui pesent lourd et se recalculent."""
    from coeur.hub_actions import exporter_etude
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    (etude / "resultats").mkdir(parents=True)
    (etude / "resultats" / "mA001").write_text("anim", encoding="utf-8")
    (etude / "resultats" / "mA001.vtk").write_text("vtk", encoding="utf-8")

    cible = tmp_path / "sans_anim.zip"
    _, nombre = exporter_etude(etude, cible, exclusions={etude / "resultats" / "mA001"})
    assert nombre == 1
    with zipfile.ZipFile(cible) as archive:
        assert archive.namelist() == ["chute_1m/resultats/mA001.vtk"]


def test_archive_dans_l_etude_refusee(contexte, tmp_path):
    """Cas limite : l'archive s'inclurait elle-meme et grossirait sans fin."""
    from coeur.hub_actions import exporter_etude
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    etude.mkdir(parents=True)
    with pytest.raises(ErreurAction):
        exporter_etude(etude, etude / "moi_meme.zip")


def test_aucune_archive_partielle_apres_echec(contexte, tmp_path):
    """A5 : une operation refusee ne laisse rien derriere elle."""
    from coeur.hub_actions import exporter_etude
    racine, config = contexte
    etude = racine / "boitier" / "inexistante"
    with pytest.raises(ErreurAction):
        exporter_etude(etude, tmp_path / "x.zip")
    assert not (tmp_path / "x.zip").exists()
    assert not (tmp_path / "x.zip.partiel").exists()


# =============================================================================
# Archivage puis purge (version 2.3) — la seule operation irreversible
# =============================================================================

def _animations(dossier, nombre=3):
    dossier.mkdir(parents=True, exist_ok=True)
    chemins = []
    for i in range(1, nombre + 1):
        chemin = dossier / f"billeA{i:03d}"
        chemin.write_bytes(b"anim" * 1000)
        chemins.append(chemin)
    return chemins


def test_archivage_puis_purge(contexte, tmp_path):
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    dossier = racine / "boitier" / "chute_1m" / "resultats"
    chemins = _animations(dossier)
    poids = sum(c.stat().st_size for c in chemins)

    archive, supprimes, liberes = archiver_et_purger(
        chemins, dossier.parent / "_archives" / "anim.zip"
    )
    assert supprimes == 3
    assert liberes == poids
    assert all(not c.exists() for c in chemins)
    with zipfile.ZipFile(archive) as a:
        assert sorted(a.namelist()) == ["billeA001", "billeA002", "billeA003"]
        assert a.testzip() is None


def test_rien_d_autre_n_est_touche(contexte, tmp_path):
    """A7 : la fonction ne parcourt aucun dossier, elle ne voit que sa liste."""
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    dossier = racine / "boitier" / "chute_1m" / "resultats"
    chemins = _animations(dossier)
    voisin = dossier / "billeA001.vtk"
    voisin.write_text("resultat converti", encoding="utf-8")

    archiver_et_purger(chemins[:1], dossier / "_archives" / "un.zip")
    assert not chemins[0].exists()
    assert chemins[1].exists()          # pas dans la liste
    assert voisin.read_text(encoding="utf-8") == "resultat converti"


def test_archive_existante_refusee(contexte, tmp_path):
    """Ne jamais recouvrir une archive precedente : elle contient peut-etre
    les seuls exemplaires restants de fichiers deja purges."""
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    dossier = racine / "boitier" / "chute_1m" / "resultats"
    chemins = _animations(dossier)
    cible = dossier / "deja.zip"
    cible.write_text("archive precedente", encoding="utf-8")

    with pytest.raises(ErreurAction):
        archiver_et_purger(chemins, cible)
    assert all(c.exists() for c in chemins)   # RIEN n'a ete supprime
    assert cible.read_text(encoding="utf-8") == "archive precedente"


def test_echec_d_ecriture_ne_supprime_rien(contexte, tmp_path):
    """A7, cas le plus important : si l'archive ne peut pas etre ecrite, les
    originaux doivent tous survivre."""
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    dossier = racine / "boitier" / "chute_1m" / "resultats"
    chemins = _animations(dossier)
    # Un fichier barre le chemin du dossier d'archive : mkdir echouera.
    obstacle = dossier / "_archives"
    obstacle.write_text("je suis un fichier", encoding="utf-8")

    with pytest.raises(ErreurAction):
        archiver_et_purger(chemins, obstacle / "anim.zip")
    assert all(c.exists() for c in chemins)


def test_fichier_disparu_entre_temps(contexte, tmp_path):
    """Cas limite : la liste vient d'un scan qui peut avoir vieilli."""
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    dossier = racine / "boitier" / "chute_1m" / "resultats"
    chemins = _animations(dossier)
    chemins.append(dossier / "billeA999")     # n'a jamais existe

    with pytest.raises(ErreurAction):
        archiver_et_purger(chemins, dossier / "_archives" / "anim.zip")
    assert all(c.exists() for c in chemins[:3])


def test_liste_vide_refusee(contexte, tmp_path):
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    with pytest.raises(ErreurAction):
        archiver_et_purger([], tmp_path / "vide.zip")


def test_sous_dossiers_conserves(contexte, tmp_path):
    """Deux fichiers homonymes dans des dossiers differents ne doivent pas se
    confondre dans une archive plate."""
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    base = racine / "boitier" / "chute_1m" / "resultats"
    (base / "serie1").mkdir(parents=True)
    (base / "serie2").mkdir(parents=True)
    a = base / "serie1" / "billeA001"; a.write_bytes(b"un")
    b = base / "serie2" / "billeA001"; b.write_bytes(b"deux")

    archive, supprimes, _ = archiver_et_purger([a, b], base / "_archives" / "x.zip")
    assert supprimes == 2
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == ["serie1/billeA001", "serie2/billeA001"]
        assert z.read("serie2/billeA001") == b"deux"


# =============================================================================
# Restauration (version 2.4) — ce qui rend l'archivage acceptable
# =============================================================================

def _cycle(racine, nombre=3):
    """Prepare une etude avec des animations, et retourne (etude, chemins)."""
    etude = racine / "boitier" / "chute_1m"
    dossier = etude / "resultats"
    dossier.mkdir(parents=True)
    chemins = []
    for i in range(1, nombre + 1):
        chemin = dossier / f"billeA{i:03d}"
        chemin.write_bytes(bytes([i]) * 5000)
        chemins.append(chemin)
    return etude, chemins


def test_cycle_complet_archivage_restauration(contexte):
    """Une etude mise de cote doit redevenir exactement ce qu'elle etait."""
    from coeur.hub_actions import archiver_et_purger, restaurer_archive
    racine, config = contexte
    etude, chemins = _cycle(racine)
    avant = {c.relative_to(etude): c.read_bytes() for c in chemins}

    archive, supprimes, liberes = archiver_et_purger(
        chemins, etude / "_archives" / "a.zip", base=etude
    )
    assert supprimes == 3
    assert all(not c.exists() for c in chemins)

    nombre, octets = restaurer_archive(archive, etude, supprimer_archive=True)
    assert nombre == 3
    assert octets == liberes
    assert not archive.exists()
    apres = {c.relative_to(etude): c.read_bytes() for c in chemins}
    assert apres == avant


def test_noms_relatifs_a_l_etude(contexte):
    """La base explicite permet de remettre chaque fichier a sa place, y
    compris dans ses sous-dossiers, sans avoir a deviner."""
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    etude, chemins = _cycle(racine)
    archive, _, _ = archiver_et_purger(
        chemins, etude / "_archives" / "a.zip", base=etude
    )
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == [
            "resultats/billeA001", "resultats/billeA002", "resultats/billeA003"
        ]


def test_restauration_n_ecrase_jamais(contexte):
    """A8, le test le plus important : l'archive peut etre PLUS ANCIENNE que ce
    qui est en place. L'ecraser detruirait le travail le plus recent."""
    from coeur.hub_actions import archiver_et_purger, restaurer_archive
    racine, config = contexte
    etude, chemins = _cycle(racine)
    archive, _, _ = archiver_et_purger(
        chemins, etude / "_archives" / "a.zip", base=etude
    )
    # Un fichier revient a la meme place, avec un contenu different.
    chemins[1].write_bytes(b"version plus recente")

    with pytest.raises(ErreurAction):
        restaurer_archive(archive, etude)
    assert chemins[1].read_bytes() == b"version plus recente"
    # Rien du tout n'a ete extrait : pas de restauration a moitie faite.
    assert not chemins[0].exists()
    assert archive.exists()


def test_fichier_hors_etude_refuse(contexte, tmp_path):
    """A8 : une entree nommee « ..\\ailleurs » ecrirait hors de l'etude."""
    from coeur.hub_actions import restaurer_archive
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    (etude / "_archives").mkdir(parents=True)
    piege = etude / "_archives" / "piege.zip"
    with zipfile.ZipFile(piege, "w") as z:
        z.writestr("../../evade.txt", "contenu")

    with pytest.raises(ErreurAction):
        restaurer_archive(piege, etude)
    assert not (racine / "evade.txt").exists()


def test_archive_corrompue_refusee(contexte):
    from coeur.hub_actions import restaurer_archive
    racine, config = contexte
    etude = racine / "boitier" / "chute_1m"
    (etude / "_archives").mkdir(parents=True)
    faux = etude / "_archives" / "faux.zip"
    faux.write_text("ce n'est pas une archive", encoding="utf-8")
    with pytest.raises(ErreurAction):
        restaurer_archive(faux, etude)


def test_contenu_archive_sans_extraction(contexte):
    from coeur.hub_actions import archiver_et_purger, contenu_archive
    racine, config = contexte
    etude, chemins = _cycle(racine)
    archive, _, _ = archiver_et_purger(
        chemins, etude / "_archives" / "a.zip", base=etude
    )
    contenu = contenu_archive(archive)
    assert len(contenu) == 3
    assert all(taille == 5000 for _, taille in contenu)


def test_fichier_hors_base_refuse(contexte, tmp_path):
    """Cas limite : on demande d'archiver un fichier qui n'est pas dans l'etude."""
    from coeur.hub_actions import archiver_et_purger
    racine, config = contexte
    etude, chemins = _cycle(racine)
    etranger = tmp_path / "ailleurs.txt"
    etranger.write_text("x", encoding="utf-8")
    with pytest.raises(ErreurAction):
        archiver_et_purger(
            chemins + [etranger], etude / "_archives" / "a.zip", base=etude
        )
    assert all(c.exists() for c in chemins)


def test_annulation_ne_laisse_pas_de_partiel(contexte):
    """Une interruption depuis sur_avancement doit tout nettoyer : ni archive
    provisoire abandonnee, ni fichier d'origine supprime."""
    from coeur.hub_actions import ErreurSimulHub, archiver_et_purger
    racine, config = contexte
    etude, chemins = _cycle(racine, nombre=5)

    def interrompre(fait, total):
        if fait == 2:
            raise ErreurSimulHub("annulation")

    with pytest.raises(ErreurSimulHub):
        archiver_et_purger(chemins, etude / "_archives" / "a.zip",
                           base=etude, sur_avancement=interrompre)
    assert all(c.exists() for c in chemins)
    assert not list((etude / "_archives").glob("*.partiel"))
    assert not list((etude / "_archives").glob("*.zip"))


def test_ranger_sortie(contexte, tmp_path):
    """A10 : un seul fichier déplacé ; hors racine ou absent, refus sans rien toucher."""
    from coeur.hub_actions import ranger_sortie
    racine, config = contexte
    dossier = racine / "projet_r" / "etude_r"
    dossier.mkdir(parents=True)
    source = dossier / "aT01.csv"
    with pytest.raises(ErreurAction):
        ranger_sortie(source, dossier / "b.csv", config)
    source.write_text("x", encoding="utf-8")
    assert ranger_sortie(source, source, config) == source and source.is_file()
    with pytest.raises(ErreurAction):
        ranger_sortie(source, tmp_path.parent / "dehors.csv", config)
    with pytest.raises(ErreurAction) as erreur:      # dossier cible absent : le fichier reste, le message dit où
        ranger_sortie(source, dossier / "absent" / "aT01.csv", config)
    assert source.is_file() and str(source) in str(erreur.value)
    (dossier / "csv").mkdir()
    assert ranger_sortie(source, dossier / "csv" / "aT01.csv", config).is_file() and not source.exists()
