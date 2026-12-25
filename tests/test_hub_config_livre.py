# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_config_livre.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.14 (2026-12-24 : solveur à télécharger, .ini 4.22) ; 1.13 (2026-12-21 : pipeline CAO natif, .ini 4.21) ; 1.12 (2026-12-19 : fichier modèle SimulHub, .ini 4.19) ; 1.11 (2026-12-19 : la CAO s'ouvre aussi dans la page Modèle, .ini 4.18) ; 1.10 (2026-12-17 : pages des étapes pour la barre d'étude, .ini 4.15) ; 1.9 (2026-12-17 : dossiers livrés et outils installables, .ini 4.10) ; 1.8 (2026-12-17 : .ini lu sans réglages personnels ; fichier local et clés personnelles, .ini 4.9) ; 1.7 (2026-12-16 : libellés anglais des deux .ini livrés, I21, .ini 4.8) ; 1.6 (2026-12-16 : racine de l'étude exemple, .ini 4.7) ; 1.5 (2026-12-16 : vue 3D interne, .ini 4.6) ; 1.4 (2026-12-14 : assistant lancé par lancer_courbes.py, .ini 4.5)
================================================================================

CE QUE CE FICHIER VERIFIE
-------------------------
Le hub_config.ini LIVRE, celui qui est à côté de ce fichier. Jusqu'ici aucun
test ne le couvrait (limite connue du contexte du projet) : casser l'ordre de
ses règles de classement ne faisait échouer personne, alors que c'est le piège
n° 1 du projet (une règle large placée avant une règle fine la masque sans
message, I5).

Les tests lisent le vrai fichier mais ne dépendent PAS de la machine : une
racine absente n'est pas une erreur au chargement (I10), et aucun chemin
d'outil n'est vérifié ici.

Chaque nouvelle règle de classement mérite sa ligne dans
`test_classement_des_noms_typiques`.
VERSION 1.3 : ce fichier est le .ini de BUREAU, écrit pour Windows
(« {disque}\\Documents\\Simulations »). Sous Linux, le cœur 4.4 le refuse
(I20), à juste titre. Pour que la suite reste exécutable sur le serveur, la
fixture force le comportement Windows du cœur le temps de ces tests : ils
vérifient le classement, pas la résolution des chemins.
================================================================================
"""

from __future__ import annotations

from pathlib import Path

import pytest

from coeur import hub_core
from coeur.hub_core import charger_configuration, classer

__version__ = "1.14"

INI = Path(__file__).resolve().parents[1] / "hub_config.ini"


@pytest.fixture(scope="module")
def config():
    if not INI.is_file():
        pytest.skip("hub_config.ini absent")
    # .ini de bureau (Windows) : I20 neutralisé, voir l'en-tête (VERSION 1.3).
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(hub_core, "_ANTISLASH_REFUSE", False)
        return charger_configuration(INI, avec_local=False)


def _etapes(config):
    return sorted(config.etapes, key=lambda e: e.ordre)


@pytest.mark.parametrize("nom, etape", [
    ("chute_1m_0000.rad", "starter"),
    ("chute_1m_0001.rad", "moteur"),
    ("chute_1mA001", "animation"),
    ("chute_1mT01", "courbes"),
    ("chute_1m.vtkhdf", "vtkhdf_animation"),
    ("chute_1mT01.csv", "csv_courbes"),
    # VERSION 4.2 du .ini : les modèles de l'assistant de courbes.
    ("effort_mur.courbes.json", "modele_courbes"),
    ("effort_mur_20261119_101500.courbes.json", "modele_courbes"),
])
def test_classement_des_noms_typiques(config, nom, etape):
    assert classer(nom, _etapes(config))[0] == etape


def test_un_csv_reste_une_courbe_convertie(config):
    """La règle des modèles ne doit pas avaler les CSV, ni l'inverse."""
    assert classer("mur.courbes.csv", _etapes(config))[0] == "csv_courbes"


def test_modeles_sortie_de_l_exploitation(config):
    etape = next(e for e in config.etapes if e.identifiant == "modele_courbes")
    assert "exploitation_rad" in etape.sorties
    assert etape.outil_defaut == "assistant_courbes"
    assert "assistant_courbes" in config.outils


def test_commande_de_l_assistant(config):
    """Lancée par {pythonw}, par le lanceur de la racine ({simulhub}).

    VERSION 1.4 : depuis le rangement en paquets, bureau/hub_gui_courbes.py ne
    se lance plus directement ; lancer_courbes.py, à la racine, le fait.
    """
    commande = config.outils["assistant_courbes"].commande
    assert "{pythonw}" in commande
    assert "{simulhub}" in commande and "lancer_courbes.py" in commande
    assert (INI.parent / "lancer_courbes.py").is_file()


def test_openradioss_est_la_branche_principale(config):
    """VERSION 4.3 du .ini : la carte dessine OpenRADIOSS à la suite du tronc."""
    assert config.branche_principale().identifiant == "radioss"


def test_assistant_de_courbes_interne(config):
    """VERSION 4.4 du .ini : l'assistant s'ouvre dans la page Courbes (I19)."""
    assert config.outils["assistant_courbes"].interne == "courbes"


def test_vue3d_interne_par_defaut_des_vtkhdf(config):
    """VERSION 4.6 du .ini : un .vtkhdf s'ouvre dans la page Vue 3D (I19, G28) ;
    ParaView reste un outil déclaré (« Ouvrir avec… ») et garde les .vtk."""
    assert config.outils["vue3d"].interne == "vue3d"
    assert "lancer_vue3d.py" in config.outils["vue3d"].commande
    assert config.etape("vtkhdf_animation").outil_defaut == "vue3d"
    assert config.etape("vtk_animation").outil_defaut == "paraview"
    assert "paraview" in config.outils


def test_pages_des_etapes(config):
    """I24 (.ini 4.15) : quelles étapes la barre d'étude propose, par page.
    Le moteur (_0001.rad) n'est PAS un modèle : il n'a pas de maillage.
    .ini 4.18 : la CAO (geometrie_cao) s'ouvre aussi dans la page Modèle
    (lecture par Gmsh, chantier mailleur M1) ; SimulHub est l’outil par défaut."""
    pages = {e.identifiant: e.page for e in config.etapes if e.page}
    assert config.etape("geometrie_cao").outil_defaut == "vue3d"
    assert pages == {"geometrie_cao": "modele", "modele_simulhub": "modele",
                     "entree_inp": "modele", "starter": "modele",
                     "vtkhdf_animation": "vue3d",
                     "csv_courbes": "courbes", "modele_courbes": "courbes"}


@pytest.mark.parametrize("nom", ["hub_config.ini", "hub_config_serveur.ini"])
def test_chaque_libelle_a_sa_traduction_anglaise(nom, monkeypatch):
    """I21 : les deux .ini livrés donnent un libellé anglais à chaque section
    affichée, et une table anglaise à chaque table de codes de retour. Un
    oubli ne casserait rien (le français s'affiche) mais se verrait à l'écran."""
    import configparser
    lecteur = configparser.ConfigParser(interpolation=None)
    lecteur.optionxform = str
    lecteur.read(INI.parent / nom, encoding="utf-8")
    oublis = [s for s in lecteur.sections()
              if ("libelle" in lecteur[s] and not lecteur[s].get("libelle_en", "").strip())
              or ("codes_retour" in lecteur[s] and "codes_retour_en" not in lecteur[s])]
    assert not oublis, f"{nom} : sans traduction anglaise : {oublis}"
    monkeypatch.setattr(hub_core, "_ANTISLASH_REFUSE", False)   # .ini de bureau, I20
    anglais = charger_configuration(INI.parent / nom, langue="en", avec_local=False)
    francais = charger_configuration(INI.parent / nom, langue="fr", avec_local=False)
    assert [p.identifiant for p in anglais.phases] == [p.identifiant for p in francais.phases]


def test_racine_des_demonstrations(config):
    """VERSION 4.7 du .ini : `exemples/` est déclaré comme racine, relatif à
    SimulHub ({simulhub}) pour rester portable (I17) ; la racine personnelle
    r1 reste en tête."""
    assert config.racines_brutes[0] == "{disque}\\Documents\\Simulations"
    assert "{simulhub}\\exemples" in config.racines_brutes


def test_fichier_local_et_cles_personnelles(config):
    """.ini 4.9 (I22, R12) : le livré déclare le fichier local, et
    `cles_personnelles` couvre TOUT ce que la boîte Réglages sait modifier.
    Une clé modifiable mais non couverte serait perdue à la migration d'un
    ancien .ini, sans message."""
    from coeur.hub_reglages import est_personnelle, motifs_personnels
    assert config.chemin_local is not None
    assert config.chemin_local.name == "hub_config_local.ini"
    motifs = motifs_personnels(INI)
    modifiables = [("general", c) for c in ("profondeur_etude", "dossiers_ignores",
                                            "prefixe_ignore", "dossier_outils")]
    modifiables += [("interface", "seuil_repli"), ("nouvelle_etude", "sous_dossiers"),
                    ("racines", "r1")]
    modifiables += [(f"outil:{i}", "commande") for i in config.outils]
    for env in config.environnements.values():
        modifiables += [(f"environnement:{env.identifiant}", c)
                        for c in list(env.variables) + ["PATH"]]
    oublis = [m for m in modifiables if not est_personnelle(*m, motifs)]
    assert not oublis, f"clés modifiables non couvertes par cles_personnelles : {oublis}"
    # Et aucune règle du pipeline n'est déclarée personnelle (R12).
    assert not est_personnelle("etape:modele", "motif", motifs)


def test_dossiers_livres_et_outils_installables(config):
    """.ini 4.10 (IN3 de hub_installation) : les dossiers de outils/ livrés
    dans le dépôt sont déclarés, donc jamais remplacés par un zip ; et
    l'onglet « Outils externes » propose bien les programmes externes.
    On ne parcourt PAS outils/ sur le disque : sur un poste réel il contient
    aussi PrePoMax, ParaView..., installés à côté."""
    from coeur.hub_installation import outils_installables
    livres = {d.lower() for d in config.dossiers_livres}
    assert {"radedit", "vtkhdf", "inp2rad", "langues", "veilleur"} <= livres
    for dossier in config.dossiers_livres:
        assert (INI.parent / "outils" / dossier).is_dir(), dossier
    dossiers = [i.dossier for i in outils_installables(config)]
    assert {"PrePoMax", "ParaView", "OpenRADIOSS", "Notepad++"} <= set(dossiers)
    assert not livres & {d.lower() for d in dossiers}


def test_fichier_modele_simulhub(config):
    """I25 (.ini 4.19) : [modele_simulhub] lu ; l'étape qui classe le fichier
    modèle reconnaît la MÊME extension, et l'ouvre dans SimulHub (vue3d,
    aiguillé vers la page Modèle)."""
    from coeur.hub_core import chemin_modele_simulhub
    assert config.modele_extension == ".shm"
    etape = config.etape("modele_simulhub")
    assert etape.outil_defaut == "vue3d" and etape.page == "modele"
    assert etape.regex.fullmatch("bride" + config.modele_extension)
    assert chemin_modele_simulhub(config, Path("E/geometrie/bride.step")) == Path("E/modele/bride.shm")


def test_solveur_telechargeable_par_l_installeur(config):
    """I26, .ini 4.22 : la section désigne un dossier que les outils utilisent."""
    from coeur.hub_installation import outils_installables
    source = config.telechargements["openradioss"]
    assert (source.depot, source.fichier) == ("OpenCourant/OpenCourant", "OpenCourant_win64.zip")
    outil = next(i for i in outils_installables(config) if i.dossier == source.dossier)
    # Noms réels du zip latest-20261011.
    assert set(outil.executables) == {f"exec/{n}_win64.exe" for n in (
        "starter", "engine", "anim_to_vtk", "th_to_csv")}


def test_courbes_converties_rangees(config):
    """.ini 4.23 : th_to_csv écrit à côté du Txx, SimulHub range le .csv dans resultats/csv."""
    outil = config.outils["th_to_csv"]
    assert (outil.sortie, outil.extension_sortie, outil.sous_dossier_sortie) == ("voisin", ".csv", "resultats/csv")
