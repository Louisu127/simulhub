"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_installation.py
================================================================================

Ce que ces tests protègent :
  - la correction du fichier python3XX._pth du Python embeddable (B1) :
    `import site` activé, `..` ajouté, rien d'autre touché, idempotente ;
  - la conservation du fichier d'origine, une seule fois (B2) ;
  - l'absence de ._pth (pas un Python embeddable) et le refus de plusieurs
    ._pth (B3) ;
  - get-pip.py local préféré au téléchargement, et le message utile quand le
    téléchargement échoue (B4).

Ce qui n'est PAS testé ici : l'exécution réelle de get-pip.py et le
démarrage d'un vrai python.exe embeddable. Le second a été vérifié à la main
le 2026-10-27 (sous Linux, avec un ._pth reproduit) : sans `..`, un script ne
voit pas ses modules voisins ; avec, il les voit quel que soit le dossier
courant. À refaire sur le poste Windows au premier lancement.
================================================================================
"""

from __future__ import annotations

__version__ = "0.1"

import urllib.request

import pytest

import rad_installation as ri

# Contenu livré dans python-3.13.x-embed-amd64.zip (python313._pth).
PTH_OFFICIEL = "python313.zip\n.\n\n# Uncomment to run site.main() automatically\n#import site\n"


def test_correction_du_pth_officiel():
    texte, changements = ri.corriger_pth(PTH_OFFICIEL)
    assert texte.splitlines() == [
        "python313.zip", ".", "",
        "# Uncomment to run site.main() automatically",
        "..", "import site",
    ]
    assert len(changements) == 2


def test_correction_idempotente():
    """B1 : relancer l'installeur ne change plus rien."""
    une_fois, _ = ri.corriger_pth(PTH_OFFICIEL)
    deux_fois, changements = ri.corriger_pth(une_fois)
    assert deux_fois == une_fois and changements == []


@pytest.mark.parametrize("ligne", ["# import site", "#  import site", "##import site"])
def test_variantes_de_commentaire(ligne):
    texte, _ = ri.corriger_pth(f"python313.zip\n.\n{ligne}\n")
    assert "import site" in texte.splitlines() and ligne not in texte.splitlines()


def test_import_site_absent_ajoute_a_la_fin():
    """Cas limite : ._pth réduit à la bibliothèque standard."""
    texte, changements = ri.corriger_pth("python313.zip\n")
    assert texte.splitlines() == ["python313.zip", "..", "import site"]
    assert len(changements) == 2


def test_parent_deja_present_non_duplique():
    texte, changements = ri.corriger_pth("python313.zip\n..\n#import site\n")
    assert texte.splitlines().count("..") == 1
    assert changements == ["« import site » activé (site-packages, donc pip et PySide6)"]


def test_autres_lignes_conservees_dans_l_ordre():
    source = "python313.zip\n.\nLib\\extra\n#import site\n"
    texte, _ = ri.corriger_pth(source)
    assert texte.splitlines()[:3] == ["python313.zip", ".", "Lib\\extra"]


def test_fins_de_ligne_windows_en_entree():
    texte, _ = ri.corriger_pth(PTH_OFFICIEL.replace("\n", "\r\n"))
    assert "import site" in texte.splitlines() and ".." in texte.splitlines()


# --- sur le disque (B2, B3) ---------------------------------------------------

def test_preparer_pth_ecrit_et_garde_l_original(tmp_path):
    pth = tmp_path / "python313._pth"
    pth.write_text(PTH_OFFICIEL, encoding="utf-8")
    messages = ri.preparer_pth(tmp_path)
    assert "corrigé" in messages[0]
    assert ".." in pth.read_text(encoding="utf-8").splitlines()
    original = tmp_path / "python313._pth.original"
    assert original.read_text(encoding="utf-8") == PTH_OFFICIEL
    # Pas de fichier temporaire laissé derrière.
    assert sorted(p.name for p in tmp_path.iterdir()) == ["python313._pth",
                                                           "python313._pth.original"]


def test_original_jamais_ecrase(tmp_path):
    """B2 : une seconde correction (fichier remis à la main) garde le premier original."""
    pth = tmp_path / "python313._pth"
    pth.write_text(PTH_OFFICIEL, encoding="utf-8")
    ri.preparer_pth(tmp_path)
    pth.write_text("python313.zip\n#import site\n", encoding="utf-8")
    ri.preparer_pth(tmp_path)
    assert (tmp_path / "python313._pth.original").read_text(encoding="utf-8") == PTH_OFFICIEL


def test_deuxieme_passage_ne_touche_rien(tmp_path):
    pth = tmp_path / "python313._pth"
    pth.write_text(PTH_OFFICIEL, encoding="utf-8")
    ri.preparer_pth(tmp_path)
    avant = pth.read_bytes()
    assert "déjà prêt" in ri.preparer_pth(tmp_path)[0]
    assert pth.read_bytes() == avant


def test_sans_pth_rien_a_faire(tmp_path):
    """B3 : WinPython ou Python classique."""
    assert "rien à corriger" in ri.preparer_pth(tmp_path)[0]
    assert list(tmp_path.iterdir()) == []


def test_plusieurs_pth_refuses(tmp_path):
    for nom in ("python313._pth", "python312._pth"):
        (tmp_path / nom).write_text(PTH_OFFICIEL, encoding="utf-8")
    with pytest.raises(ri.ErreurInstallation, match="Plusieurs"):
        ri.preparer_pth(tmp_path)


# --- get-pip.py (B4) ------------------------------------------------------------

def test_get_pip_local_prefere(tmp_path, monkeypatch):
    """Aucun accès réseau quand le fichier est posé dans le dossier de RadEdit."""
    (tmp_path / "get-pip.py").write_text("# local", encoding="utf-8")
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda *a, **k: pytest.fail("réseau appelé"))
    chemin, provenance = ri.obtenir_get_pip(tmp_path, tmp_path / "autre.py")
    assert chemin == tmp_path / "get-pip.py" and "local" in provenance


def test_telechargement_impossible_explique_quoi_faire(tmp_path, monkeypatch):
    def refuse(*_a, **_k):
        raise OSError("proxy refusé")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    with pytest.raises(ri.ErreurInstallation) as erreur:
        ri.obtenir_get_pip(tmp_path, tmp_path / "get-pip.py")
    message = str(erreur.value)
    assert ri.URL_GET_PIP in message and str(tmp_path) in message


def test_main_usage_et_code_de_retour(capsys):
    """B5 : commande inconnue -> 1 et l'usage affiché."""
    assert ri.main(["autre"]) == 1
    assert "Usage" in capsys.readouterr().out
