# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_actions_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0
================================================================================

CE QUE CE FICHIER VERIFIE
-------------------------
Les deux écritures ajoutées à hub_actions en version 2.7 pour l'assistant de
courbes (invariant A9) :
  - ecrire_fichier_neuf : n'écrase jamais rien (A2) ;
  - remplacer_modele_courbes : seule réécriture de SimulHub, accordée
    uniquement quand le fichier en place ET le nouveau contenu portent la
    signature des modèles.

Fichier séparé de test_hub_actions.py pour ne pas réécrire ce dernier depuis
une copie peut-être périmée. Il peut y être fusionné plus tard.

Ces tests n'importent PAS hub_courbes : hub_actions ne doit dépendre ni de lui
ni de numpy. La signature est donc écrite ici en clair.
================================================================================
"""

from __future__ import annotations

import json

import pytest

from coeur.hub_actions import ErreurAction, ecrire_fichier_neuf, remplacer_modele_courbes

__version__ = "1.0"

SIGNATURE = "simulhub-courbes"


def modele(titre: str) -> bytes:
    return json.dumps({"format": SIGNATURE, "version_format": 1, "titre": titre}).encode("utf-8")


# =============================================================================
# ecrire_fichier_neuf (A2, A9)
# =============================================================================

def test_ecriture_neuve(tmp_path):
    chemin = ecrire_fichier_neuf(tmp_path / "courbe.png", b"\x89PNG...")
    assert chemin.read_bytes() == b"\x89PNG..."


def test_jamais_d_ecrasement(tmp_path):
    existant = tmp_path / "resultats.csv"
    existant.write_bytes(b"temps;force\n")
    with pytest.raises(ErreurAction, match="existe déjà"):
        ecrire_fichier_neuf(existant, b"autre chose")
    assert existant.read_bytes() == b"temps;force\n"


def test_dossier_du_meme_nom_refuse(tmp_path):
    (tmp_path / "export.csv").mkdir()
    with pytest.raises(ErreurAction):
        ecrire_fichier_neuf(tmp_path / "export.csv", b"x")


def test_dossier_parent_absent_refuse_sans_le_creer(tmp_path):
    with pytest.raises(ErreurAction, match="introuvable"):
        ecrire_fichier_neuf(tmp_path / "absent" / "a.png", b"x")
    assert not (tmp_path / "absent").exists()


def test_aucun_provisoire_laisse(tmp_path):
    ecrire_fichier_neuf(tmp_path / "a.csv", b"1;2\r\n")
    assert [p.name for p in tmp_path.iterdir()] == ["a.csv"]


def test_contenu_vide_accepte(tmp_path):
    """Cas limite : un fichier vide reste une écriture neuve valable."""
    assert ecrire_fichier_neuf(tmp_path / "vide.csv", b"").read_bytes() == b""


# =============================================================================
# remplacer_modele_courbes (A9)
# =============================================================================

def test_remplacement_d_un_modele(tmp_path):
    chemin = tmp_path / "mur.courbes.json"
    chemin.write_bytes(modele("ancien"))
    remplacer_modele_courbes(chemin, modele("nouveau"), SIGNATURE)
    assert json.loads(chemin.read_text(encoding="utf-8"))["titre"] == "nouveau"


def test_modele_absent_ecrit_comme_neuf(tmp_path):
    chemin = remplacer_modele_courbes(tmp_path / "m.courbes.json", modele("a"), SIGNATURE)
    assert chemin.is_file()


def test_fichier_de_simulation_renomme_protege(tmp_path):
    """Le cas pour lequel A9 regarde le contenu et non le nom."""
    chemin = tmp_path / "mur.courbes.json"
    chemin.write_bytes(b"temps;force\n0;1\n")
    with pytest.raises(ErreurAction, match="n'est pas un modèle"):
        remplacer_modele_courbes(chemin, modele("x"), SIGNATURE)
    assert chemin.read_bytes() == b"temps;force\n0;1\n"


def test_json_d_un_autre_format_protege(tmp_path):
    chemin = tmp_path / "etat.json"
    chemin.write_bytes(json.dumps({"format": "simulhub-etat"}).encode())
    with pytest.raises(ErreurAction):
        remplacer_modele_courbes(chemin, modele("x"), SIGNATURE)


def test_nouveau_contenu_sans_signature_refuse(tmp_path):
    """L'appelant ne peut pas glisser autre chose qu'un modèle par ce chemin."""
    chemin = tmp_path / "m.courbes.json"
    chemin.write_bytes(modele("a"))
    with pytest.raises(ErreurAction, match="pas un modèle"):
        remplacer_modele_courbes(chemin, b"0;1\n", SIGNATURE)
    assert json.loads(chemin.read_text(encoding="utf-8"))["titre"] == "a"


def test_signature_vide_refusee(tmp_path):
    """Cas limite : une signature vide accepterait tout JSON sans clé « format »."""
    chemin = tmp_path / "m.json"
    chemin.write_bytes(b"{}")
    with pytest.raises(ErreurAction, match="vide"):
        remplacer_modele_courbes(chemin, b"{}", "")


def test_binaire_en_place_protege(tmp_path):
    chemin = tmp_path / "A001.courbes.json"
    chemin.write_bytes(b"\x00\xff\xfe binaire")
    with pytest.raises(ErreurAction):
        remplacer_modele_courbes(chemin, modele("x"), SIGNATURE)
