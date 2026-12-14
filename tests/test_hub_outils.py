# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_outils.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3
================================================================================

ROLE DU MODULE
--------------
Tests du module de lancement. Aucun test ne démarre réellement un processus :
on vérifie ce qui est CONSTRUIT (commande découpée, environnement) avant qu'il
ne parte vers subprocess. C'est là que sont les erreurs coûteuses — une
variable non substituée ou un PATH écrasé ne se voit qu'au moment où un
solveur échoue, plusieurs minutes plus tard, avec un message inutile.

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. O5 : le PATH est ETENDU, jamais remplacé. Un PATH remplacé priverait le
   processus de tout le système, et le symptôme serait un « DLL introuvable »
   sans rapport apparent avec SimulHub.
2. Le découpage sans shell (O1) sur des chemins Windows contenant espaces et
   antislashs, qui est le cas normal ici.
3. La substitution : une variable oubliée doit rester VISIBLE dans la commande
   plutôt que de disparaître.
================================================================================
"""

from __future__ import annotations

from pathlib import Path

import pytest

from coeur.hub_core import Environnement, Fichier, Unite, charger_configuration
from coeur.hub_outils import (
    ErreurOutil,
    construire_environnement,
    decouper,
    interpreteur_console,
    resoudre,
    variables_pour,
    variables_pour_unite,
)

INI = """
[general]
profondeur_etude = 3
prefixe_ignore = _
dossier_outils = outils

[racines]
r1 = {racine}

[environnement:openradioss]
OPENRADIOSS_PATH = {{outils}}\\OpenRADIOSS
RAD_CFG_PATH = {{OPENRADIOSS_PATH}}\\hm_cfg_files
KMP_STACKSIZE = 400m
PATH = {{OPENRADIOSS_PATH}}\\exec;{{OPENRADIOSS_PATH}}\\extlib\\hm_reader\\win64

[etape:modele]
libelle = Modele
motif = (?P<base>.+)\\.pmx
ordre = 10
depart = non
outil_defaut = prepomax

[outil:prepomax]
libelle = PrePoMax
commande = "{{outils}}\\PrePoMax\\PrePoMax.exe" -f "{{fichier}}"

[outil:starter]
libelle = Starter
environnement = openradioss
commande = "{{outils}}\\OpenRADIOSS\\exec\\starter_win64.exe" -i "{{fichier}}"
"""


@pytest.fixture
def config(tmp_path):
    chemin_ini = tmp_path / "config.ini"
    chemin_ini.write_text(INI.format(racine=tmp_path / "simu"), encoding="utf-8")
    return charger_configuration(chemin_ini)


@pytest.fixture
def fichier(tmp_path):
    chemin = tmp_path / "simu" / "boitier" / "chute_1m" / "modele" / "chute_1m.pmx"
    chemin.parent.mkdir(parents=True)
    chemin.write_text("", encoding="utf-8")
    return Fichier(
        chemin=chemin, etape="modele", base="chute_1m", index=None,
        taille=0, horodatage=0.0, sous_chemin="modele",
    )


# =============================================================================
# Substitution et découpage
# =============================================================================

def test_variables_disponibles(config, fichier, tmp_path):
    variables = variables_pour(fichier, fichier.chemin.parent.parent, config)
    assert variables["nom"] == "chute_1m.pmx"
    assert variables["base"] == "chute_1m"
    assert variables["outils"] == str(tmp_path / "outils")
    # {python} doit toujours désigner un interpréteur réel, sinon les outils
    # qui sont des scripts (inp2rad) ne se lanceraient pas.
    assert Path(variables["python"]).is_file()


def test_python_est_la_version_console():
    """SimulHub tourne sous pythonw.exe ; un script lancé par lui n'a pas de
    sortie standard. On doit donc toujours obtenir python.exe."""
    assert not interpreteur_console().lower().endswith("pythonw.exe")


def test_variable_inconnue_reste_visible():
    """Choix inverse de celui du .ini : ici, on veut voir l'erreur dans la
    commande affichée plutôt que d'empêcher le lancement."""
    assert resoudre("outil {inexistant}", {"a": "b"}) == "outil {inexistant}"


def test_decoupage_chemin_windows_avec_espaces():
    """O1 : sans shell, un chemin entre guillemets doit rester UN argument, et
    les antislashs ne doivent pas être vus comme des échappements."""
    morceaux = decouper('"C:\\Program Files\\Outil\\x.exe" -i "D:\\Etudes\\a b\\m.rad"')
    assert morceaux[0] == "C:\\Program Files\\Outil\\x.exe"
    assert morceaux[-1] == "D:\\Etudes\\a b\\m.rad"


def test_commande_vide_refusee():
    with pytest.raises(ErreurOutil):
        decouper("   ")


# =============================================================================
# Environnement (O5) — les tests les plus importants du module
# =============================================================================

def test_sans_environnement_on_herite(config):
    """None signifie « ne rien transmettre » : le processus hérite du nôtre."""
    outil = config.outils["prepomax"]
    assert construire_environnement(config.environnement_de(outil)) is None


def test_variables_resolues_depuis_le_ini(config):
    env = config.environnement("openradioss")
    assert env.variables["RAD_CFG_PATH"].endswith("OpenRADIOSS\\hm_cfg_files")
    assert env.variables["KMP_STACKSIZE"] == "400m"
    # PATH ne doit jamais atterrir dans les variables : il est traité à part.
    assert "PATH" not in env.variables
    assert len(env.chemins) == 2


def test_path_est_etendu_jamais_remplace(config):
    """O5. Un PATH remplacé se manifeste par un « DLL introuvable » sans
    rapport apparent avec SimulHub : c'est le test à ne pas perdre."""
    base = {"PATH": "C:\\Windows;C:\\Windows\\System32", "AUTRE": "conserve"}
    resultat = construire_environnement(config.environnement("openradioss"), base=base)
    assert "C:\\Windows\\System32" in resultat["PATH"]
    assert resultat["AUTRE"] == "conserve"
    # Les dossiers de l'outil passent DEVANT ceux du poste.
    assert resultat["PATH"].index("OpenRADIOSS") < resultat["PATH"].index("C:\\Windows")


def test_path_absent_du_poste(config):
    """Cas limite : environnement de départ sans PATH du tout."""
    resultat = construire_environnement(config.environnement("openradioss"), base={})
    assert resultat["PATH"].startswith(str(Path(resultat["OPENRADIOSS_PATH"])))
    assert not resultat["PATH"].endswith(";")


def test_environnement_sans_chemins():
    """Un environnement qui ne déclare aucun PATH ne doit pas en inventer un."""
    env = Environnement(identifiant="x", variables={"A": "1"}, chemins=())
    resultat = construire_environnement(env, base={"PATH": "C:\\Windows"})
    assert resultat["PATH"] == "C:\\Windows"
    assert resultat["A"] == "1"


def test_outil_relie_a_son_environnement(config):
    """Le lien outil -> environnement doit traverser tout le chargement."""
    resultat = construire_environnement(
        config.environnement_de(config.outils["starter"]), base={}
    )
    assert "RAD_CFG_PATH" in resultat


# =============================================================================
# Lancement suivi (O6)
# =============================================================================
# Ces tests lancent de VRAIS processus, mais uniquement l'interpréteur Python
# courant sur du code écrit ici. Aucun outil externe n'est nécessaire, et rien
# ne dépend du poste.

import subprocess  # noqa: E402 — placé ici pour rester près des tests concernés
import sys  # noqa: E402
import time  # noqa: E402

from coeur.hub_outils import Execution, lancer_et_suivre  # noqa: E402


def _commande(code: str) -> list[str]:
    return [sys.executable, "-c", code]


def test_sortie_transmise_ligne_par_ligne():
    """C'est ce qui permet de suivre un calcul long au lieu de l'attendre."""
    lignes: list[str] = []
    code = lancer_et_suivre(
        _commande("print('CYCLE 1'); print('CYCLE 2')"),
        sur_ligne=lignes.append,
    )
    assert code == 0
    assert lignes == ["CYCLE 1", "CYCLE 2"]


def test_code_de_retour_non_nul_remonte():
    """Un solveur qui echoue doit etre distingue d'un solveur qui reussit."""
    assert lancer_et_suivre(_commande("import sys; sys.exit(3)")) == 3


def test_sortie_erreur_melee_a_la_sortie_standard():
    """RADIOSS ecrit sur les deux flux ; on ne veut pas en perdre la moitie."""
    lignes: list[str] = []
    lancer_et_suivre(
        _commande("import sys; print('normal'); print('erreur', file=sys.stderr)"),
        sur_ligne=lignes.append,
    )
    assert set(lignes) == {"normal", "erreur"}


def test_processus_ne_bloque_pas_sur_une_saisie():
    """Piege reel : inp2rad appelle input(). Sans stdin ferme, on attendrait
    indefiniment. Le test echoue par expiration si la protection saute."""
    debut = time.time()
    code = lancer_et_suivre(_commande("input()"))
    assert code != 0
    assert time.time() - debut < 10


def test_interruption(tmp_path):
    """Arreter un calcul doit rendre la main rapidement."""
    execution = Execution()
    lignes: list[str] = []

    def sur_ligne(ligne: str) -> None:
        lignes.append(ligne)
        execution.arreter()  # on coupe des la premiere ligne

    debut = time.time()
    code = lancer_et_suivre(
        _commande("import time, sys\nfor i in range(100):\n"
                  "    print(i, flush=True); time.sleep(0.2)"),
        sur_ligne=sur_ligne,
        execution=execution,
    )
    assert code != 0
    assert len(lignes) < 20
    assert time.time() - debut < 10


def test_redirection_ecrit_les_octets_tels_quels(tmp_path):
    """anim_to_vtk ecrit le VTK sur la sortie standard : il faut la rediriger.

    PROPRIETE PROTEGEE : SimulHub n'applique AUCUNE transformation. Le fichier
    contient exactement les octets emis par le processus.

    Le processus d'essai ecrit par `sys.stdout.buffer`, qui court-circuite le
    mode texte. C'est volontaire : en passant par `sys.stdout`, Python
    traduirait lui-meme \\n en \\r\\n sous Windows et le test mesurerait le
    comportement de l'interpreteur d'essai au lieu de celui de SimulHub. Voir
    le test suivant pour ce cas-la.
    """
    cible = tmp_path / "sortie.vtk"
    lignes: list[str] = []
    code = lancer_et_suivre(
        _commande("import sys; sys.stdout.buffer.write(b'# vtk DataFile\\n');"
                  " print('avertissement', file=sys.stderr)"),
        sur_ligne=lignes.append,
        fichier_sortie=cible,
    )
    assert code == 0
    assert cible.read_bytes() == b"# vtk DataFile\n"
    # Seule la sortie d'erreur remonte en lignes, la sortie standard est dans
    # le fichier.
    assert lignes == ["avertissement"]


def test_redirection_ne_reencode_pas(tmp_path):
    """CAS LIMITE : le vrai piege est l'UTF-16, pas la fin de ligne.

    Une redirection depuis PowerShell produit de l'UTF-16 avec marque d'ordre
    des octets, que ParaView refuse d'ouvrir. En ecrivant les octets depuis
    Python on l'evite. On verifie donc l'absence de BOM et d'octets nuls, qui
    sont la signature de l'UTF-16.

    On NE verifie PAS la fin de ligne : elle appartient a l'outil. Sous
    Windows, un programme console qui ecrit en mode texte emet du CRLF, et
    c'est SimulHub qui aurait tort de le corriger — retirer un \\r au milieu
    d'une eventuelle section binaire corromprait le fichier sans un mot.
    """
    cible = tmp_path / "sortie.vtk"
    code = lancer_et_suivre(
        _commande("import sys; sys.stdout.write('# vtk DataFile\\ndonnees\\n')"),
        fichier_sortie=cible,
    )
    assert code == 0
    octets = cible.read_bytes()
    assert not octets.startswith(b"\xff\xfe") and not octets.startswith(b"\xfe\xff")
    assert b"\x00" not in octets
    assert octets.startswith(b"# vtk DataFile")
    # Portable : la fin de ligne depend du systeme et du mode de l'outil.
    assert octets.replace(b"\r\n", b"\n") == b"# vtk DataFile\ndonnees\n"


def test_redirection_ne_melange_pas_les_deux_flux(tmp_path):
    """CAS LIMITE : un avertissement ecrit sur la sortie d'erreur ne doit
    JAMAIS finir dans le .vtk.

    S'ils etaient fusionnes, une ligne de diagnostic se retrouverait au milieu
    des donnees et ParaView refuserait le fichier, sans que rien n'indique
    pourquoi.
    """
    cible = tmp_path / "sortie.vtk"
    lignes: list[str] = []
    lancer_et_suivre(
        _commande("import sys; sys.stdout.buffer.write(b'DATA');"
                  " print('attention', file=sys.stderr)"),
        sur_ligne=lignes.append,
        fichier_sortie=cible,
    )
    assert cible.read_bytes() == b"DATA"
    assert lignes == ["attention"]


def test_dossier_de_travail_respecte(tmp_path):
    """RADIOSS ecrit ses resultats dans le repertoire courant : c'est vital."""
    lignes: list[str] = []
    lancer_et_suivre(
        _commande("import os; print(os.getcwd())"),
        dossier_travail=tmp_path,
        sur_ligne=lignes.append,
    )
    assert Path(lignes[0]).resolve() == tmp_path.resolve()


def test_environnement_transmis(tmp_path, config):
    """Le lien .ini -> environnement -> processus doit tenir de bout en bout."""
    from coeur.hub_outils import construire_environnement
    lignes: list[str] = []
    lancer_et_suivre(
        _commande("import os; print(os.environ.get('RAD_CFG_PATH', 'ABSENT'))"),
        environnement=construire_environnement(config.environnement("openradioss")),
        sur_ligne=lignes.append,
    )
    assert lignes[0].endswith("hm_cfg_files")


# =============================================================================
# Version 3.2 — variables du mode groupe (O7)
# =============================================================================

def _fichier(dossier: Path, nom: str, base: str, index: str | None = None) -> Fichier:
    return Fichier(chemin=dossier / nom, etape="animation", base=base,
                   index=index, taille=0, horodatage=0.0)


def _unite(dossier: Path, noms: list[str], base: str) -> Unite:
    return Unite(
        fichiers=tuple(_fichier(dossier, n, base) for n in noms), base=base
    )


def test_variables_de_groupe(tmp_path, config):
    """{fichiers} porte toute la serie, entre guillemets, dans l'ordre recu.

    Les guillemets sont poses ici et non dans le .ini : le gabarit ne peut pas
    entourer une liste dont il ignore la longueur.
    """
    unite = _unite(tmp_path, ["essaiA001", "essaiA002"], "essai")
    variables = variables_pour_unite(unite, tmp_path, config)
    assert variables["fichiers"].count('"') == 4
    assert variables["nombre_fichiers"] == "2"
    assert variables["fichiers"].index("A001") < variables["fichiers"].index("A002")


def test_base_designe_la_serie_et_non_le_premier_fichier(tmp_path, config):
    """C'est {base} qui nomme le .vtkhdf produit.

    S'il valait le nom du premier fichier, le resultat d'un calcul « essai »
    s'appellerait « essaiA001.vtkhdf », ce qui est trompeur.
    """
    unite = _unite(tmp_path, ["essaiA001", "essaiA002"], "essai")
    assert variables_pour_unite(unite, tmp_path, config)["base"] == "essai"


def test_variables_de_sortie(tmp_path, config):
    """{dossier} est celui des ENTREES, {dossier_sortie} celui de la SORTIE.

    Les confondre enverrait le .vtkhdf au milieu des animations brutes.
    """
    unite = _unite(tmp_path, ["essaiA001"], "essai")
    cible = tmp_path / "resultats" / "vtkhdf" / "essai.vtkhdf"
    variables = variables_pour_unite(unite, tmp_path, config, cible)
    assert variables["sortie"] == str(cible)
    assert variables["nom_sortie"] == "essai.vtkhdf"
    assert variables["dossier_sortie"] == str(cible.parent)
    assert variables["dossier"] == str(tmp_path)
    assert variables["dossier_sortie"] != variables["dossier"]


def test_variables_de_sortie_vides_sans_destination(tmp_path, config):
    """CAS LIMITE : sortie = fichier n'a legitimement aucune destination.

    Laisser « {sortie} » tel quel le ferait apparaitre dans la commande
    affichee et passer pour une variable oubliee.
    """
    unite = _unite(tmp_path, ["essaiA001"], "essai")
    variables = variables_pour_unite(unite, tmp_path, config)
    assert variables["sortie"] == ""
    assert variables["nom_sortie"] == ""


def test_le_decoupage_rend_un_argument_par_fichier(tmp_path, config):
    """Bout en bout : gabarit -> substitution -> decoupage sans shell (O1).

    Un chemin contenant une espace doit rester UN seul argument.
    """
    dossier = tmp_path / "mon dossier"
    unite = _unite(dossier, ["essaiA001", "essaiA002"], "essai")
    variables = variables_pour_unite(unite, tmp_path, config)
    arguments = decouper(resoudre('convertisseur.exe {fichiers}', variables))
    assert len(arguments) == 3
    assert arguments[1].endswith("essaiA001")
    assert " " in arguments[1]


# =============================================================================
# Version 1.3 — variables {pythonw} et {simulhub} (hub_outils 3.3)
# =============================================================================

def test_variables_pythonw_et_simulhub(config, fichier):
    """{simulhub} vaut le dossier du .ini, comme pour les chemins du .ini (I17) ;
    {pythonw} est l'interpréteur fenêtré, qui ne laisse pas de console noire."""
    variables = variables_pour(fichier, fichier.chemin.parent.parent, config)
    assert variables["simulhub"] == str(config.chemin_ini.parent)
    assert variables["pythonw"]
    commande = resoudre('"{pythonw}" "{simulhub}\\hub_gui_courbes.py" "{fichier}"', variables)
    assert "{" not in commande


def test_interpreteur_fenetre_a_cote_de_python(tmp_path, monkeypatch):
    """pythonw.exe est choisi quand il est à côté de python.exe ; sinon,
    l'interpréteur courant (cas limite : WinPython incomplet)."""
    from coeur import hub_outils
    python = tmp_path / "python.exe"
    python.write_text("")
    monkeypatch.setattr(hub_outils.sys, "executable", str(python))
    assert hub_outils.interpreteur_fenetre() == str(python)
    (tmp_path / "pythonw.exe").write_text("")
    assert hub_outils.interpreteur_fenetre() == str(tmp_path / "pythonw.exe")
