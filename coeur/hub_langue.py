# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — coeur/hub_langue.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : NOMS_LANGUES ; LG6 contrôle aussi les expressions {{ … }} des pages web) ; 1.0 (2026-12-16)
================================================================================

RÔLE
----
Traduction de l'interface (chantier de traduction, étape 2 : le socle).
Choix de Louis (2026-12-16) : gettext, catalogues .po, le FRANÇAIS reste la
langue source. Le code écrit ses textes en français et les fait passer par
tr() ; une autre langue n'est qu'une table « phrase française → traduction ».

    from coeur.hub_langue import tr, trn
    bouton.setText(tr("Lancer"))
    message = tr("{n} fichiers classés").format(n=nombre)     # JAMAIS de f-string
    titre = trn("{n} étude", "{n} études", n).format(n=n)

PLACE DANS L'ARCHITECTURE
-------------------------
Module du cœur : utilisé par bureau/ (Qt), serveur/appli/ (trame) et vue3d/.
C'est pour cela que QTranslator n'est pas employé : le cœur n'importe pas Qt
et le serveur n'en a pas. RadEdit, autonome, en a une COPIE (rad_langue.py) :
tout ce qui suit la ligne « CODE COMMUN » doit rester identique dans les deux
fichiers (tests/test_hub_langue.py le vérifie).

Rangement des catalogues (convention gettext, lue par Poedit) :
    <dossier des langues>/<code>/LC_MESSAGES/<domaine>.po
    SimulHub : langues/en/LC_MESSAGES/simulhub.po   (racine du dépôt)
    RadEdit  : outils/RadEdit/langues/en/LC_MESSAGES/radedit.po
L'emplacement fait partie du logiciel (comme les icônes), pas des études :
il n'est donc pas réglable dans hub_config.ini.

Pas de fichier .mo binaire dans le dépôt, ni d'étape de compilation : le .po
est lu, transformé en .mo EN MÉMOIRE, et confié à gettext.GNUTranslations de
la bibliothèque standard (pluriels compris). Poedit peut écrire des .mo à
côté : ils sont ignorés.

POURQUOI tr() ET PAS _()
------------------------
Le nom habituel de gettext est _(). Or le code de SimulHub et de RadEdit
emploie _ comme variable jetable une soixantaine de fois (« for _ in … »,
« a, _ = … »). Une telle ligne au niveau d'un module écraserait la fonction
sans aucun message, et tous les textes suivants resteraient en français.

INVARIANTS
----------
  LG1  Bibliothèque standard seulement. Ni Qt, ni trame, ni processus.
  LG2  Le français est la langue source. Une phrase sans traduction, un
       catalogue absent ou une langue inconnue rendent le texte FRANÇAIS
       inchangé : jamais d'exception à l'affichage.
  LG3  Le module lit les .po, il n'écrit AUCUN fichier. fusionner_po() rend
       un TEXTE ; l'écriture est faite par outils/langues/maj_catalogues.py.
  LG4  Seul l'AFFICHAGE est traduit. Les valeurs enregistrées (statut
       « fait », clés JSON, noms de phases, de dossiers, clés du .ini,
       mots-clés RADIOSS) ne passent JAMAIS par tr() : une étude doit se
       relire quelle que soit la langue de celui qui l'a écrite.
  LG5  Un catalogue illisible n'est pas une erreur bloquante, mais n'est pas
       avalé non plus : charger() rend le français ET un message, que
       l'interface doit montrer.
  LG6  Une traduction dont les champs {nom} diffèrent de ceux du texte
       français est ÉCARTÉE au chargement, avec un message. Sinon le
       .format() qui suit planterait (KeyError) chez l'utilisateur.
       (1.1) Même règle pour les expressions {{ … }} des gabarits de page
       web (trame) : elles doivent être recopiées à l'identique, sinon la
       page afficherait une valeur fausse ou rien.
  LG7  Les entrées marquées « fuzzy » (à revoir) et les entrées obsolètes
       (« #~ ») ne sont jamais utilisées.
  LG8  Les phrases à traduire s'écrivent EN LITTÉRAL dans l'appel :
       tr("Lancer"), jamais tr(variable). L'extracteur lit le code sans
       l'exécuter et ne voit que les littéraux. Pour une constante de module,
       marquer() la signale à l'extracteur et tr(CONSTANTE) la traduit à
       l'affichage (la ligne porte alors le commentaire « LG8-ok », qui
       dit à l'extracteur que c'est voulu).
================================================================================
"""

# ============================ CODE COMMUN ============================
# Tout ce qui suit est identique dans coeur/hub_langue.py (SimulHub) et dans
# outils/RadEdit/rad_langue.py (RadEdit). Corriger les deux ensemble.

from __future__ import annotations

import ast
import gettext
import io
import re
import string
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

__version__ = "1.1"

LANGUE_SOURCE = "fr"

# Nom de chaque langue DANS cette langue, pour les listes de choix : on
# reconnaît « English » même quand l'interface est dans une langue qu'on ne
# lit pas. Jamais traduits. Une langue absente d'ici s'affiche par son code.
NOMS_LANGUES = {"fr": "Français", "en": "English", "de": "Deutsch", "es": "Español",
                "it": "Italiano", "pt": "Português", "pt_BR": "Português (Brasil)"}

# Noms des fonctions repérées par l'extracteur (LG8).
_FONCTIONS = {"tr": ("texte",), "marquer": ("texte",),
              "trn": ("singulier", "pluriel"), "trc": ("contexte", "texte")}

_SEPARATEUR_CONTEXTE = "\x04"       # convention gettext (msgctxt)


# --- Lecture d'un .po ---------------------------------------------------------

@dataclass
class EntreePo:
    """Une entrée d'un catalogue .po."""
    msgid: str
    msgstr: list[str] = field(default_factory=lambda: [""])
    msgid_pluriel: str | None = None
    contexte: str | None = None
    approximative: bool = False          # drapeau « fuzzy » (LG7)
    references: list[str] = field(default_factory=list)

    @property
    def cle(self) -> tuple[str | None, str]:
        return (self.contexte, self.msgid)

    @property
    def traduite(self) -> bool:
        return any(self.msgstr) and not self.approximative


class ErreurPo(ValueError):
    """Fichier .po mal formé : le message donne le fichier et la ligne."""


def _chaine(litteral: str, ou: str) -> str:
    """Décode une chaîne entre guillemets d'un .po (échappements C)."""
    litteral = litteral.strip()
    if len(litteral) < 2 or litteral[0] != '"' or litteral[-1] != '"':
        raise ErreurPo(f"{ou} : chaîne attendue entre guillemets, lu {litteral!r}")
    try:
        # Les échappements du .po (\n, \t, \", \\) sont ceux de Python.
        return ast.literal_eval(litteral)
    except (ValueError, SyntaxError) as exc:
        raise ErreurPo(f"{ou} : chaîne illisible ({exc})") from None


def lire_po(texte: str, nom: str = "<po>",
            obsoletes: bool = False) -> tuple[dict[str, str], list[EntreePo]]:
    """Analyse le texte d'un .po.

    Rend (en-tête, entrées). L'en-tête est le msgstr de l'entrée msgid "",
    découpé en clés (« Plural-Forms »…). Les entrées obsolètes « #~ » sont
    sautées (LG7), sauf avec obsoletes=True : fusionner_po() les relit pour
    rendre sa traduction à une phrase qui revient dans le code. Lève ErreurPo
    sur une ligne incompréhensible.
    """
    entrees: list[EntreePo] = []
    courante: dict | None = None
    champ: str | None = None             # dernier mot-clé lu, pour les suites

    def clore():
        nonlocal courante, champ
        if courante and "msgid" in courante:
            pluriels = sorted(k for k in courante if k.startswith("msgstr["))
            msgstr = ([courante[k] for k in pluriels] if pluriels
                      else [courante.get("msgstr", "")])
            entrees.append(EntreePo(
                msgid=courante["msgid"], msgstr=msgstr,
                msgid_pluriel=courante.get("msgid_plural"),
                contexte=courante.get("msgctxt"),
                approximative="fuzzy" in courante.get("_drapeaux", ""),
                references=courante.get("_refs", [])))
        courante, champ = None, None

    for numero, brute in enumerate(texte.splitlines(), start=1):
        ou = f"{nom}:{numero}"
        ligne = brute.strip()
        if not ligne:
            clore()
            continue
        if ligne.startswith("#~"):
            if not obsoletes:
                continue
            ligne = ligne[2:].strip()
        if ligne.startswith("#"):
            if courante and "msgid" in courante:
                clore()
            courante = courante or {}
            if ligne.startswith("#,"):
                courante["_drapeaux"] = courante.get("_drapeaux", "") + ligne[2:]
            elif ligne.startswith("#:"):
                courante.setdefault("_refs", []).extend(ligne[2:].split())
            continue
        if ligne.startswith('"'):
            if courante is None or champ is None:
                raise ErreurPo(f"{ou} : suite de chaîne sans mot-clé")
            courante[champ] += _chaine(ligne, ou)
            continue
        mot, _sep, reste = ligne.partition(" ")
        if mot not in ("msgctxt", "msgid", "msgid_plural", "msgstr") and not (
                mot.startswith("msgstr[") and mot.endswith("]")):
            raise ErreurPo(f"{ou} : mot-clé inconnu « {mot} »")
        if mot in ("msgctxt", "msgid") and courante and "msgid" in courante:
            clore()                                   # entrée sans ligne vide
        courante = courante or {}
        courante[mot] = _chaine(reste, ou)
        champ = mot
    clore()

    entete: dict[str, str] = {}
    gardees = []
    for e in entrees:
        if e.msgid == "" and e.contexte is None:
            for ligne in e.msgstr[0].splitlines():
                cle, _sep, valeur = ligne.partition(":")
                if _sep:
                    entete[cle.strip()] = valeur.strip()
        else:
            gardees.append(e)
    return entete, gardees


# --- Contrôle des champs {nom} (LG6) -----------------------------------------

def champs_format(texte: str) -> set[str] | None:
    """Noms des champs {…} d'un texte, ou None s'il n'est pas un gabarit valide."""
    try:
        return {nom.split(".")[0].split("[")[0]
                for _lit, nom, _spec, _conv in string.Formatter().parse(texte)
                if nom is not None}
    except ValueError:
        return None


_RE_MOUSTACHE = re.compile(r"\{\{.*?\}\}")


def _probleme_champs(e: EntreePo) -> str | None:
    """Raison d'écarter une traduction (LG6), ou None si elle est sûre."""
    moustaches = sorted(_RE_MOUSTACHE.findall(e.msgid))
    if moustaches:
        # Gabarit de page web : les expressions {{ … }} sont du code exécuté
        # par la page, à recopier telles quelles.
        for traduction in e.msgstr:
            if traduction and sorted(_RE_MOUSTACHE.findall(traduction)) != moustaches:
                return "expressions {{ … }} différentes du texte français"
        return None
    attendus = champs_format(e.msgid)
    if e.msgid_pluriel is not None:
        pluriel = champs_format(e.msgid_pluriel)
        attendus = None if attendus is None or pluriel is None else attendus | pluriel
    for traduction in e.msgstr:
        if not traduction:
            continue
        lus = champs_format(traduction)
        if attendus is None:
            # Le français n'est pas un gabarit (accolade seule) : la traduction
            # doit garder le même nombre d'accolades, rien de plus à vérifier.
            if traduction.count("{") != e.msgid.count("{"):
                return "accolades différentes du texte français"
        elif lus is None:
            return "accolade non fermée dans la traduction"
        elif not lus <= attendus:
            return f"champ(s) inconnu(s) {sorted(lus - attendus)}"
    return None


# --- .po → .mo en mémoire -----------------------------------------------------

def _mo(entrees: Iterable[EntreePo], entete: dict[str, str]) -> bytes:
    """Fabrique un .mo (format GNU, sans table de hachage), comme msgfmt.py."""
    entete = dict(entete)
    entete["Content-Type"] = "text/plain; charset=UTF-8"   # décodage par gettext
    catalogue = {"": "".join(f"{k}: {v}\n" for k, v in entete.items())}
    for e in entrees:
        cle = e.msgid if e.contexte is None else e.contexte + _SEPARATEUR_CONTEXTE + e.msgid
        if e.msgid_pluriel is not None:
            cle += "\0" + e.msgid_pluriel
        catalogue[cle] = "\0".join(e.msgstr)
    cles = sorted(catalogue)
    ids = strs = b""
    offsets = []
    for cle in cles:
        bcle, bval = cle.encode("utf-8"), catalogue[cle].encode("utf-8")
        offsets.append((len(ids), len(bcle), len(strs), len(bval)))
        ids += bcle + b"\0"
        strs += bval + b"\0"
    n = len(cles)
    debut_cles = 7 * 4 + 16 * n
    debut_vals = debut_cles + len(ids)
    table_cles, table_vals = [], []
    for o1, l1, o2, l2 in offsets:
        table_cles += [l1, o1 + debut_cles]
        table_vals += [l2, o2 + debut_vals]
    sortie = struct.pack("Iiiiiii", 0x950412DE, 0, n, 7 * 4, 7 * 4 + n * 8, 0, 0)
    sortie += struct.pack(f"{len(table_cles)}i", *table_cles)
    sortie += struct.pack(f"{len(table_vals)}i", *table_vals)
    return sortie + ids + strs


# --- Catalogue chargé ---------------------------------------------------------

class Catalogue:
    """Traductions d'une langue. Le français (ou un échec) rend les textes tels quels."""

    def __init__(self, langue: str = LANGUE_SOURCE,
                 traductions: gettext.NullTranslations | None = None,
                 messages: list[str] | None = None) -> None:
        self.langue = langue
        self._t = traductions or gettext.NullTranslations()
        # Problèmes rencontrés au chargement (LG5, LG6) : à montrer.
        self.messages = messages or []

    def tr(self, texte: str) -> str:
        return self._t.gettext(texte)

    def trn(self, singulier: str, pluriel: str, n: int) -> str:
        return self._t.ngettext(singulier, pluriel, n)

    def trc(self, contexte: str, texte: str) -> str:
        return self._t.pgettext(contexte, texte)


_RE_CODE = re.compile(r"[a-z]{2,3}(_[A-Z]{2})?")


def code_valide(langue: str) -> bool:
    """Vrai pour un code de langue gettext (« fr », « en », « pt_BR »).

    Le code entre dans un chemin de fichier : un code libre (« ../x ») ferait
    lire un catalogue hors du dossier des langues.
    """
    return bool(_RE_CODE.fullmatch(langue or ""))


def chemin_po(dossier: Path, domaine: str, langue: str) -> Path:
    """Emplacement du catalogue d'une langue (convention gettext)."""
    return Path(dossier) / langue / "LC_MESSAGES" / f"{domaine}.po"


def langues_disponibles(dossier: Path, domaine: str) -> list[str]:
    """Le français, puis chaque langue qui a un catalogue, par ordre alphabétique."""
    dossier = Path(dossier)
    autres = sorted(p.name for p in dossier.iterdir()
                    if p.is_dir() and chemin_po(dossier, domaine, p.name).is_file()
                    and p.name != LANGUE_SOURCE) if dossier.is_dir() else []
    return [LANGUE_SOURCE] + autres


def charger(dossier: Path, domaine: str, langue: str) -> Catalogue:
    """Catalogue d'une langue. Ne lève jamais d'exception (LG2, LG5).

    Langue source, langue vide ou catalogue absent : textes français, sans
    message pour la langue source, avec un message sinon.
    """
    langue = (langue or LANGUE_SOURCE).strip()
    if langue == LANGUE_SOURCE:
        return Catalogue()
    if not code_valide(langue):
        return Catalogue(messages=[
            f"Langue « {langue} » : code invalide, textes en français."])
    chemin = chemin_po(dossier, domaine, langue)
    if not chemin.is_file():
        return Catalogue(messages=[
            f"Langue « {langue} » : catalogue {chemin} introuvable, textes en français."])
    try:
        entete, entrees = lire_po(chemin.read_text(encoding="utf-8"), str(chemin))
    except (OSError, UnicodeDecodeError, ErreurPo) as exc:
        return Catalogue(messages=[
            f"Langue « {langue} » : catalogue illisible, textes en français ({exc})."])
    messages, gardees = [], []
    for e in entrees:
        if not e.traduite:
            continue                                         # LG2, LG7
        raison = _probleme_champs(e)
        if raison:
            messages.append(f"Traduction écartée ({raison}) : « {e.msgid} »")   # LG6
            continue
        gardees.append(e)
    try:
        traductions = gettext.GNUTranslations(io.BytesIO(_mo(gardees, entete)))
    except (ValueError, SyntaxError, OSError) as exc:
        # Plural-Forms mal écrit, en particulier : gettext le refuse.
        return Catalogue(messages=messages + [
            f"Langue « {langue} » : en-tête du catalogue refusé ({exc}), textes en français."])
    return Catalogue(langue, traductions, messages)


# --- Catalogue en service et fonctions d'appel --------------------------------

_courant = Catalogue()


def installer(catalogue: Catalogue) -> None:
    """Met un catalogue en service pour tr(), trn(), trc(). Au démarrage seulement :
    les textes déjà affichés ne changent pas (un changement de langue s'applique
    au redémarrage)."""
    global _courant
    _courant = catalogue


def langue_courante() -> str:
    return _courant.langue


def tr(texte: str) -> str:
    """Texte traduit dans la langue en service (le français si rien ne convient)."""
    return _courant.tr(texte)


def trn(singulier: str, pluriel: str, n: int) -> str:
    """Forme singulier ou pluriel selon n, traduite."""
    return _courant.trn(singulier, pluriel, n)


def trc(contexte: str, texte: str) -> str:
    """Texte traduit dans un contexte, pour un même mot français à deux sens
    (« Ouvrir » un fichier, « Ouvrir » un panneau)."""
    return _courant.trc(contexte, texte)


def marquer(texte: str) -> str:
    """Signale un littéral à l'extracteur sans le traduire (constantes, LG8)."""
    return texte


# --- Extraction et fusion (outils de développement) ---------------------------

@dataclass
class ChaineExtraite:
    msgid: str
    msgid_pluriel: str | None
    contexte: str | None
    reference: str            # fichier source (sans numéro de ligne, voir extraire)


def extraire(source: str, nom: str) -> tuple[list[ChaineExtraite], list[str]]:
    """Chaînes de tr(), trn(), trc() et marquer() dans un code Python.

    Le code est analysé, jamais exécuté. Rend (chaînes, avertissements) : un
    appel dont l'argument n'est pas un littéral est signalé (LG8), car sa
    phrase ne pourra pas être traduite.
    """
    chaines, avertissements = [], []
    lignes = source.splitlines()
    for noeud in ast.walk(ast.parse(source, filename=nom)):
        if not (isinstance(noeud, ast.Call) and isinstance(noeud.func, ast.Name)
                and noeud.func.id in _FONCTIONS):
            continue
        attendus = len(_FONCTIONS[noeud.func.id])
        args = noeud.args[:attendus]
        ref = f"{nom}:{noeud.lineno}"
        if len(args) < attendus or not all(
                isinstance(a, ast.Constant) and isinstance(a.value, str) for a in args):
            # « LG8-ok » en commentaire sur la ligne : appel voulu sur une
            # variable dont les valeurs possibles sont marquées par marquer().
            if "LG8-ok" in lignes[noeud.lineno - 1]:
                continue
            avertissements.append(f"{ref} : {noeud.func.id}() sans texte littéral (LG8)")
            continue
        valeurs = [a.value for a in args]
        # Référence = le FICHIER seul : avec le numéro de ligne, le .po
        # changerait à chaque ligne ajoutée au-dessus, et le test « catalogue
        # à jour » échouerait sans qu'aucune phrase n'ait changé.
        ref = nom
        if noeud.func.id == "trn":
            chaines.append(ChaineExtraite(valeurs[0], valeurs[1], None, ref))
        elif noeud.func.id == "trc":
            chaines.append(ChaineExtraite(valeurs[1], None, valeurs[0], ref))
        else:
            chaines.append(ChaineExtraite(valeurs[0], None, None, ref))
    return chaines, avertissements


def _po_chaine(texte: str) -> str:
    echappe = (texte.replace("\\", "\\\\").replace('"', '\\"')
               .replace("\n", "\\n").replace("\t", "\\t"))
    return f'"{echappe}"'


def fusionner_po(ancien: str, chaines: list[ChaineExtraite], langue: str,
                 nb_pluriels: int = 2, pluriel: str = "(n != 1)") -> str:
    """Nouveau texte .po : les chaînes du code, avec les traductions déjà faites.

    - une phrase toujours présente garde sa traduction et son drapeau fuzzy ;
    - une phrase nouvelle arrive vide ;
    - une phrase disparue du code est gardée en commentaire « #~ » (LG7), pour
      ne pas perdre une traduction si la phrase revient.
    Rien n'est écrit ici (LG3). L'ordre est celui du code, pour que deux
    passages successifs donnent un fichier identique.
    """
    entete, anciennes = lire_po(ancien, obsoletes=True) if ancien.strip() else ({}, [])
    par_cle = {e.cle: e for e in anciennes}
    entete.setdefault("Project-Id-Version", "")
    entete.setdefault("Language", langue)
    entete["Content-Type"] = "text/plain; charset=UTF-8"
    entete.setdefault("Plural-Forms", f"nplurals={nb_pluriels}; plural={pluriel};")
    lignes = ['msgid ""', 'msgstr ""']
    lignes += [_po_chaine(f"{k}: {v}\n") for k, v in entete.items()]

    vues: dict[tuple[str | None, str], list[str]] = {}
    ordre: list[ChaineExtraite] = []
    for c in chaines:
        cle = (c.contexte, c.msgid)
        if cle not in vues:
            vues[cle] = []
            ordre.append(c)
        if c.reference not in vues[cle]:
            vues[cle].append(c.reference)
    for c in ordre:
        cle = (c.contexte, c.msgid)
        avant = par_cle.get(cle)
        lignes.append("")
        lignes.append("#: " + " ".join(vues[cle]))
        if avant and avant.approximative:
            lignes.append("#, fuzzy")
        if c.contexte is not None:
            lignes.append(f"msgctxt {_po_chaine(c.contexte)}")
        lignes.append(f"msgid {_po_chaine(c.msgid)}")
        if c.msgid_pluriel is not None:
            lignes.append(f"msgid_plural {_po_chaine(c.msgid_pluriel)}")
            anciens = avant.msgstr if avant and avant.msgid_pluriel is not None else []
            for i in range(nb_pluriels):
                valeur = anciens[i] if i < len(anciens) else ""
                lignes.append(f"msgstr[{i}] {_po_chaine(valeur)}")
        else:
            valeur = avant.msgstr[0] if avant and avant.msgid_pluriel is None else ""
            lignes.append(f"msgstr {_po_chaine(valeur)}")
    for e in anciennes:
        if e.cle not in vues and e.traduite:
            lignes.append("")
            if e.contexte is not None:
                lignes.append(f"#~ msgctxt {_po_chaine(e.contexte)}")
            lignes.append(f"#~ msgid {_po_chaine(e.msgid)}")
            if e.msgid_pluriel is not None:
                lignes.append(f"#~ msgid_plural {_po_chaine(e.msgid_pluriel)}")
                lignes += [f"#~ msgstr[{i}] {_po_chaine(v)}" for i, v in enumerate(e.msgstr)]
            else:
                lignes.append(f"#~ msgstr {_po_chaine(e.msgstr[0])}")
    return "\n".join(lignes) + "\n"
