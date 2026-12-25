# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_travaux.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-25 : sortie « voisin », th_to_csv)
================================================================================

ROLE DU MODULE
--------------
Tests du gestionnaire de travaux (hub_travaux.py), sans Qt, sans réseau, sans
vrai solveur. Les « outils » sont un faux programme Python, écrit dans le
dossier temporaire de chaque test, dont le comportement est piloté par le
CONTENU de son fichier d'entrée (JSON) :

    {"lignes": 3, "code": 0, "dort": 0.0, "ext": ".res"}

    lignes : nombre de lignes affichées sur la sortie standard
    code   : code de retour
    dort   : secondes d'attente avant de finir (pour tester l'arrêt, Q2)
    ext    : extension du fichier produit en mode « sortie = fichier »

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. Q2 : jamais deux travaux sur une même étude, plafond respecté, y compris
   PENDANT un enchaînement (le trou fermé par rapport à hub_gui).
2. Q3 : rien n'est enchaîné après un échec ou un arrêt.
3. Q5 : un travail coupé par un redémarrage apparaît « interrompu » ; un
   journal illisible n'est jamais écrasé.
4. Q7 : aucun écrasement sans accord, et l'accord parvient à l'outil.

Tous les tests attendent la fin des fils avec un délai borné : un test qui
pend est un échec, pas une attente infinie.
================================================================================
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

from coeur.hub_core import ContenuPhase, charger_configuration, scanner, toutes_les_etudes
from coeur.hub_etat import STATUT_FAIT, lire_etat
from coeur.hub_travaux import (
    ARRETE,
    ECHEC,
    EN_COURS,
    INTERROMPU,
    TERMINE,
    ErreurTravaux,
    GestionnaireTravaux,
)

__version__ = "1.1"

DELAI = 20.0   # secondes : plafond d'attente de chaque test

FAUX_OUTIL = '''
import json, pathlib, sys, time
entree = pathlib.Path(sys.argv[1])
try:
    consigne = json.loads(entree.read_text(encoding="utf-8") or "{}")
except ValueError:
    consigne = {}
if "--ecraser" in sys.argv:
    print("option ecraser recue", flush=True)
for i in range(int(consigne.get("lignes", 2))):
    print(f"ligne {i + 1} de {entree.name}", flush=True)
time.sleep(float(consigne.get("dort", 0)))
code = int(consigne.get("code", 0))
if code == 0:
    arguments = [a for a in sys.argv[2:] if not a.startswith("--")]
    if "--voisin" in sys.argv:               # comme th_to_csv : ignore le dossier courant
        if not consigne.get("muet"):
            pathlib.Path(str(entree) + ".csv").write_text("neuf", encoding="utf-8")
    elif arguments:
        pathlib.Path(arguments[0]).write_text("{}", encoding="utf-8")
    else:
        base = entree.name.rsplit(".", 1)[0]
        (pathlib.Path.cwd() / (base + consigne.get("ext", ".res"))).write_text(
            "{}", encoding="utf-8")
sys.exit(code)
'''

INI = """
[general]
profondeur_etude = 3
prefixe_ignore = _
dossier_outils = outils

[racines]
r1 = {racine}

[branche:principale]
libelle = Principale
tronc = oui
ordre = 0

[phase:calcul]
libelle = Calcul
branche = principale
ordre = 10
outil = faux
enchainer = conversion

[phase:conversion]
libelle = Conversion
branche = principale
ordre = 20
outil = faux_conv

[phase:lot]
libelle = Lot
branche = principale
ordre = 30
outil = faux_par

[phase:courbes]
libelle = Courbes
branche = principale
ordre = 40
outil = faux_th

[etape:th]
libelle = Txx
motif = (?P<base>.+)T(?P<index>\\d{{2}})
ordre = 50
depart = non
entree_de = courbes
outil_defaut = systeme

[etape:csv]
libelle = CSV
motif = (?P<base>.+)\\.csv
ordre = 60
depart = non
sortie_de = courbes
outil_defaut = systeme

[etape:entree]
libelle = Entrée
motif = (?P<base>.+)\\.entree
ordre = 10
depart = oui
entree_de = calcul
outil_defaut = systeme

[etape:resultat]
libelle = Résultat
motif = (?P<base>.+)\\.res
ordre = 20
depart = non
sortie_de = calcul
entree_de = conversion
outil_defaut = systeme

[etape:converti]
libelle = Converti
motif = (?P<base>.+)\\.conv
ordre = 30
depart = non
sortie_de = conversion
outil_defaut = systeme

[etape:serie]
libelle = Série
motif = (?P<base>.+)_(?P<index>\\d{{3}})\\.pas
ordre = 40
depart = non
entree_de = lot
outil_defaut = systeme

[outil:faux]
libelle = Faux solveur
commande = "{{python}}" "{{outils}}/faux_outil.py" "{{fichier}}"
codes_retour =
    7 = Licence absente

[outil:faux_conv]
libelle = Faux convertisseur
commande = "{{python}}" "{{outils}}/faux_outil.py" "{{fichier}}" "{{sortie}}"
sortie = argument
extension_sortie = .conv
option_ecrasement = --ecraser

[outil:faux_th]
libelle = Faux th_to_csv
commande = "{{python}}" "{{outils}}/faux_outil.py" "{{fichier}}" --voisin
sortie = voisin
extension_sortie = .csv
sous_dossier_sortie = resultats/csv

[outil:faux_par]
libelle = Faux outil parallélisable
commande = "{{python}}" "{{outils}}/faux_outil.py" "{{fichier}}"
parallelisable = oui
"""


# =============================================================================
# Outillage
# =============================================================================

@pytest.fixture
def config(tmp_path):
    (tmp_path / "outils").mkdir()
    (tmp_path / "outils" / "faux_outil.py").write_text(FAUX_OUTIL, encoding="utf-8")
    (tmp_path / "simu").mkdir()
    chemin_ini = tmp_path / "config.ini"
    chemin_ini.write_text(INI.format(racine=(tmp_path / "simu").as_posix()),
                          encoding="utf-8")
    return charger_configuration(chemin_ini)


def creer_etude(config, nom="etude_a", fichiers=None) -> Path:
    """Crée racine/projet/<nom>/ avec des fichiers {nom: consigne JSON}."""
    dossier = config.racines[0] / "projet" / nom
    dossier.mkdir(parents=True, exist_ok=True)
    for nom_fichier, consigne in (fichiers or {}).items():
        (dossier / nom_fichier).write_text(json.dumps(consigne), encoding="utf-8")
    return dossier


def contenu(config, dossier: Path, phase: str):
    """Contenu d'une phase pour une étude, après scan."""
    projets, _ = scanner(config)
    for etude in toutes_les_etudes(projets):
        if Path(etude.chemin) == dossier:
            # Une phase sans aucun fichier est absente du dictionnaire.
            return etude.contenu_par_phase(config).get(phase, ContenuPhase())
    raise AssertionError(f"étude introuvable : {dossier}")


def lancer(g, config, dossier, phase="calcul", **options):
    return g.lancer(dossier, dossier.name, config.phase(phase),
                    contenu(config, dossier, phase), **options)


def attendre_statut(g, dossier, statut, delai=DELAI):
    """Attend qu'un travail atteigne un statut (ou échoue au bout du délai)."""
    limite = time.monotonic() + delai
    while time.monotonic() < limite:
        etat = g.etat(dossier)
        if etat is not None and etat.statut == statut:
            return etat
        time.sleep(0.02)
    raise AssertionError(f"statut {statut!r} non atteint : {g.etat(dossier)}")


# =============================================================================
# Lancement simple
# =============================================================================

def test_lancement_reussi(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {"lignes": 3}})
    g = GestionnaireTravaux(config)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)

    etat = g.etat(dossier)
    assert etat.statut == TERMINE
    assert etat.faits == etat.total == 1
    assert "ligne 3 de essai.entree" in etat.lignes
    assert etat.derniere_ligne == "ligne 3 de essai.entree"
    assert (dossier / "essai.res").is_file()
    # Succès : la phase est déclarée faite, par hub_etat.
    assert lire_etat(dossier, config).statut("calcul") == STATUT_FAIT


def test_sans_fichier_d_entree_refuse(config):
    """CAS LIMITE : une phase sans entrée n'a rien à lancer ; on le dit."""
    dossier = creer_etude(config)
    g = GestionnaireTravaux(config)
    with pytest.raises(ErreurTravaux, match="aucun fichier d'entrée"):
        lancer(g, config, dossier)
    assert g.instantane() == []


def test_echec_traduit_par_codes_retour_et_sans_statut_fait(config):
    """Q3 : un échec n'enchaîne rien et ne déclare pas la phase faite."""
    dossier = creer_etude(config, fichiers={"essai.entree": {"code": 7}})
    g = GestionnaireTravaux(config, enchainement_auto=True)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)

    etat = g.etat(dossier)
    assert etat.statut == ECHEC
    assert etat.code == 7
    assert etat.explication == "Licence absente"
    assert etat.phase == "calcul"            # pas de passage à la conversion
    assert etat.propositions == ()
    assert lire_etat(dossier, config).statut("calcul") != STATUT_FAIT


def test_commande_introuvable_donne_un_message(config, tmp_path):
    """Un outil absent ne doit pas laisser l'étude occupée pour toujours."""
    (tmp_path / "outils" / "faux_outil.py").unlink()
    dossier = creer_etude(config, fichiers={"essai.entree": {}})
    g = GestionnaireTravaux(config)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)
    etat = g.etat(dossier)
    assert etat.statut == ECHEC
    assert not g.occupee(dossier)


# =============================================================================
# Q2 — une étude, un travail ; plafond
# =============================================================================

def test_meme_etude_refusee_pendant_un_travail(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {"dort": 1.5}})
    g = GestionnaireTravaux(config)
    lancer(g, config, dossier)
    assert g.occupee(dossier)
    with pytest.raises(ErreurTravaux, match="déjà en cours"):
        lancer(g, config, dossier)
    g.arreter(dossier)
    assert g.attendre(DELAI)


def test_plafond_d_etudes_simultanees(config):
    a = creer_etude(config, "etude_a", {"a.entree": {"dort": 1.5}})
    b = creer_etude(config, "etude_b", {"b.entree": {}})
    g = GestionnaireTravaux(config, etudes_simultanees=1)
    lancer(g, config, a)
    with pytest.raises(ErreurTravaux, match="limite est de 1"):
        lancer(g, config, b)
    g.arreter(a)
    assert g.attendre(DELAI)
    # L'étude A libérée, B peut partir.
    lancer(g, config, b)
    assert g.attendre(DELAI)
    assert g.etat(b).statut == TERMINE


def test_l_etude_reste_reservee_pendant_l_enchainement(config):
    """Q2 — le trou fermé : entre la fin du calcul et le départ de la
    conversion, l'étude ne doit JAMAIS paraître libre. On l'observe au moment
    précis du rescan, que l'enchaînement fait pendant la clôture."""
    dossier = creer_etude(config, fichiers={"essai.entree": {}})
    observations = []
    g = None

    def contenu_de(chemin):
        observations.append(g.occupee(chemin))
        projets, _ = scanner(config)
        for etude in toutes_les_etudes(projets):
            if Path(etude.chemin) == Path(chemin):
                return etude.contenu_par_phase(config)
        return {}

    g = GestionnaireTravaux(config, enchainement_auto=True, contenu_de=contenu_de)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)
    assert observations and all(observations)


# =============================================================================
# Q7 — écrasement
# =============================================================================

def test_ecrasement_refuse_sans_accord_puis_transmis_a_l_outil(config):
    dossier = creer_etude(config, fichiers={"essai.res": {}})
    (dossier / "essai.conv").write_text("ancien", encoding="utf-8")
    g = GestionnaireTravaux(config)

    phase = config.phase("conversion")
    assert g.menaces(dossier, phase, contenu(config, dossier, "conversion")) == ["essai.conv"]
    with pytest.raises(ErreurTravaux, match="remplacerait 1 fichier"):
        lancer(g, config, dossier, "conversion")
    assert (dossier / "essai.conv").read_text(encoding="utf-8") == "ancien"

    lancer(g, config, dossier, "conversion", ecrasement_confirme=True)
    assert g.attendre(DELAI)
    etat = g.etat(dossier)
    assert etat.statut == TERMINE
    assert "option ecraser recue" in etat.lignes      # G13
    assert (dossier / "essai.conv").read_text(encoding="utf-8") == "{}"


def test_option_d_ecrasement_absente_quand_rien_n_est_menace(config):
    dossier = creer_etude(config, fichiers={"essai.res": {}})
    g = GestionnaireTravaux(config)
    lancer(g, config, dossier, "conversion", ecrasement_confirme=True)
    assert g.attendre(DELAI)
    assert "option ecraser recue" not in g.etat(dossier).lignes


# =============================================================================
# Arrêt (Q3)
# =============================================================================

def test_arret_d_un_travail_long(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {"dort": 30}})
    g = GestionnaireTravaux(config, enchainement_auto=True)
    lancer(g, config, dossier)
    time.sleep(0.3)
    assert g.arreter(dossier)
    assert g.attendre(DELAI)
    etat = g.etat(dossier)
    assert etat.statut == ARRETE
    assert etat.phase == "calcul"                     # rien enchaîné
    assert lire_etat(dossier, config).statut("calcul") != STATUT_FAIT


def test_arreter_une_etude_libre_ne_fait_rien(config):
    dossier = creer_etude(config)
    assert GestionnaireTravaux(config).arreter(dossier) is False


# =============================================================================
# Enchaînement (G11)
# =============================================================================

def test_enchainement_automatique(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {}})
    g = GestionnaireTravaux(config, enchainement_auto=True)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)

    etat = g.etat(dossier)
    assert etat.statut == TERMINE
    assert etat.phase == "conversion"
    assert (dossier / "essai.conv").is_file()
    assert lire_etat(dossier, config).statut("conversion") == STATUT_FAIT


def test_enchainement_propose_puis_accepte(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {}})
    g = GestionnaireTravaux(config, enchainement_auto=False)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)

    etat = g.etat(dossier)
    assert etat.statut == TERMINE
    assert etat.propositions == ("conversion",)
    assert not (dossier / "essai.conv").exists()

    g.enchainer(dossier)
    assert g.attendre(DELAI)
    etat = g.etat(dossier)
    assert etat.phase == "conversion" and etat.statut == TERMINE
    assert etat.propositions == ()


def test_enchainer_sans_proposition_refuse(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {}})
    g = GestionnaireTravaux(config)
    with pytest.raises(ErreurTravaux, match="Aucun enchaînement"):
        g.enchainer(dossier)


# =============================================================================
# Lots : parallélisme et premier échec
# =============================================================================

def test_lot_parallele(config):
    fichiers = {f"serie_{i:03d}.pas": {"ext": ".fin"} for i in range(1, 7)}
    dossier = creer_etude(config, fichiers=fichiers)
    g = GestionnaireTravaux(config, conversions_paralleles=3)
    lancer(g, config, dossier, "lot")
    assert g.attendre(DELAI)
    etat = g.etat(dossier)
    assert etat.statut == TERMINE
    assert etat.total == 6 and etat.faits == 6
    assert etat.fils == 3
    assert len(list(dossier.glob("*.fin"))) == 6


def test_parallelisme_plafonne_par_le_nombre_de_fichiers(config):
    """CAS LIMITE : 10 fils demandés pour 2 fichiers -> 2 fils, pas 10."""
    fichiers = {f"serie_{i:03d}.pas": {"ext": ".fin"} for i in (1, 2)}
    dossier = creer_etude(config, fichiers=fichiers)
    g = GestionnaireTravaux(config, conversions_paralleles=10)
    lancer(g, config, dossier, "lot")
    assert g.attendre(DELAI)
    assert g.etat(dossier).fils == 2


def test_un_lot_s_arrete_au_premier_echec(config):
    """Q3 / G10 : en séquentiel, rien ne part après l'échec."""
    fichiers = {f"serie_{i:03d}.pas": {"ext": ".fin"} for i in range(1, 6)}
    fichiers["serie_002.pas"] = {"code": 3}
    dossier = creer_etude(config, fichiers=fichiers)
    g = GestionnaireTravaux(config, conversions_paralleles=1)
    lancer(g, config, dossier, "lot")
    assert g.attendre(DELAI)
    etat = g.etat(dossier)
    assert etat.statut == ECHEC and etat.code == 3
    assert etat.faits == 2                            # 001 réussi, 002 échoué
    assert not (dossier / "serie_003.fin").exists()


# =============================================================================
# Sortie, rappels (Q6)
# =============================================================================

def test_plafond_de_lignes(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {"lignes": 50}})
    g = GestionnaireTravaux(config, lignes_max=10)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)
    lignes = g.etat(dossier).lignes
    assert len(lignes) == 10
    assert lignes[-1] == "ligne 50 de essai.entree"   # on garde les DERNIÈRES


def test_un_rappel_qui_plante_ne_tue_pas_le_travail(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {}})

    def rappel_casse():
        raise RuntimeError("interface en panne")

    g = GestionnaireTravaux(config, sur_changement=rappel_casse)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)
    assert g.etat(dossier).statut == TERMINE
    assert g.erreurs_de_rappel > 0


def test_oublier_un_travail_termine(config):
    dossier = creer_etude(config, fichiers={"essai.entree": {}})
    g = GestionnaireTravaux(config)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)
    g.oublier(dossier)
    assert g.etat(dossier) is None


# =============================================================================
# Q5 — journal
# =============================================================================

def test_le_journal_garde_le_compte_rendu(config, tmp_path):
    journal = tmp_path / "donnees" / "travaux.json"
    dossier = creer_etude(config, fichiers={"essai.entree": {}})
    g = GestionnaireTravaux(config, journal=journal)
    lancer(g, config, dossier)
    assert g.attendre(DELAI)

    donnees = json.loads(journal.read_text(encoding="utf-8"))
    assert donnees["format"] == 1
    [entree] = donnees["travaux"]
    assert entree["statut"] == TERMINE and entree["phase"] == "calcul"
    # Le journal vit HORS des études : rien n'a été écrit dans le dossier
    # de l'étude par ce module, à part ce que l'outil a produit et l'état.
    assert not list(dossier.glob("travaux*.json"))


def test_un_travail_coupe_par_un_redemarrage_apparait_interrompu(config, tmp_path):
    journal = tmp_path / "travaux.json"
    dossier = creer_etude(config)
    journal.write_text(json.dumps({"format": 1, "travaux": [{
        "etude": str(dossier), "nom_etude": "etude_a", "phase": "calcul",
        "libelle": "Calcul", "statut": EN_COURS, "debut": 0.0, "code": 0,
        "message": "",
    }]}), encoding="utf-8")

    g = GestionnaireTravaux(config, journal=journal)
    etat = g.etat(dossier)
    assert etat.statut == INTERROMPU
    assert "incomplets" in etat.message
    assert not g.occupee(dossier)                     # l'étude est libre
    relu = json.loads(journal.read_text(encoding="utf-8"))
    assert relu["travaux"][0]["statut"] == INTERROMPU


def test_un_journal_illisible_n_est_jamais_ecrase(config, tmp_path):
    journal = tmp_path / "travaux.json"
    journal.write_text("{ ceci n'est pas du json", encoding="utf-8")
    dossier = creer_etude(config, fichiers={"essai.entree": {}})

    g = GestionnaireTravaux(config, journal=journal)
    assert "illisible" in g.alerte
    lancer(g, config, dossier)
    assert g.attendre(DELAI)
    assert g.etat(dossier).statut == TERMINE          # le travail, lui, tourne
    assert journal.read_text(encoding="utf-8") == "{ ceci n'est pas du json"


# =============================================================================
# Q1 — pas de Qt
# =============================================================================

def test_le_module_n_importe_pas_qt():
    """Q1 : vérifié dans un interpréteur neuf, où rien d'autre n'a importé Qt."""
    dossier = Path(__file__).resolve().parents[1]
    code = ("import sys; from coeur import hub_travaux; "
            "print(any(m.split('.')[0] in ('PySide6', 'PyQt5', 'PyQt6') "
            "for m in sys.modules))")
    resultat = subprocess.run([sys.executable, "-c", code], cwd=dossier,
                              capture_output=True, text=True, timeout=60)
    assert resultat.returncode == 0, resultat.stderr
    assert resultat.stdout.strip() == "False"


# =============================================================================
# Sortie « voisin » (1.3) : l'outil écrit à côté de son entrée
# =============================================================================

def test_sortie_voisine_rangee_dans_son_sous_dossier(config):
    """Cas de Louis : le .csv finit dans resultats/csv, pas à côté du T01 du dossier modele."""
    dossier = creer_etude(config)
    (dossier / "modele").mkdir()
    (dossier / "modele" / "essai_v1.2T01").write_text("{}", encoding="utf-8")   # point dans le nom
    g = GestionnaireTravaux(config)
    lancer(g, config, dossier, "courbes")
    attendre_statut(g, dossier, TERMINE)
    assert (dossier / "resultats" / "csv" / "essai_v1.2T01.csv").read_text(encoding="utf-8") == "neuf"
    assert [p.name for p in (dossier / "modele").iterdir()] == ["essai_v1.2T01"]


def test_sortie_voisine_remplace_l_ancienne_apres_accord(config):
    """Q7 : la conversion précédente est annoncée comme menacée, puis remplacée."""
    dossier = creer_etude(config, fichiers={"aT01": {}})
    ancien = dossier / "resultats" / "csv" / "aT01.csv"
    ancien.parent.mkdir(parents=True)
    ancien.write_text("ancien", encoding="utf-8")
    g = GestionnaireTravaux(config)
    with pytest.raises(ErreurTravaux):
        lancer(g, config, dossier, "courbes")
    assert ancien.read_text(encoding="utf-8") == "ancien"
    lancer(g, config, dossier, "courbes", ecrasement_confirme=True)
    attendre_statut(g, dossier, TERMINE)
    assert ancien.read_text(encoding="utf-8") == "neuf" and not (dossier / "aT01.csv").exists()


def test_sortie_voisine_absente_est_un_echec_dit(config):
    """Cas limite : code 0 sans fichier. Jamais un succès silencieux."""
    dossier = creer_etude(config, fichiers={"aT01": {"muet": 1}})
    g = GestionnaireTravaux(config)
    lancer(g, config, dossier, "courbes")
    assert "introuvable" in attendre_statut(g, dossier, ECHEC).message
