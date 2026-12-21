# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_inp2rad.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-19 : pentas à 15 nœuds C3D15 -> /BRIC20 dégénéré, IR5) ;
          1.2 (2026-12-19 : hexas à 20 nœuds C3D20 / C3D20R -> /BRIC20, correctif IR de inp2rad.py) ;
          1.1 (2026-12-18 : original dans _inp2rad, copie de travail protégée, point 5) ; 1.0 (2026-12-17)
================================================================================

Tests de l'enveloppe outils/inp2rad/lancer_inp2rad.py, point 4 de son en-tête :
le Python embeddable posé par l'installeur n'a pas tkinter, que inp2rad.py
(fichier d'Altair) importe en tête de fichier.

Depuis la 1.2, ce fichier teste aussi le correctif SimulHub dans inp2rad.py
(invariants IR1 à IR4 de son en-tête) en convertissant pour de vrai un petit
bloc d'hexas à 20 nœuds écrit par `_bloc_hexa20`. Ces tests échouent si le
fichier d'Altair est remplacé sans reporter les blocs « SIMULHUB C3D20 ».

L'absence de tkinter est simulée par sys.modules["tkinter"] = None, qui fait
échouer tout « import tkinter » ; monkeypatch rétablit l'état à la fin.
================================================================================
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

__version__ = "1.1"

DOSSIER = Path(__file__).resolve().parent.parent / "outils" / "inp2rad"


def _charger_enveloppe():
    """Importe lancer_inp2rad.py par son chemin (outils/ n'est pas un paquet)."""
    spec = importlib.util.spec_from_file_location(
        "lancer_inp2rad_test", DOSSIER / "lancer_inp2rad.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def sans_tkinter(monkeypatch):
    """Fait comme si ce Python n'avait pas tkinter (Python embeddable)."""
    for nom in ("tkinter", "tkinter.filedialog", "tkinter.messagebox"):
        monkeypatch.setitem(sys.modules, nom, None)
    # Le module d'Altair chargé par un test ne doit pas rester pour le suivant.
    monkeypatch.delitem(sys.modules, "inp2rad_altair", raising=False)


def test_inp2rad_se_charge_sans_tkinter(sans_tkinter):
    """Le vrai inp2rad.py s'importe quand tkinter manque (code 3 avant 1.1)."""
    enveloppe = _charger_enveloppe()
    assert enveloppe._suppleer_tkinter() is True
    convertisseur = enveloppe._charger_convertisseur(DOSSIER)
    assert callable(convertisseur.start)


def test_usage_de_tkinter_absent_donne_une_erreur_claire(sans_tkinter):
    """Cas limite : si quelque chose se sert quand même de tkinter, le message
    dit que tkinter manque, au lieu d'une AttributeError obscure."""
    enveloppe = _charger_enveloppe()
    enveloppe._suppleer_tkinter()
    import tkinter
    from tkinter import filedialog
    with pytest.raises(ImportError, match="tkinter n'est pas installe"):
        tkinter.Tk()
    with pytest.raises(ImportError, match="tkinter n'est pas installe"):
        filedialog.askopenfilename()


def test_vrai_tkinter_jamais_remplace(monkeypatch):
    """Si tkinter est là, l'enveloppe n'y touche pas."""
    pytest.importorskip("tkinter")
    import tkinter
    enveloppe = _charger_enveloppe()
    assert enveloppe._suppleer_tkinter() is False
    assert sys.modules["tkinter"] is tkinter


# =============================================================================
# 1.1 : original dans _inp2rad, copie de travail protégée (point 5 de l'en-tête)
# =============================================================================

class _ConvertisseurFactice:
    """Remplace inp2rad.py : écrit <nom>_0000.rad et _0001.rad à côté du .inp."""

    def __init__(self, contenu: str = "NOUVEAU\n", reussir: bool = True):
        self.contenu, self.reussir = contenu, reussir

    def start(self, chemin: str) -> bool:
        base = Path(chemin).with_suffix("")
        for suffixe in ("_0000.rad", "_0001.rad"):
            base.with_name(base.name + suffixe).write_text(self.contenu, encoding="latin-1")
        return self.reussir


@pytest.fixture
def conversion(tmp_path, monkeypatch):
    """(enveloppe, .inp, fonction qui lance la conversion avec un faux convertisseur)."""
    enveloppe = _charger_enveloppe()
    inp = tmp_path / "bille.inp"
    inp.write_text("*NODE\n", encoding="latin-1")

    def lancer(ecraser=True, **reglages):
        monkeypatch.setattr(enveloppe, "_charger_convertisseur",
                            lambda dossier: _ConvertisseurFactice(**reglages))
        return enveloppe.convertir(inp, 2025, ecraser, False)
    return enveloppe, inp, lancer


def test_premiere_conversion_range_l_original(conversion):
    enveloppe, inp, lancer = conversion
    assert lancer(ecraser=False) == 0
    starter = inp.with_name("bille_0000.rad")
    assert enveloppe.chemin_original(starter).read_text(encoding="latin-1") == "NOUVEAU\n"
    assert not enveloppe.copie_protegee(starter)


def test_copie_intacte_remplacee_avec_ecraser(conversion):
    enveloppe, inp, lancer = conversion
    lancer(ecraser=False, contenu="V1\n")
    assert lancer(ecraser=True, contenu="V2\n") == 0
    starter = inp.with_name("bille_0000.rad")
    assert starter.read_text(encoding="latin-1") == "V2\n"
    assert enveloppe.chemin_original(starter).read_text(encoding="latin-1") == "V2\n"


def test_copie_modifiee_gardee_code_4(conversion):
    enveloppe, inp, lancer = conversion
    lancer(ecraser=False, contenu="V1\n")
    starter = inp.with_name("bille_0000.rad")
    starter.write_text("V1 MODIFIEE\n", encoding="latin-1")
    assert lancer(ecraser=True, contenu="V2\n") == 4
    assert starter.read_text(encoding="latin-1") == "V1 MODIFIEE\n"
    assert enveloppe.chemin_original(starter).read_text(encoding="latin-1") == "V2\n"
    # Le moteur, jamais modifié, a suivi la conversion.
    assert inp.with_name("bille_0001.rad").read_text(encoding="latin-1") == "V2\n"
    restes = [p.name for p in (inp.parent / enveloppe.DOSSIER_ORIGINAL).iterdir()]
    assert not [n for n in restes if n.startswith(enveloppe.PREFIXE_MISE_DE_COTE)]


def test_copie_sans_original_gardee(conversion):
    """Cas limite : un .rad d'avant la 1.2, sans original, peut avoir été modifié."""
    enveloppe, inp, lancer = conversion
    starter = inp.with_name("bille_0000.rad")
    starter.write_text("ANCIEN\n", encoding="latin-1")
    assert lancer(ecraser=True) == 4
    assert starter.read_text(encoding="latin-1") == "ANCIEN\n"


def test_echec_remet_la_copie_de_travail(conversion):
    enveloppe, inp, lancer = conversion
    starter = inp.with_name("bille_0000.rad")
    starter.write_text("PRECIEUX\n", encoding="latin-1")
    assert lancer(ecraser=True, contenu="PARTIEL\n", reussir=False) == 1
    assert starter.read_text(encoding="latin-1") == "PRECIEUX\n"
    assert not enveloppe.chemin_original(starter).exists()


def test_sans_ecraser_toujours_refus(conversion):
    _enveloppe, inp, lancer = conversion
    inp.with_name("bille_0000.rad").write_text("X\n", encoding="latin-1")
    assert lancer(ecraser=False) == 2


def test_meme_dossier_original_que_radcoeur():
    """ED7 de rad_edition : les deux noms doivent rester égaux."""
    from radcoeur import rad_edition
    assert _charger_enveloppe().DOSSIER_ORIGINAL == rad_edition.DOSSIER_ORIGINAL


# =============================================================================
# 1.2 : hexas à 20 nœuds (C3D20 / C3D20R), correctif IR1-IR4 de inp2rad.py
# =============================================================================

# Arêtes d'un hexa dans l'ordre Abaqus des nœuds milieux 9 à 20 (rangs depuis 0) :
# anneau du bas, anneau du haut, verticales.
_ARETES_ABAQUS = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
                  (0, 4), (1, 5), (2, 6), (3, 7)]


def _bloc_hexa20(type_el: str = "C3D20R", nx: int = 2, avec_c3d8: bool = False) -> str:
    """Texte d'un .inp façon PrePoMax : nx hexas à 20 nœuds alignés selon x.

    Contient un groupe de nœuds bloqué, une vitesse initiale, une surface sur
    la face S4 (x max) du dernier élément. Avec avec_c3d8, ajoute une pièce
    C3D8 de même matériau, plus loin en x, pour vérifier que les deux pièces
    n'ont pas la même propriété (IR3).
    """
    numeros: dict[tuple, int] = {}
    noeuds: list[str] = []

    def nid(point):
        if point not in numeros:
            numeros[point] = len(numeros) + 1
            x, y, z = (5.0 * c for c in point)
            noeuds.append(f"{numeros[point]}, {x}, {y}, {z}")
        return numeros[point]

    coins = [(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0),
             (0, 0, 2), (2, 0, 2), (2, 2, 2), (0, 2, 2)]
    elements = []
    for i in range(nx):
        c = [(2 * i + a, b, d) for a, b, d in coins]
        liste = [nid(p) for p in c]
        for a, b in _ARETES_ABAQUS:
            liste.append(nid(tuple((u + v) // 2 for u, v in zip(c[a], c[b]))))
        elements.append((i + 1, liste))
    lignes = ["*Heading", "essai hexa20", "*Node", *noeuds]
    if avec_c3d8:
        decalage = [(2 * nx + 2 + a, b, d) for a, b, d in coins]
        lineaire = [nid(p) for p in decalage]
        lignes = ["*Heading", "essai hexa20", "*Node", *noeuds]  # nœuds ajoutés
    lignes.append(f"*Element, Type={type_el}, Elset=Solid_part-1")
    for numero, liste in elements:
        # Une ligne .inp porte au plus 16 valeurs : 15 nœuds puis la suite.
        lignes.append(f"{numero}, " + ", ".join(map(str, liste[:15])) + ",")
        lignes.append(", ".join(map(str, liste[15:])))
    if avec_c3d8:
        lignes.append("*Element, Type=C3D8, Elset=Solid_part-2")
        lignes.append(f"{nx + 1}, " + ", ".join(map(str, lineaire)))
    fixes = [n for p, n in numeros.items() if p[0] == 0]
    lignes += ["*Nset, Nset=Fixe", ", ".join(map(str, fixes)),
               "*Nset, Nset=Tout", ", ".join(map(str, numeros.values())),
               "*Elset, Elset=SECT_1", "Solid_part-1",
               "*Surface, Name=Face_bout, Type=Element", f"{nx}, S4",
               "*Material, Name=S235", "*Density", "7.85e-09",
               "*Elastic", "210000, 0.3",
               "*Solid section, Elset=SECT_1, Material=S235"]
    if avec_c3d8:
        lignes += ["*Elset, Elset=SECT_2", "Solid_part-2",
                   "*Solid section, Elset=SECT_2, Material=S235"]
    lignes += ["*Initial conditions, Type=Velocity", "Tout, 1, -1000",
               "*Step", "*Dynamic, Explicit", ", 0.001",
               "*Boundary", "Fixe, 1, 3, 0", "*End step"]
    return "\n".join(lignes) + "\n"


@pytest.fixture
def convertir_vraiment(tmp_path, monkeypatch):
    """Fonction (texte .inp, nom) -> texte du _0000.rad, par le VRAI inp2rad.py.

    input() et tkinter sont rétablis à la fin du test (monkeypatch), et le
    module d'Altair est rechargé à chaque conversion : ses variables globales
    ne passent pas d'un test à l'autre.
    """
    import builtins
    monkeypatch.setattr(builtins, "input", builtins.input)
    for nom in ("tkinter", "tkinter.filedialog", "tkinter.messagebox", "inp2rad_altair"):
        monkeypatch.delitem(sys.modules, nom, raising=False)
    enveloppe = _charger_enveloppe()

    def convertir(texte: str, nom: str = "bloc") -> str:
        sys.modules.pop("inp2rad_altair", None)
        inp = tmp_path / f"{nom}.inp"
        inp.write_text(texte, encoding="latin-1")
        assert enveloppe.convertir(inp, 2025, True, False) == 0
        return inp.with_name(f"{nom}_0000.rad").read_text(encoding="latin-1")
    return convertir


def _carte(rad: str, entete: str) -> list[str]:
    """Lignes de données (sans commentaires) de la carte qui commence par entete."""
    lignes = rad.splitlines()
    debut = next(i for i, l in enumerate(lignes) if l.startswith(entete))
    donnees = []
    for ligne in lignes[debut + 1:]:
        if ligne.startswith("/"):
            break
        if not ligne.startswith("#"):
            donnees.append(ligne)
    return donnees


def _entiers(ligne: str) -> list:
    """Champs de 10 caractères : entier, 0 si vide, None si ce n'est pas un entier."""
    champs = []
    for i in range(0, len(ligne.rstrip()), 10):
        texte = ligne[i:i + 10].strip()
        try:
            champs.append(int(texte) if texte else 0)
        except ValueError:
            champs.append(None)
    return champs


def _convertisseur_seul():
    sys.modules.pop("inp2rad_altair", None)
    enveloppe = _charger_enveloppe()
    enveloppe._suppleer_tkinter()
    return enveloppe._charger_convertisseur(DOSSIER)


def test_ordre_bric20_milieux_permutes(monkeypatch):
    """IR1 : coins inchangés, milieux Abaqus (bas, haut, verticales) remis
    dans l'ordre Radioss (bas, verticales, haut)."""
    for nom in ("tkinter", "tkinter.filedialog", "tkinter.messagebox", "inp2rad_altair"):
        monkeypatch.delitem(sys.modules, nom, raising=False)
    conv = _convertisseur_seul()
    abaqus = list(range(1, 21))
    assert conv.simulhub_noeuds_bric20(abaqus) == (
        list(range(1, 13)) + [17, 18, 19, 20] + [13, 14, 15, 16])


def test_ordre_bric20_refuse_un_element_tronque(monkeypatch):
    """Cas limite : 19 nœuds ne donnent jamais une carte /BRIC20 fausse."""
    for nom in ("tkinter", "tkinter.filedialog", "tkinter.messagebox", "inp2rad_altair"):
        monkeypatch.delitem(sys.modules, nom, raising=False)
    conv = _convertisseur_seul()
    with pytest.raises(ValueError):
        conv.simulhub_noeuds_bric20(list(range(1, 20)))


def test_propriete_hexa20_selon_les_types(monkeypatch, capsys):
    """IR3 : Inpts 222 (C3D20R), 333 (C3D20, l'emporte si mélange), None sinon ;
    un mélange avec un solide linéaire est signalé."""
    for nom in ("tkinter", "tkinter.filedialog", "tkinter.messagebox", "inp2rad_altair"):
        monkeypatch.delitem(sys.modules, nom, raising=False)
    conv = _convertisseur_seul()
    types = {"A": ["C3D20R"], "B": ["C3D20"], "C": ["C3D8"]}
    assert conv.simulhub_propriete_hexa20(["A"], types) == 222
    assert conv.simulhub_propriete_hexa20(["A", "B"], types) == 333
    assert conv.simulhub_propriete_hexa20(["C"], types) is None
    assert conv.simulhub_propriete_hexa20(["inconnu"], types) is None
    assert conv.simulhub_propriete_hexa20(["A"], None) is None
    capsys.readouterr()
    assert conv.simulhub_propriete_hexa20(["A", "C"], types) == 222
    assert "WARNING" in capsys.readouterr().out


def test_c3d20r_donne_des_bric20(convertir_vraiment):
    """IR1, IR2 : chaque C3D20R devient un /BRIC20 sur trois lignes (8, 8, 4 nœuds)."""
    rad = convertir_vraiment(_bloc_hexa20("C3D20R"))
    assert "/BRICK/" not in rad
    lignes = _carte(rad, "/BRIC20/")
    assert len(lignes) == 2 * 3
    premier = _entiers(lignes[0]) + _entiers(lignes[1]) + _entiers(lignes[2])
    assert premier[0] == 1
    # Dans _bloc_hexa20, les nœuds du 1er élément sont numérotés 1..20 dans l'ordre Abaqus.
    assert premier[1:] == list(range(1, 13)) + [17, 18, 19, 20] + [13, 14, 15, 16]
    assert [len(_entiers(l)) for l in lignes[:3]] == [9, 8, 4]


def test_c3d20r_propriete_isolid16_inpts222(convertir_vraiment):
    """IR3 : intégration réduite comme Abaqus, Icontrol à 0."""
    rad = convertir_vraiment(_bloc_hexa20("C3D20R"))
    valeurs = _entiers(_carte(rad, "/PROP/SOLID/")[1])
    assert valeurs[0] == 16
    assert valeurs[5] == 222


def test_c3d20_propriete_inpts333(convertir_vraiment):
    rad = convertir_vraiment(_bloc_hexa20("C3D20"))
    assert _entiers(_carte(rad, "/PROP/SOLID/")[1])[5] == 333
    assert len(_carte(rad, "/BRIC20/")) == 2 * 3


def test_face_d_un_hexa20_par_ses_coins(convertir_vraiment):
    """IR4 : la face S4 du 2e élément (x max) est le segment de ses 4 coins."""
    rad = convertir_vraiment(_bloc_hexa20("C3D20R"))
    segment = _entiers(_carte(rad, "/SURF/SEG/")[1])
    # Coins x max du 2e élément : nœuds 21, 22, 24, 23 dans _bloc_hexa20 (S4 = 2-3-7-6).
    assert segment == [0, 21, 22, 24, 23]


def test_piece_lineaire_garde_sa_propriete(convertir_vraiment):
    """IR3, cas limite : une pièce C3D8 de même matériau n'hérite pas
    d'Isolid 16, et reste un /BRICK."""
    rad = convertir_vraiment(_bloc_hexa20("C3D20R", avec_c3d8=True))
    assert len(_carte(rad, "/BRIC20/")) == 2 * 3
    assert len(_carte(rad, "/BRICK/")) == 1
    morceaux = rad.split("/PROP/SOLID/")[1:]
    isolids = sorted(_entiers(_carte("/PROP/SOLID/" + m, "/PROP/SOLID/")[1])[0] for m in morceaux)
    assert isolids == [16, 24]


def test_bric20_relu_par_la_vue_3d_comme_le_inp(convertir_vraiment, tmp_path):
    """IR1 et MA8 de vue3d/hub_maillage bout à bout : le .rad converti et le
    .inp d'origine donnent les mêmes cellules VTK à 20 nœuds."""
    from vue3d import hub_maillage
    convertir_vraiment(_bloc_hexa20("C3D20"), "aller_retour")
    depuis_rad = hub_maillage.lire_rad(tmp_path / "aller_retour_0000.rad")
    depuis_inp = hub_maillage.lire_inp(tmp_path / "aller_retour.inp")
    (bloc_rad,) = [b for b in depuis_rad.blocs if b.genre == "hexa20"]
    (bloc_inp,) = [b for b in depuis_inp.blocs if b.genre == "hexa20"]
    assert bloc_rad.numeros == bloc_inp.numeros == [1, 2]
    assert bloc_rad.noeuds == bloc_inp.noeuds



# =============================================================================
# 1.3 : pentas à 15 nœuds (C3D15), IR5 de inp2rad.py
# =============================================================================

# Arêtes d'un penta dans l'ordre Abaqus des milieux 7 à 15 (rangs depuis 0).
_ARETES_PENTA = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3), (0, 3), (1, 4), (2, 5)]


def _hexa_et_penta() -> str:
    """Texte d'un .inp façon PrePoMax : un C3D20R et un C3D15 collés par la
    face x = 10, dans la MÊME pièce (deux lignes *Element, même Elset)."""
    numeros: dict[tuple, int] = {}
    noeuds: list[str] = []

    def nid(point):
        if point not in numeros:
            numeros[point] = len(numeros) + 1
            noeuds.append(f"{numeros[point]}, " + ", ".join(str(5.0 * c) for c in point))
        return numeros[point]

    def avec_milieux(coins, aretes):
        liste = [nid(p) for p in coins]
        liste += [nid(tuple((u + v) // 2 for u, v in zip(coins[a], coins[b]))) for a, b in aretes]
        return liste

    hexa = avec_milieux([(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0),
                         (0, 0, 2), (2, 0, 2), (2, 2, 2), (0, 2, 2)], _ARETES_ABAQUS)
    # Prisme : triangle (2,0)-(4,0)-(2,2) extrudé selon z ; sa face 3-1-4-6 est
    # la face x = 2 de l'hexa.
    penta = avec_milieux([(2, 0, 0), (4, 0, 0), (2, 2, 0),
                          (2, 0, 2), (4, 0, 2), (2, 2, 2)], _ARETES_PENTA)
    lignes = ["*Heading", "essai penta15", "*Node", *noeuds,
              "*Element, Type=C3D20R, Elset=Solid_part-1",
              "1, " + ", ".join(map(str, hexa[:15])) + ",", ", ".join(map(str, hexa[15:])),
              "*Element, Type=C3D15, Elset=Solid_part-1",
              "2, " + ", ".join(map(str, penta)),
              "*Elset, Elset=SECT_1", "Solid_part-1",
              "*Surface, Name=Dessus_penta, Type=Element", "2, S2",
              "*Material, Name=S235", "*Density", "7.85e-09", "*Elastic", "210000, 0.3",
              "*Solid section, Elset=SECT_1, Material=S235",
              "*Step", "*Dynamic, Explicit", ", 0.001", "*End step"]
    return "\n".join(lignes) + "\n", hexa, penta


def test_ordre_penta15_en_bric20_degenere(monkeypatch):
    """IR5 : coins 1 2 3 3 4 5 6 6, milieux des arêtes écrasées à 0, milieu
    vertical 3-6 deux fois."""
    for nom in ("tkinter", "tkinter.filedialog", "tkinter.messagebox", "inp2rad_altair"):
        monkeypatch.delitem(sys.modules, nom, raising=False)
    conv = _convertisseur_seul()
    a = list(range(101, 116))          # nœuds Abaqus 1..15 -> 101..115
    assert conv.simulhub_noeuds_bric20(a) == [
        101, 102, 103, 103, 104, 105, 106, 106,
        107, 108, 0, 109,
        113, 114, 115, 115,
        110, 111, 0, 112]
    with pytest.raises(ValueError):
        conv.simulhub_noeuds_bric20(a[:14])   # cas limite : penta tronqué


def test_c3d15_dans_une_piece_c3d20r(convertir_vraiment, capsys):
    """IR5 : le penta devient un /BRIC20 de la même pièce, propriété Isolid 16
    sans avertissement de mélange ; sa face S2 est un triangle de coins."""
    texte, _hexa, penta = _hexa_et_penta()
    rad = convertir_vraiment(texte, "mixte")
    assert "WARNING" not in capsys.readouterr().out
    assert "Unknown element type" not in rad
    cartes = rad.split("/BRIC20/")[1:]
    assert len(cartes) == 2                               # un bloc par ligne *Element
    lignes_penta = _carte("/BRIC20/" + cartes[1], "/BRIC20/")
    ecrit = _entiers(lignes_penta[0]) + _entiers(lignes_penta[1]) + _entiers(lignes_penta[2])
    assert ecrit[0] == 2
    assert ecrit[1:9] == [penta[0], penta[1], penta[2], penta[2], penta[3], penta[4], penta[5], penta[5]]
    assert ecrit[11] == ecrit[19] == 0
    valeurs = _entiers(_carte(rad, "/PROP/SOLID/")[1])
    assert (valeurs[0], valeurs[5]) == (16, 222)
    segment = [v for v in _entiers(_carte(rad, "/SURF/SEG/")[1]) if v]
    assert sorted(segment) == sorted([penta[3], penta[4], penta[5]])


def test_penta15_relu_par_la_vue_3d_comme_le_inp(convertir_vraiment, tmp_path):
    """IR5 et MA9 de hub_maillage bout à bout : mêmes cellules VTK depuis le
    .rad (BRIC20 dégénéré) et depuis le .inp (C3D15)."""
    from vue3d import hub_maillage
    texte, _hexa, _penta = _hexa_et_penta()
    convertir_vraiment(texte, "mixte")
    depuis_rad = hub_maillage.lire_rad(tmp_path / "mixte_0000.rad")
    depuis_inp = hub_maillage.lire_inp(tmp_path / "mixte.inp")
    for genre in ("hexa20", "penta15"):
        (bloc_rad,) = [b for b in depuis_rad.blocs if b.genre == genre]
        (bloc_inp,) = [b for b in depuis_inp.blocs if b.genre == genre]
        assert bloc_rad.numeros == bloc_inp.numeros
        assert bloc_rad.noeuds == bloc_inp.noeuds
