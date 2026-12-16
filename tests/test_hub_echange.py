# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_echange.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : tests passant aussi sous Windows) ; 1.0 (2026-12-14)
================================================================================
Tests de hub_echange (X1–X6) et du découpage de commande du veilleur (Y1).
Tout se passe dans tmp_path : un faux /etudes et un faux /echange. Le
« lancement » est une fonction Python qui note ce qu'on lui passe.
================================================================================
"""

from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path

import pytest

from coeur import hub_echange as h

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "veilleur"))
import veilleur_outil  # noqa: E402

__version__ = "1.1"


@pytest.fixture
def lieux(tmp_path):
    etudes = tmp_path / "etudes"
    echange = tmp_path / "echange"
    fichier = etudes / "projet" / "etude" / "modele.pmx"
    fichier.parent.mkdir(parents=True)
    fichier.write_text("x")
    echange.mkdir()
    return etudes, echange, fichier


# --- X6 ----------------------------------------------------------------------

@pytest.mark.parametrize("commande, genre, cible", [
    ("echange:prepomax", h.ACTION_ECHANGE, "prepomax"),
    ("  lien:/vue3d?fichier={fichier} ", h.ACTION_LIEN, "/vue3d?fichier={fichier}"),
    ("telecharger", h.ACTION_TELECHARGER, ""),
    ('starter -i "{fichier}"', h.ACTION_COMMANDE, 'starter -i "{fichier}"'),
    # Un mot qui COMMENCE comme un préfixe sans les deux-points reste une commande.
    ("lienzo arg", h.ACTION_COMMANDE, "lienzo arg"),
])
def test_action_de_commande(commande, genre, cible):
    assert h.action_de_commande(commande) == h.Action(genre, cible)


@pytest.mark.parametrize("commande", ["echange:", "echange:../x", "echange:PrePoMax", "lien:  "])
def test_prefixe_mal_forme_refuse(commande):
    with pytest.raises(h.ErreurEchange):
        h.action_de_commande(commande)


def test_adresse_du_lien():
    assert h.adresse_du_lien("/vue3d?fichier={fichier}", "/etudes/a b/c.vtkhdf") == \
        "/vue3d?fichier=/etudes/a%20b/c.vtkhdf"
    adresses = {"radedit": "https://{hote}:7072"}
    assert h.adresse_du_lien("@radedit/?fichier={fichier}", "/etudes/x.rad", adresses, "serv") == \
        "https://serv:7072/?fichier=/etudes/x.rad"
    with pytest.raises(h.ErreurEchange):
        h.adresse_du_lien("@inconnu/x", "/f", adresses)


# --- X2 ----------------------------------------------------------------------

def test_sous_racine_accepte(lieux):
    etudes, _, fichier = lieux
    assert h.verifier_sous_racine(fichier, etudes) == fichier.resolve()


def test_sortie_par_points_refusee(lieux, tmp_path):
    etudes, _, _ = lieux
    dehors = tmp_path / "secret.txt"
    dehors.write_text("s")
    with pytest.raises(h.ErreurEchange):
        h.verifier_sous_racine(etudes / ".." / "secret.txt", etudes)


@pytest.mark.usefixtures("liens_symboliques")      # WinError 1314 sans privilège
def test_lien_qui_sort_refuse(lieux, tmp_path):
    etudes, _, _ = lieux
    dehors = tmp_path / "secret.txt"
    dehors.write_text("s")
    lien = etudes / "projet" / "lien.pmx"
    lien.symlink_to(dehors)
    with pytest.raises(h.ErreurEchange):
        h.verifier_sous_racine(lien, etudes)


def test_chemin_relatif_ou_absent_refuse(lieux):
    etudes, _, fichier = lieux
    with pytest.raises(h.ErreurEchange):
        h.verifier_sous_racine("projet/etude/modele.pmx", etudes)
    with pytest.raises(h.ErreurEchange):
        h.verifier_sous_racine(fichier.with_name("absent.pmx"), etudes)


def test_chemin_wine():
    assert h.chemin_wine("/etudes/p/e/m.pmx") == "E:\\p\\e\\m.pmx"
    with pytest.raises(h.ErreurEchange):
        h.chemin_wine("/tmp/m.pmx")


# --- Aller-retour complet (X1, X3, X4) ---------------------------------------

def test_aller_retour(lieux):
    etudes, echange, fichier = lieux
    ident = h.deposer_demande(echange, "prepomax", fichier, etudes, (".pmx",))
    # X1 : rien d'écrit hors de /echange, aucun temporaire laissé.
    assert [p.name for p in fichier.parent.iterdir()] == ["modele.pmx"]
    demandes = h.demandes_en_attente(echange, "prepomax")
    assert len(demandes) == 1 and ident in demandes[0].name
    assert h.lire_reponse(echange, "prepomax", ident) is None

    lances = []
    reponse = h.traiter_demande(demandes[0], echange, "prepomax", etudes, lances.append)
    assert reponse.statut == h.STATUT_OUVERT
    assert lances == [fichier.resolve()]
    assert h.demandes_en_attente(echange, "prepomax") == []

    lue = h.lire_reponse(echange, "prepomax", ident)
    assert lue.statut == h.STATUT_OUVERT
    # La réponse est consommée.
    assert h.lire_reponse(echange, "prepomax", ident) is None


def test_extension_refusee_au_depot(lieux):
    etudes, echange, fichier = lieux
    with pytest.raises(h.ErreurEchange):
        h.deposer_demande(echange, "prepomax", fichier, etudes, (".inp",))


def test_seul_le_chemin_est_lu(lieux):
    """X3 : un champ « commande » glissé dans la demande n'a aucun effet."""
    etudes, echange, fichier = lieux
    ident = h.deposer_demande(echange, "prepomax", fichier, etudes)
    demande = h.demandes_en_attente(echange, "prepomax")[0]
    donnees = json.loads(demande.read_text())
    donnees["commande"] = "rm -rf /"
    demande.write_text(json.dumps(donnees))
    lances = []
    h.traiter_demande(demande, echange, "prepomax", etudes, lances.append)
    assert lances == [fichier.resolve()]
    assert h.lire_reponse(echange, "prepomax", ident).statut == h.STATUT_OUVERT


def test_fichier_hors_racine_refuse_par_le_veilleur(lieux, tmp_path):
    """X2, second contrôle : une demande forgée à la main est refusée."""
    etudes, echange, _ = lieux
    dehors = tmp_path / "secret.pmx"
    dehors.write_text("s")
    ident = "0123456789abcdef"
    demande = echange / "prepomax" / "demandes" / f"20261214T120000000000_{ident}.json"
    demande.parent.mkdir(parents=True)
    demande.write_text(json.dumps({"version": 1, "id": ident, "fichier": str(dehors)}))
    lances = []
    reponse = h.traiter_demande(demande, echange, "prepomax", etudes, lances.append)
    assert lances == [] and reponse.statut == h.STATUT_REFUSE
    assert h.lire_reponse(echange, "prepomax", ident).statut == h.STATUT_REFUSE


def test_demande_illisible_rejetee_avec_reponse(lieux):
    """X4 : mise de côté dans rejetees/, et refus si l'identifiant est lisible."""
    etudes, echange, _ = lieux
    ident = "fedcba9876543210"
    demande = echange / "prepomax" / "demandes" / f"20261214T120000000000_{ident}.json"
    demande.parent.mkdir(parents=True)
    demande.write_text("{pas du json")
    reponse = h.traiter_demande(demande, echange, "prepomax", etudes, lambda f: None)
    assert reponse.statut == h.STATUT_REFUSE
    assert (echange / "prepomax" / "rejetees" / demande.name).is_file()
    assert not demande.exists()


def test_demande_sans_identifiant_lisible(lieux):
    etudes, echange, _ = lieux
    demande = echange / "prepomax" / "demandes" / "nimporte.json"
    demande.parent.mkdir(parents=True)
    demande.write_text("{}")
    assert h.traiter_demande(demande, echange, "prepomax", etudes, lambda f: None) is None
    assert (echange / "prepomax" / "rejetees" / "nimporte.json").is_file()


def test_echec_du_lancement_donne_un_refus(lieux):
    etudes, echange, fichier = lieux
    ident = h.deposer_demande(echange, "prepomax", fichier, etudes)

    def lancer(_):
        raise OSError("wine introuvable")
    demande = h.demandes_en_attente(echange, "prepomax")[0]
    h.traiter_demande(demande, echange, "prepomax", etudes, lancer)
    reponse = h.lire_reponse(echange, "prepomax", ident)
    assert reponse.statut == h.STATUT_REFUSE and "wine introuvable" in reponse.message


def test_retirer_une_demande_sans_reponse(lieux):
    etudes, echange, fichier = lieux
    ident = h.deposer_demande(echange, "prepomax", fichier, etudes)
    assert h.retirer_demande(echange, "prepomax", ident) is True
    assert h.demandes_en_attente(echange, "prepomax") == []
    assert h.retirer_demande(echange, "prepomax", ident) is False


def test_ordre_de_traitement(lieux):
    etudes, echange, fichier = lieux
    ids = [h.deposer_demande(echange, "prepomax", fichier, etudes) for _ in range(3)]
    noms = [p.name for p in h.demandes_en_attente(echange, "prepomax")]
    assert [n.split("_")[1][:-5] for n in noms] == ids


def test_reponse_illisible_est_un_refus(lieux):
    _, echange, _ = lieux
    ident = "00112233445566778899"
    chemin = echange / "prepomax" / "reponses" / f"{ident}.json"
    chemin.parent.mkdir(parents=True)
    chemin.write_text("[]")
    assert h.lire_reponse(echange, "prepomax", ident).statut == h.STATUT_REFUSE


# --- Y1 : découpage de la commande du veilleur -------------------------------

def test_chemin_avec_espaces_reste_un_argument():
    arguments = veilleur_outil.construire_arguments(
        'ouvrir_prepomax.sh "{fichier_wine}"', Path("/etudes/a b/c; rm.pmx"), "/etudes", "E:")
    assert arguments == ["ouvrir_prepomax.sh", "E:\\a b\\c; rm.pmx"]


def test_logiciel_qui_s_arrete_aussitot_donne_un_refus(tmp_path):
    """Y4."""
    fichier = tmp_path / "m.pmx"
    fichier.write_text("x")
    # Le « logiciel » est l'interpréteur Python lui-même : « false » et
    # « sleep » n'existent pas sous Windows (WinError 2). Son chemin est écrit
    # avec « / » et cité, car la commande est découpée par shlex à la mode
    # Linux, qui mangerait les antislashs de « C:\\...\\python.exe ».
    python = shlex.quote(Path(sys.executable).as_posix())
    with pytest.raises(h.ErreurEchange, match="code 1"):
        veilleur_outil.lanceur(f'{python} -c "import sys; sys.exit(1)" {{fichier}}',
                               str(tmp_path), "E:", attente=2)(fichier)
    veilleur_outil.lanceur(f'{python} -c "import time; time.sleep(5)"',
                           str(tmp_path), "E:", attente=0.2)(fichier)   # toujours en vie : ouvert
