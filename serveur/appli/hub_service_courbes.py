# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_service_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-17 : titres des fichiers proposés avec « / » sur tout système) ;
          1.3 (2026-12-16 : « N° de ligne » traduit à l'affichage) ; 1.2 (2026-12-16 : messages et listes de choix traduisibles, tr() de coeur/hub_langue) ;
          1.1 (2026-12-14 : rangé dans serveur/appli/, imports « from coeur import … ») ; avant : 1.0 (2026-12-14) — version serveur, lot 8 (page Courbes)
================================================================================

ROLE DU MODULE
--------------
Tout ce que fait la page « Courbes » de l'appli web, SANS trame ni Qt :
l'équivalent serveur de la classe AssistantCourbes de hub_gui_courbes, moins
l'affichage. Un « Atelier » tient le modèle de tracé ouvert, les tables lues,
le zoom de l'écran, et sait :
    - ouvrir un modèle .courbes.json, ou partir d'un fichier .csv/.xlsx ;
    - ajouter, régler et retirer des sources (lecture en tâche de fond,
      avec jeton comme W3) ;
    - ajouter, modifier, dupliquer, déplacer, retirer des courbes ;
    - gérer graphes et axes Y, la mise en forme ;
    - dessiner l'image de l'écran (même dessin que le bureau), zoomer par
      un rectangle tracé à la souris, figer le zoom ;
    - enregistrer le modèle et exporter image, CSV, export autonome.

Les décisions de calcul restent dans hub_courbes (T1–T16), le dessin dans
hub_courbes_rendu, les écritures dans hub_actions. Ce module ne fait que
l'enchaînement, comme hub_gui_courbes sur le bureau, et en reprend les
règles W (numéros d'origine cités là où elles s'appliquent).

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_courbes.py  hub_courbes_rendu.py  hub_actions.py  hub_service.py
            \\               |                 |              /
             +------- hub_service_courbes.py (CE MODULE) ----+
                                   |
                         hub_web_courbes.py (page trame)

INVARIANTS
----------
F1  Aucun import Qt ni trame. Aucune écriture disque directe : modèles,
    images, CSV et exports autonomes passent par hub_actions
    (ecrire_fichier_neuf, qui ne remplace jamais rien, et
    remplacer_modele_courbes, qui ne réécrit qu'un modèle reconnu à son
    contenu, A9). C'est W1 du bureau.
F2  Tout fichier lu (source, modèle) et tout dossier d'écriture est contrôlé
    par hub_service.verifier_chemin : sous une racine d'études, sinon refus.
    Une source d'un modèle qui pointe hors des racines n'est pas lue : elle
    reçoit un message d'erreur, comme une source absente. Un nom de fichier
    saisi pour un enregistrement ou un export est un NOM seul (ni « / », ni
    « \\ », ni « .. ») : on écrit toujours dans le dossier du tracé.
F3  Le zoom de l'écran ne modifie jamais le modèle (W6). Seul figer_zoom
    recopie les limites affichées dans les axes, sauf celles d'un axe Y
    aligné, qui se déduisent de y1 (W13).
F4  L'image de l'écran est dessinée par hub_courbes_rendu.dessiner, la
    fonction de l'export et du bureau : ce que l'on voit est ce que l'on
    exporte, aux dimensions près. Fond blanc, comme l'export (H3).
F5  Rien n'échoue en silence (W4) : erreur et avertissements de lecture de
    chaque source, messages du calcul et du dessin sont rendus par
    messages(). Une valeur saisie invalide est refusée avec un message et
    rien n'est modifié (pas d'« ignoré » silencieux).
F6  Lectures en tâche de fond avec JETON (comme W3) : le résultat d'une
    lecture devenue périmée (source relue, retirée, modèle changé) est
    ignoré. lire_table est une fonction pure, appelable dans un fil ; seuls
    lectures_a_faire et lecture_terminee touchent l'atelier, dans le fil de
    l'appli.

LIMITES CONNUES
---------------
  - Un seul tracé ouvert à la fois (le bureau en ouvre un par onglet).
  - Pas de relecture automatique d'une source modifiée sur le disque (W8
    du bureau) : bouton « Relire ».
================================================================================
"""

from __future__ import annotations

import base64
import dataclasses
import io
import time
from dataclasses import dataclass, field
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import is_color_like
from matplotlib.figure import Figure

from coeur import hub_courbes
from coeur import hub_courbes_rendu
from serveur.appli import hub_service
from coeur.hub_actions import ecrire_fichier_neuf, remplacer_modele_courbes
from coeur.hub_core import Configuration
from coeur.hub_langue import marquer, tr
from coeur.hub_courbes import (
    INDICE_LIGNE,
    NATURE_COLONNES,
    NATURE_CROISEE,
    NATURE_OPERATION,
    NATURE_SPECTRE,
    NOM_LIGNE,
    OPERATION_AUCUNE,
    Courbe,
    ErreurCourbes,
    Graphe,
    Modele,
    RefColonne,
    Table,
)

__version__ = "1.4"

# Valeur d'un choix de colonne qui veut dire « garder la référence
# enregistrée » : la table n'est pas lue, ou la colonne n'y est plus (T4).
# Même valeur que GARDER du bureau.
GARDER = -2

# Taille de l'image de l'écran, en pixels, à 100 points par pouce.
LARGEUR_ECRAN = 1100
HAUTEUR_ECRAN = 640
DPI_ECRAN = 100
# Un rectangle de zoom plus petit (en pixels) est un clic, pas un zoom.
ZOOM_MIN_PX = 6

# --- Choix proposés par la page (mêmes listes que le bureau) -------------------
STYLES = (("-", marquer("continu")), ("--", marquer("tirets")),
          (":", marquer("pointillés")), ("-.", marquer("mixte")))
UNITES_TEMPS = ((1.0, "s"), (1e-3, "ms"), (1e-6, "µs"))
POSITIONS_LEGENDE = (
    ("best", marquer("dans le cadre, automatique")),
    ("upper right", marquer("dans le cadre, en haut à droite")),
    ("upper left", marquer("dans le cadre, en haut à gauche")),
    ("lower right", marquer("dans le cadre, en bas à droite")),
    ("lower left", marquer("dans le cadre, en bas à gauche")),
    ("center right", marquer("dans le cadre, à droite")),
    ("center left", marquer("dans le cadre, à gauche")),
    ("upper center", marquer("dans le cadre, en haut")),
    ("lower center", marquer("dans le cadre, en bas")),
    ("dehors_dessous", marquer("hors du cadre, sous le graphe")),
    ("dehors_droite", marquer("hors du cadre, à droite")),
    ("dehors_gauche", marquer("hors du cadre, à gauche")),
)
COTES = (("gauche", marquer("à gauche")), ("droite", marquer("à droite")))
GRILLES = ((hub_courbes.GRILLE_ALIGNEE, marquer("alignée sur y1")),
           (hub_courbes.GRILLE_POINTILLES, marquer("pointillés propres")),
           (hub_courbes.GRILLE_AUCUNE, marquer("aucune")))
NATURES = ((NATURE_COLONNES, marquer("Colonnes d'un fichier")),
           (NATURE_OPERATION, marquer("Opération entre deux courbes (A op B)")),
           (NATURE_CROISEE, marquer("Courbe croisée : Y de B en fonction du Y de A")),
           (NATURE_SPECTRE, marquer("Spectre (FFT) d'une courbe")))
OPERATIONS = ((hub_courbes.OPERATION_AUCUNE, marquer("aucune")),
              (hub_courbes.OPERATION_DERIVEE, marquer("dérivée par rapport à X")),
              (hub_courbes.OPERATION_INTEGRALE, marquer("intégrale par rapport à X")))
SEPARATEURS = (("", marquer("auto")), (";", "« ; »"), (",", "« , »"),
               ("\t", marquer("tabulation")),
               (" ", marquer("espaces")))
DECIMALES = (("", marquer("auto")), (".", "« . »"), (",", "« , »"))


def _items(paires) -> list[dict]:
    """Paires (valeur, texte) -> éléments de liste Vuetify."""
    # Les textes sont marqués par marquer() (constantes du module) : ils sont
    # traduits ici, au moment de construire la liste (Z11 de hub_web).
    return [{"value": v, "title": tr(t)} for v, t in paires]   # LG8-ok


def choix() -> dict:
    """Toutes les listes de choix fixes de la page, prêtes pour Vuetify."""
    return {
        "natures": _items(NATURES),
        "operations": _items(OPERATIONS),
        "methodes": _items((m, hub_courbes.LIBELLES_METHODES[m])
                           for m in hub_courbes.METHODES_DERIVEE),
        "operateurs": _items((o, hub_courbes.SYMBOLES_OPERATEURS[o])
                             for o in hub_courbes.OPERATEURS),
        "grandeurs": _items((g, hub_courbes.LIBELLES_GRANDEURS[g])
                            for g in hub_courbes.GRANDEURS_FFT),
        "fenetres": _items((f, hub_courbes.LIBELLES_FENETRES[f])
                           for f in hub_courbes.FENETRES_FFT),
        "unites_temps": _items(UNITES_TEMPS),
        "styles": _items(STYLES),
        "positions": _items(POSITIONS_LEGENDE),
        "cotes": _items(COTES),
        "grilles": _items(GRILLES),
        "separateurs": _items(SEPARATEURS),
        "decimales": _items(DECIMALES),
        "cfc": [str(c) for c in hub_courbes.CFC_COURANTES],
    }


# =============================================================================
# Petits outils
# =============================================================================

def _nombre(texte, quoi: str) -> float:
    """Nombre saisi, virgule décimale acceptée (F5 : refus avec message)."""
    if isinstance(texte, (int, float)) and not isinstance(texte, bool):
        return float(texte)
    try:
        return float(str(texte).strip().replace(",", "."))
    except ValueError:
        raise ErreurCourbes(tr("« {texte} » n'est pas un nombre ({quoi}).")
                            .format(texte=texte, quoi=quoi)) from None


def _nombre_ou_rien(texte, quoi: str) -> float | None:
    """Comme _nombre, mais un champ vide vaut None (borne automatique)."""
    if texte is None or str(texte).strip() == "":
        return None
    return _nombre(texte, quoi)


def _texte_nombre(valeur: float | None) -> str:
    return "" if valeur is None else f"{valeur:g}"


def nom_de_fichier(nom: str, extension: str) -> str:
    """Contrôle un nom saisi et ajoute l'extension s'il le faut (F2).

    Raises:
        ErreurCourbes : nom vide, avec un chemin, ou « .. ».
    """
    nom = (nom or "").strip()
    if not nom:
        raise ErreurCourbes("Donnez un nom de fichier.")
    if "/" in nom or "\\" in nom or nom in (".", "..") or nom.startswith(".."):
        raise ErreurCourbes(tr("« {nom} » : un nom de fichier seul, sans dossier.")
                            .format(nom=nom))
    if not nom.lower().endswith(extension.lower()):
        nom += extension
    return nom


@dataclass
class Lecture:
    """Une lecture de source à faire en tâche de fond (F6)."""
    identifiant: str
    jeton: int
    chemin: Path
    feuille: str | None
    separateur: str | None
    decimale: str | None


def lire_table(lecture: Lecture) -> tuple[Table | None, str]:
    """Lit une source. Fonction PURE, appelable dans un fil (F6).

    Returns:
        (table, "") ou (None, message d'erreur).
    """
    try:
        return hub_courbes.lire_source(lecture.chemin, lecture.feuille,
                                       lecture.separateur, lecture.decimale), ""
    except ErreurCourbes as erreur:
        return None, str(erreur)
    except OSError as erreur:
        return None, tr("lecture impossible ({erreur})").format(erreur=erreur)


# =============================================================================
# L'atelier : un tracé ouvert
# =============================================================================

@dataclass
class Atelier:
    """Le tracé ouvert dans la page Courbes, et tout ce qui l'entoure."""

    config: Configuration
    modele: Modele = field(default_factory=Modele)
    chemin_modele: Path | None = None
    # Dossier où vont les enregistrements et les exports (F2).
    dossier: Path | None = None
    # Étude d'où vient le tracé : sert à proposer ses fichiers sources.
    etude: Path | None = None
    tables: dict[str, Table] = field(default_factory=dict)
    erreurs: dict[str, str] = field(default_factory=dict)
    origines: dict[str, dict] = field(default_factory=dict)
    autonome: bool = False
    modifie: bool = False
    # Zoom de l'écran, par graphe : {graphe: {"x": (a, b), "y1": (a, b), ...}} (F3).
    zoom: dict[str, dict[str, tuple[float, float]]] = field(default_factory=dict)
    en_lecture: set[str] = field(default_factory=set)
    _jetons: dict[str, int] = field(default_factory=dict)
    _jeton_suivant: int = 1
    _figure: Figure | None = None
    _messages_dessin: list[str] = field(default_factory=list)
    # Messages du calcul fait par le dernier image_ecran, consommés par
    # messages() : la page dessine puis lit les messages, sans recalculer.
    _messages_calcul: list[str] | None = None

    # --- emplacement ---------------------------------------------------------

    def etude_de(self, chemin: Path) -> Path | None:
        """Dossier de l'étude (racine/projet/étude) qui contient `chemin`."""
        chemin = Path(chemin).resolve()
        for racine in self.config.racines:
            racine = Path(racine).resolve()
            try:
                relatif = chemin.relative_to(racine)
            except ValueError:
                continue
            if len(relatif.parts) >= 2:
                return racine / relatif.parts[0] / relatif.parts[1]
        return None

    def _dossier_par_defaut(self) -> Path | None:
        if self.chemin_modele is not None:
            return self.chemin_modele.parent
        for source in self.modele.sources:
            return Path(source.chemin).parent
        return self.etude

    def fichiers_proposes(self) -> list[dict]:
        """Sources possibles : .csv et .xlsx de l'étude, dossiers « _ » exclus."""
        if self.etude is None or not self.etude.is_dir():
            return []
        trouves = []
        for chemin in sorted(self.etude.rglob("*")):
            relatif = chemin.relative_to(self.etude)
            if any(p.startswith("_") for p in relatif.parts):
                continue
            if chemin.is_file() and chemin.suffix.lower() in hub_courbes.EXTENSIONS_SOURCES:
                trouves.append({"title": relatif.as_posix(), "value": str(chemin)})   # « / » partout
        return trouves

    # --- ouvrir --------------------------------------------------------------

    def nouveau(self, etude: str | Path | None = None) -> None:
        """Tracé vide. `etude` : dossier d'étude dont on proposera les fichiers."""
        dossier = (hub_service.verifier_chemin(etude, self.config, dossier=True)
                   if etude else None)
        self._charger(hub_courbes.ModeleOuvert(modele=Modele()), None)
        self.etude = self.etude_de(dossier) if dossier is not None else None
        self.dossier = self.etude

    def ouvrir_modele(self, chemin: str | Path) -> None:
        """Ouvre un .courbes.json (modèle ou export autonome) sous les racines (F2)."""
        resolu = hub_service.verifier_chemin(chemin, self.config)
        ouvert = hub_courbes.ouvrir_modele(resolu)
        self._charger(ouvert, resolu)

    def ouvrir_fichier(self, chemin: str | Path) -> str:
        """Point d'entrée depuis la page Études : un modèle, ou une source.

        Une source ouvre un tracé NEUF avec cette source et une première
        courbe (colonnes 1 et 2, comme le bureau : rien n'est interprété, T2).
        Rend "modele" ou "source".
        """
        resolu = hub_service.verifier_chemin(chemin, self.config)
        if hub_courbes.est_nom_de_modele(resolu):
            self.ouvrir_modele(resolu)
            return "modele"
        if resolu.suffix.lower() not in hub_courbes.EXTENSIONS_SOURCES:
            raise ErreurCourbes(tr("{nom} : ni un modèle de tracé, ni un .csv/.xlsx.")
                                .format(nom=resolu.name))
        self._charger(hub_courbes.ModeleOuvert(modele=Modele()), None)
        self.etude = self.etude_de(resolu)
        self.modele.ajouter_source(resolu)
        self.dossier = resolu.parent
        self.modifie = True
        return "source"

    def _charger(self, ouvert: hub_courbes.ModeleOuvert, chemin: Path | None) -> None:
        self._jetons.clear()            # F6 : toute lecture en cours devient périmée
        self.en_lecture.clear()
        self.modele = ouvert.modele
        self.chemin_modele = chemin
        self.autonome = ouvert.autonome
        self.origines = dict(ouvert.origines)
        self.tables = dict(ouvert.tables_integrees)
        self.erreurs = {}
        self.zoom = {}
        self.modifie = False
        self._figure = None
        if chemin is not None:
            self.etude = self.etude_de(chemin)
            self.dossier = chemin.parent

    # --- lectures (F6) -------------------------------------------------------

    def lectures_a_faire(self, identifiants=None) -> list[Lecture]:
        """Prépare la lecture des sources (toutes par défaut).

        Une source hors des racines (F2) ne donne pas de lecture : elle reçoit
        directement son message d'erreur.
        """
        if self.autonome:
            return []
        a_faire = []
        for source in self.modele.sources:
            if identifiants is not None and source.identifiant not in identifiants:
                continue
            self.erreurs.pop(source.identifiant, None)
            try:
                chemin = hub_service.verifier_chemin(str(source.chemin), self.config)
            except hub_service.ErreurService as erreur:
                self.tables.pop(source.identifiant, None)
                self.erreurs[source.identifiant] = str(erreur)
                self._jetons.pop(source.identifiant, None)
                self.en_lecture.discard(source.identifiant)
                continue
            jeton = self._jeton_suivant
            self._jeton_suivant += 1
            self._jetons[source.identifiant] = jeton
            self.en_lecture.add(source.identifiant)
            a_faire.append(Lecture(source.identifiant, jeton, chemin, source.feuille,
                                   source.separateur, source.decimale))
        return a_faire

    def lecture_terminee(self, lecture: Lecture, table: Table | None, erreur: str) -> bool:
        """Range le résultat d'une lecture. Rend faux s'il était périmé (F6)."""
        if self._jetons.get(lecture.identifiant) != lecture.jeton:
            return False
        del self._jetons[lecture.identifiant]
        self.en_lecture.discard(lecture.identifiant)
        if table is None:
            self.tables.pop(lecture.identifiant, None)
            self.erreurs[lecture.identifiant] = erreur
        else:
            self.tables[lecture.identifiant] = table
            self.erreurs.pop(lecture.identifiant, None)
        return True

    def lire_tout_de_suite(self, identifiants=None) -> None:
        """Lit les sources dans le fil courant (tests, petits fichiers)."""
        for lecture in self.lectures_a_faire(identifiants):
            self.lecture_terminee(lecture, *lire_table(lecture))

    # --- sources -------------------------------------------------------------

    def _exiger_ordinaire(self) -> None:
        if self.autonome:
            raise ErreurCourbes(tr("Un export autonome ne relit aucun fichier. Enregistrez-le "
                                   "d'abord comme modèle ordinaire (« Enregistrer sous »)."))

    def ajouter_source(self, chemin: str | Path) -> str:
        """Ajoute une source (F2). Aucune courbe n'est créée (T2). Rend son id."""
        self._exiger_ordinaire()
        resolu = hub_service.verifier_chemin(chemin, self.config)
        if resolu.suffix.lower() not in hub_courbes.EXTENSIONS_SOURCES:
            raise ErreurCourbes(tr("{nom} : seuls les .csv et .xlsx sont des sources.")
                                .format(nom=resolu.name))
        source = self.modele.ajouter_source(resolu)
        if self.etude is None:
            self.etude = self.etude_de(resolu)
        if self.dossier is None:
            self.dossier = resolu.parent
        self.modifie = True
        return source.identifiant

    def retirer_source(self, identifiant: str) -> int:
        """Retire une source et les courbes qui en dépendent. Rend leur nombre."""
        retirees = self.modele.retirer_source(identifiant)
        for dico in (self.tables, self.erreurs, self._jetons):
            dico.pop(identifiant, None)
        self.en_lecture.discard(identifiant)
        self.modifie = True
        return retirees

    def courbes_d_une_source(self, identifiant: str) -> int:
        """Nombre de courbes retirées avec la source (pour la confirmation)."""
        directes = {c.identifiant for c in self.modele.courbes
                    if c.nature == NATURE_COLONNES and c.source == identifiant}
        return len(directes | self.modele.dependants(directes))

    def regler_lecture(self, identifiant: str, separateur: str | None, decimale: str | None,
                       feuille: str | None) -> bool:
        """Impose séparateur, décimale ou feuille (T3). Rend vrai s'il faut relire."""
        source = self.modele.source(identifiant)
        if source is None:
            raise ErreurCourbes(tr("Source inconnue : {identifiant}")
                                .format(identifiant=identifiant))
        nouveau = (separateur or None, decimale or None, feuille or None)
        if nouveau == (source.separateur, source.decimale, source.feuille):
            return False
        source.separateur, source.decimale, source.feuille = nouveau
        self.modifie = True
        return True

    def colonnes(self, identifiant: str) -> list[dict]:
        """Choix de colonnes d'une source : N° de ligne, puis chaque colonne."""
        elements = [{"value": INDICE_LIGNE, "title": tr(NOM_LIGNE)}]  # LG8-ok : nom stocké en français
        table = self.tables.get(identifiant)
        if table is not None:
            elements += [{"value": i, "title": f"{i + 1} · {hub_courbes.nom_affiche(n)}"}
                         for i, n in enumerate(table.colonnes)]
        return elements

    def _choix_colonne(self, table: Table | None, ref: RefColonne) -> tuple[int, str]:
        """Valeur à présélectionner pour une référence, et sa mention si perdue."""
        if ref.indice == INDICE_LIGNE:
            return INDICE_LIGNE, ""
        if table is None:
            return GARDER, tr("{nom} (source non lue)").format(
                nom=hub_courbes.nom_affiche(ref.nom))
        try:
            indice, _ = hub_courbes.resoudre_colonne(table, ref)
        except ErreurCourbes:
            return GARDER, tr("⚠ {nom} (introuvable)").format(
                nom=hub_courbes.nom_affiche(ref.nom))
        return indice, ""

    @staticmethod
    def _ref(table: Table | None, valeur, ancienne: RefColonne) -> RefColonne:
        """Choix d'une liste -> référence nom ET position (T4)."""
        if valeur is None or valeur == GARDER or table is None:
            return ancienne
        valeur = int(valeur)
        if valeur == INDICE_LIGNE:
            return RefColonne(NOM_LIGNE, INDICE_LIGNE)
        if not 0 <= valeur < len(table.colonnes):
            raise ErreurCourbes(tr("Colonne {numero} absente de la source.")
                                .format(numero=valeur + 1))
        return RefColonne(table.colonnes[valeur], valeur)

    # --- courbes -------------------------------------------------------------

    def _courbe(self, identifiant: str) -> Courbe:
        courbe = self.modele.courbe(identifiant)
        if courbe is None:
            raise ErreurCourbes(tr("Courbe inconnue : {identifiant}")
                                .format(identifiant=identifiant))
        return courbe

    def ajouter_courbe(self, source: str = "", methode: str = "milieux") -> str:
        """Courbe « colonnes » sur une source (la première par défaut)."""
        if not self.modele.sources:
            raise ErreurCourbes(tr("Ajoutez d'abord un fichier source."))
        cible = self.modele.source(source) or self.modele.sources[0]
        table = self.tables.get(cible.identifiant)
        if table is not None and table.colonnes:
            x = RefColonne(table.colonnes[0], 0)
            iy = 1 if len(table.colonnes) > 1 else 0
            y = RefColonne(table.colonnes[iy], iy)
        else:
            x, y = RefColonne(NOM_LIGNE, INDICE_LIGNE), RefColonne("Colonne 1", 0)
        courbe = self.modele.ajouter_courbe(Courbe(source=cible.identifiant, x=x, y=y,
                                                   methode_derivee=methode))
        self.modifie = True
        return courbe.identifiant

    def ajouter_calculee(self, a: str = "", methode: str = "milieux") -> str:
        """Courbe « opération » : A = `a` (ou la première), B = une autre."""
        if not self.modele.courbes:
            raise ErreurCourbes(tr("Une courbe calculée combine deux courbes : "
                                   "ajoutez-en d'abord au moins une."))
        premiere = self.modele.courbe(a) or self.modele.courbes[0]
        autres = [c for c in self.modele.courbes if c is not premiere]
        b = autres[0] if autres else premiere
        courbe = self.modele.ajouter_courbe(Courbe(nature=NATURE_OPERATION,
                                                   a=premiere.identifiant, b=b.identifiant,
                                                   methode_derivee=methode))
        self.modifie = True
        return courbe.identifiant

    def ajouter_spectre(self, a: str = "", methode: str = "milieux") -> str:
        """Spectre d'une courbe, rangé dans un graphe de spectres (W15)."""
        if not self.modele.courbes:
            raise ErreurCourbes(tr("Un spectre analyse une courbe : ajoutez-en d'abord une."))
        analysee = self.modele.courbe(a) or self.modele.courbes[0]
        graphe = None
        for g in self.modele.graphes:
            courbes = self.modele.courbes_du_graphe(g.identifiant)
            if courbes and all(hub_courbes.domaine(self.modele, c.identifiant)
                               == hub_courbes.DOMAINE_FREQUENCE for c in courbes):
                graphe = g
                break
        if graphe is None:
            graphe = self.modele.ajouter_graphe(tr("Spectre"))
            graphe.axe_x.libelle = tr("Fréquence [Hz]")
            # Un spectre unilatéral commence à 0 Hz (W15).
            graphe.axe_x.minimum = 0.0
        courbe = self.modele.ajouter_courbe(Courbe(
            nature=NATURE_SPECTRE, a=analysee.identifiant, graphe=graphe.identifiant,
            temps_en_s=analysee.temps_en_s, methode_derivee=methode))
        self.modele.actif = graphe.identifiant
        self.modifie = True
        return courbe.identifiant

    def dupliquer_courbe(self, identifiant: str) -> str:
        courbe = self._courbe(identifiant)
        rang = self.modele.courbes.index(courbe)
        copie = dataclasses.replace(courbe, identifiant="",
                                    x=RefColonne(courbe.x.nom, courbe.x.indice),
                                    y=RefColonne(courbe.y.nom, courbe.y.indice))
        self.modele.ajouter_courbe(copie, rang + 1)
        self.modifie = True
        return copie.identifiant

    def deplacer_courbe(self, identifiant: str, sens: int) -> None:
        """L'ordre est celui de la légende et des couleurs automatiques."""
        courbes = self.modele.courbes
        rang = courbes.index(self._courbe(identifiant))
        cible = rang + (1 if sens > 0 else -1)
        if 0 <= cible < len(courbes):
            courbes[rang], courbes[cible] = courbes[cible], courbes[rang]
            self.modifie = True

    def dependants(self, identifiant: str) -> list[str]:
        """Courbes retirées avec celle-ci (pour la confirmation, W10)."""
        return sorted(self.modele.dependants({identifiant}))

    def retirer_courbe(self, identifiant: str) -> int:
        """Retire une courbe et celles qui en dépendent (W10). Rend leur nombre."""
        self._courbe(identifiant)
        nombre = self.modele.retirer_courbes({identifiant})
        self.modifie = True
        return nombre

    def basculer_visible(self, identifiant: str, visible: bool) -> None:
        self._courbe(identifiant).visible = bool(visible)
        self.modifie = True

    def courbe_en_dict(self, identifiant: str) -> dict:
        """Tout ce que la fiche d'une courbe affiche et modifie."""
        c = self._courbe(identifiant)
        table = self.tables.get(c.source)
        x, perdue_x = self._choix_colonne(table, c.x)
        y, perdue_y = self._choix_colonne(table, c.y)
        exclues = {c.identifiant} | self.modele.dependants({c.identifiant})   # W10
        candidates = [{"value": o.identifiant,
                       "title": f"{o.identifiant} — "
                                f"{o.libelle or hub_courbes.resume_definition(o, self.modele)}"}
                      for o in self.modele.courbes if o.identifiant not in exclues]
        graphe = self.modele.graphe(c.graphe) or self.modele.graphe_actif
        return {
            "identifiant": c.identifiant, "nature": c.nature, "source": c.source,
            "x": x, "y": y, "perdue_x": perdue_x, "perdue_y": perdue_y,
            "a": c.a, "b": c.b, "operateur": c.operateur, "candidates": candidates,
            "fft_grandeur": c.fft_grandeur, "fft_fenetre": c.fft_fenetre,
            "fft_debut": _texte_nombre(c.fft_debut), "fft_fin": _texte_nombre(c.fft_fin),
            "fft_retrait_moyenne": c.fft_retrait_moyenne,
            "operation": c.operation, "methode_derivee": c.methode_derivee,
            "cfc": _texte_nombre(c.cfc), "temps_en_s": c.temps_en_s,
            "moyenne_glissante": int(c.moyenne_glissante or 0),
            "remise_a_zero": c.remise_a_zero, "valeur_absolue": c.valeur_absolue,
            "facteur_x": _texte_nombre(c.facteur_x), "decalage_x": _texte_nombre(c.decalage_x),
            "facteur_y": _texte_nombre(c.facteur_y), "decalage_y": _texte_nombre(c.decalage_y),
            "libelle": c.libelle, "visible": c.visible, "couleur": c.couleur,
            "style": c.style or "-", "epaisseur": _texte_nombre(c.epaisseur),
            "graphe": graphe.identifiant,
            # Côté affiché traduit, valeur enregistrée intacte (LG4).
            "axes": [{"value": a.identifiant,
                      "title": f"{a.identifiant} ({tr(dict(COTES).get(a.cote, a.cote))})"}  # LG8-ok
                     for a in graphe.axes_y],
            "axe": c.axe,
            "cfc_description": (hub_courbes.description_cfc(c.cfc) if c.cfc else "aucun filtre"),
        }

    def appliquer_courbe(self, d: dict) -> None:
        """Applique la fiche d'une courbe. Tout est validé AVANT de modifier (F5).

        Raises:
            ErreurCourbes : valeur invalide ; la courbe n'est alors pas changée.
        """
        ancienne = self._courbe(d.get("identifiant", ""))
        nature = d.get("nature", ancienne.nature)
        if nature not in hub_courbes.NATURES:
            raise ErreurCourbes(tr("Nature inconnue : {nature}").format(nature=nature))
        modifs: dict = {"nature": nature}
        exclues = {ancienne.identifiant} | self.modele.dependants({ancienne.identifiant})
        if nature == NATURE_COLONNES:
            source = d.get("source") or ancienne.source
            if self.modele.source(source) is None:
                raise ErreurCourbes("Choisissez le fichier de la courbe.")
            table = self.tables.get(source)
            modifs.update(source=source, x=self._ref(table, d.get("x"), ancienne.x),
                          y=self._ref(table, d.get("y"), ancienne.y))
        else:
            noms = ("a",) if nature == NATURE_SPECTRE else ("a", "b")
            for nom in noms:
                valeur = d.get(nom) or ""
                if self.modele.courbe(valeur) is None:
                    raise ErreurCourbes(tr("Choisissez la courbe {lettre}.")
                                        .format(lettre=nom.upper()))
                if valeur in exclues:   # W10 : pas de référence circulaire
                    raise ErreurCourbes(tr("La courbe {courbe} dépend de {autre} : référence "
                                           "circulaire.").format(courbe=valeur,
                                                                 autre=ancienne.identifiant))
                modifs[nom] = valeur
            if nature == NATURE_OPERATION:
                if d.get("operateur") not in hub_courbes.OPERATEURS:
                    raise ErreurCourbes(tr("Opérateur inconnu."))
                modifs["operateur"] = d["operateur"]
        if nature == NATURE_SPECTRE:
            debut = _nombre_ou_rien(d.get("fft_debut"), tr("début de la plage"))
            fin = _nombre_ou_rien(d.get("fft_fin"), tr("fin de la plage"))
            if debut is not None and fin is not None and not debut < fin:
                raise ErreurCourbes(tr("Le début de la plage doit précéder sa fin."))
            if d.get("fft_grandeur") not in hub_courbes.GRANDEURS_FFT \
                    or d.get("fft_fenetre") not in hub_courbes.FENETRES_FFT:
                raise ErreurCourbes(tr("Grandeur ou fenêtre du spectre inconnue."))
            modifs.update(fft_grandeur=d["fft_grandeur"], fft_fenetre=d["fft_fenetre"],
                          fft_debut=debut, fft_fin=fin,
                          fft_retrait_moyenne=bool(d.get("fft_retrait_moyenne")))
        # --- traitement (ordre fixe T5) ---
        operation = d.get("operation", OPERATION_AUCUNE)
        if operation not in hub_courbes.OPERATIONS:
            raise ErreurCourbes(tr("Opération inconnue : {operation}").format(operation=operation))
        methode = d.get("methode_derivee", ancienne.methode_derivee)
        if methode not in hub_courbes.METHODES_DERIVEE:
            raise ErreurCourbes(tr("Méthode de dérivée inconnue : {methode}")
                                .format(methode=methode))
        cfc = _nombre_ou_rien(d.get("cfc"), "classe CFC")
        if cfc is not None and not cfc > 0:
            raise ErreurCourbes(tr("Classe CFC « {valeur} » invalide.")
                                .format(valeur=d.get("cfc")))
        if nature == NATURE_SPECTRE:
            # T16 : dérivée, intégrale et CFC supposent un X en temps.
            operation, cfc = OPERATION_AUCUNE, None
        temps = _nombre(d.get("temps_en_s", ancienne.temps_en_s), tr("unité de X"))
        if not temps > 0:
            raise ErreurCourbes(tr("Unité de X invalide."))
        try:
            moyenne = int(d.get("moyenne_glissante") or 0)
        except (TypeError, ValueError):
            raise ErreurCourbes(
                tr("Moyenne glissante : nombre entier de points attendu.")) from None
        if moyenne < 0:
            raise ErreurCourbes(tr("Moyenne glissante : nombre de points positif attendu."))
        modifs.update(operation=operation, methode_derivee=methode, cfc=cfc, temps_en_s=temps,
                      moyenne_glissante=moyenne, remise_a_zero=bool(d.get("remise_a_zero")),
                      valeur_absolue=bool(d.get("valeur_absolue")))
        for nom, quoi in (("facteur_x", tr("facteur X")), ("decalage_x", tr("décalage X")),
                          ("facteur_y", tr("facteur Y")), ("decalage_y", tr("décalage Y"))):
            modifs[nom] = _nombre(d.get(nom, getattr(ancienne, nom)), quoi)
        # --- apparence ---
        couleur = (d.get("couleur") or "").strip()
        if couleur and not is_color_like(couleur):
            raise ErreurCourbes(tr("Couleur « {couleur} » inconnue (exemple : #1f77b4, red).")
                                .format(couleur=couleur))
        style = d.get("style") or "-"
        if style not in dict(STYLES):
            raise ErreurCourbes(tr("Trait inconnu : {style}").format(style=style))
        epaisseur = _nombre(d.get("epaisseur", ancienne.epaisseur), tr("épaisseur"))
        if not epaisseur > 0:
            raise ErreurCourbes(tr("L'épaisseur doit être positive."))
        graphe = self.modele.graphe(d.get("graphe") or ancienne.graphe)
        if graphe is None:
            raise ErreurCourbes("Graphe inconnu.")
        axe = d.get("axe") or hub_courbes.AXE_PRINCIPAL
        if graphe.axe(axe) is None:
            axe = hub_courbes.AXE_PRINCIPAL       # axe d'un autre graphe : y1
        modifs.update(libelle=(d.get("libelle") or "").strip(),
                      visible=bool(d.get("visible", True)), couleur=couleur, style=style,
                      epaisseur=epaisseur, axe=axe)
        # Tout est valide : on remplace.
        nouvelle = dataclasses.replace(ancienne, **modifs)
        rang = self.modele.courbes.index(ancienne)
        self.modele.courbes[rang] = nouvelle
        if graphe.identifiant != nouvelle.graphe:
            self.modele.deplacer_vers_graphe(nouvelle, graphe.identifiant)
            nouvelle.axe = axe if graphe.axe(axe) else hub_courbes.AXE_PRINCIPAL
        self.modifie = True

    # --- graphes et mise en forme -------------------------------------------

    def choisir_graphe(self, identifiant: str) -> None:
        """Graphe affiché. N'est pas une modification du modèle (W14)."""
        if self.modele.graphe(identifiant) is not None:
            self.modele.actif = identifiant

    def ajouter_graphe(self, nom: str = "") -> str:
        graphe = self.modele.ajouter_graphe((nom or "").strip())
        self.modele.actif = graphe.identifiant
        self.modifie = True
        return graphe.identifiant

    def retirer_graphe(self, identifiant: str) -> int:
        """Retire un graphe ; ses courbes passent, masquées, dans le premier (T15)."""
        if len(self.modele.graphes) < 2:
            raise ErreurCourbes("Il reste toujours au moins un graphe.")
        nombre = self.modele.retirer_graphe(identifiant)
        self.zoom.pop(identifiant, None)
        self.modifie = True
        return nombre

    def forme_en_dict(self) -> dict:
        """Mise en forme du graphe affiché."""
        g = self.modele.graphe_actif
        return {
            "nom": g.nom, "titre": g.titre,
            "x_libelle": g.axe_x.libelle, "x_min": _texte_nombre(g.axe_x.minimum),
            "x_max": _texte_nombre(g.axe_x.maximum), "x_log": g.axe_x.log,
            "axes_y": [{"identifiant": a.identifiant, "cote": a.cote, "libelle": a.libelle,
                        "min": _texte_nombre(a.minimum), "max": _texte_nombre(a.maximum),
                        "log": a.log, "grille": a.grille} for a in g.axes_y],
            "grille": g.grille, "legende": g.legende, "position_legende": g.position_legende,
            "aligner_zeros": g.aligner_zeros,
            "largeur_cm": g.export.largeur_cm, "hauteur_cm": g.export.hauteur_cm,
            "dpi": g.export.dpi, "csv_separateur": g.export.csv_separateur,
            "csv_decimale": g.export.csv_decimale,
        }

    def appliquer_forme(self, d: dict) -> None:
        """Applique la mise en forme du graphe affiché, après validation (F5)."""
        g = self.modele.graphe_actif
        x_min = _nombre_ou_rien(d.get("x_min"), "borne X")
        x_max = _nombre_ou_rien(d.get("x_max"), "borne X")
        axes = []
        par_id = {a.identifiant: a for a in g.axes_y}
        for brut in d.get("axes_y") or []:
            axe = par_id.get(brut.get("identifiant"))
            if axe is None:
                continue
            if brut.get("cote") not in dict(COTES):
                raise ErreurCourbes(tr("Côté inconnu pour {axe}.")
                                    .format(axe=axe.identifiant))
            if brut.get("grille") not in hub_courbes.GRILLES_AXE:
                raise ErreurCourbes(tr("Grille inconnue pour {axe}.")
                                    .format(axe=axe.identifiant))
            borne = tr("borne de {axe}").format(axe=axe.identifiant)
            axes.append((axe, brut.get("cote"), brut.get("libelle") or "",
                         _nombre_ou_rien(brut.get("min"), borne),
                         _nombre_ou_rien(brut.get("max"), borne),
                         bool(brut.get("log")), brut.get("grille")))
        position = d.get("position_legende", g.position_legende)
        if position not in hub_courbes.POSITIONS_LEGENDE:
            raise ErreurCourbes(tr("Position de légende inconnue : {position}")
                                .format(position=position))
        largeur = _nombre(d.get("largeur_cm", g.export.largeur_cm), tr("largeur"))
        hauteur = _nombre(d.get("hauteur_cm", g.export.hauteur_cm), tr("hauteur"))
        dpi = int(_nombre(d.get("dpi", g.export.dpi), tr("résolution")))
        if not (largeur > 0 and hauteur > 0 and dpi > 0):
            raise ErreurCourbes(tr("Taille et résolution d'export : valeurs positives attendues."))
        separateur = d.get("csv_separateur", g.export.csv_separateur)
        decimale = d.get("csv_decimale", g.export.csv_decimale)
        if separateur not in (";", ",", "\t") or decimale not in (".", ","):
            raise ErreurCourbes(tr("Séparateur ou décimale du CSV inconnu."))
        if separateur == decimale:
            raise ErreurCourbes(tr("Le séparateur du CSV et la décimale doivent différer."))
        # Tout est valide : on applique.
        g.nom = (d.get("nom") or "").strip()
        g.titre = d.get("titre") or ""
        g.axe_x.libelle = d.get("x_libelle") or ""
        g.axe_x.minimum, g.axe_x.maximum = x_min, x_max
        g.axe_x.log = bool(d.get("x_log"))
        for axe, cote, libelle, minimum, maximum, log, grille in axes:
            axe.cote, axe.libelle, axe.minimum, axe.maximum = cote, libelle, minimum, maximum
            axe.log, axe.grille = log, grille
        g.grille = bool(d.get("grille"))
        g.legende = bool(d.get("legende"))
        g.position_legende = position
        g.aligner_zeros = bool(d.get("aligner_zeros"))
        g.export.largeur_cm, g.export.hauteur_cm, g.export.dpi = largeur, hauteur, dpi
        g.export.csv_separateur, g.export.csv_decimale = separateur, decimale
        self.modifie = True

    def ajouter_axe_y(self) -> str:
        axe = self.modele.ajouter_axe_y()       # ErreurCourbes au-delà de MAX_AXES_Y
        self.modifie = True
        return axe.identifiant

    def retirer_axe_y(self, identifiant: str) -> int:
        """Retire un axe Y ; ses courbes reviennent sur y1 (T12)."""
        nombre = self.modele.retirer_axe_y(identifiant)
        self.zoom.get(self.modele.actif, {}).pop(identifiant, None)
        self.modifie = True
        return nombre

    # --- calcul, messages, image (F4, F5) -----------------------------------

    def series(self):
        return hub_courbes.calculer(self.modele, self.tables)

    def messages(self) -> list[str]:
        """Tout ce qui n'a pas pu être lu ou tracé, et pourquoi (F5, W4)."""
        messages = []
        for source in self.modele.sources:
            nom = Path(source.chemin).name
            if source.identifiant in self.en_lecture:
                continue
            if source.identifiant in self.erreurs:
                messages.append(f"{nom} : {self.erreurs[source.identifiant]}")
            table = self.tables.get(source.identifiant)
            if table is not None:
                messages.extend(f"{nom} : {m}" for m in table.avertissements)
        du_calcul, self._messages_calcul = self._messages_calcul, None
        if du_calcul is None:
            _, du_calcul = self.series()
        return messages + du_calcul + self._messages_dessin

    def image_ecran(self, largeur: int = LARGEUR_ECRAN, hauteur: int = HAUTEUR_ECRAN) -> bytes:
        """PNG du graphe affiché, zoom de l'écran compris (F3, F4).

        La figure est gardée : zoomer() s'en sert pour convertir des pixels
        en valeurs, axe par axe (échelles log comprises).
        """
        graphe = self.modele.graphe_actif
        series, self._messages_calcul = self.series()
        du_graphe = hub_courbes.series_du_graphe(series, graphe.identifiant)
        figure = Figure(figsize=(largeur / DPI_ECRAN, hauteur / DPI_ECRAN), dpi=DPI_ECRAN)
        FigureCanvasAgg(figure)
        self._messages_dessin = hub_courbes_rendu.dessiner(figure, graphe, du_graphe)
        limites = self.zoom.get(graphe.identifiant, {})
        axes_mpl = getattr(figure, "simulhub_axes", {})
        if limites and axes_mpl:
            if "x" in limites:
                axes_mpl["y1"].set_xlim(*limites["x"])
            for identifiant, mpl in axes_mpl.items():
                if identifiant in limites:
                    mpl.set_ylim(*limites[identifiant])
        tampon = io.BytesIO()
        figure.savefig(tampon, format="png", dpi=DPI_ECRAN, facecolor="white")
        self._figure = figure
        return tampon.getvalue()

    def image_ecran_url(self, largeur: int = LARGEUR_ECRAN, hauteur: int = HAUTEUR_ECRAN) -> str:
        """L'image de l'écran en adresse « data: », prête pour une balise img."""
        return "data:image/png;base64," + base64.b64encode(
            self.image_ecran(largeur, hauteur)).decode("ascii")

    def zoomer(self, x0: float, y0: float, x1: float, y1: float) -> bool:
        """Zoom sur un rectangle, en pixels de l'IMAGE (origine en haut à gauche).

        Ne touche pas au modèle (F3). Rend faux si le rectangle est trop petit
        ou si aucune image n'a encore été dessinée.
        """
        figure = self._figure
        axes_mpl = getattr(figure, "simulhub_axes", None) if figure is not None else None
        if not axes_mpl or abs(x1 - x0) < ZOOM_MIN_PX or abs(y1 - y0) < ZOOM_MIN_PX:
            return False
        hauteur = figure.bbox.height
        coins = [(x0, hauteur - y0), (x1, hauteur - y1)]
        limites = {}
        principal = axes_mpl["y1"]
        xs = [principal.transData.inverted().transform(c)[0] for c in coins]
        limites["x"] = (min(xs), max(xs))
        for identifiant, mpl in axes_mpl.items():
            ys = [mpl.transData.inverted().transform(c)[1] for c in coins]
            limites[identifiant] = (min(ys), max(ys))
        self.zoom[self.modele.actif] = limites
        return True

    def vue_entiere(self) -> None:
        """Oublie le zoom de l'écran du graphe affiché (F3)."""
        self.zoom.pop(self.modele.actif, None)

    def figer_zoom(self) -> bool:
        """Recopie le zoom de l'écran dans les axes du modèle (F3, W6, W13)."""
        limites = self.zoom.get(self.modele.actif)
        if not limites:
            return False
        graphe = self.modele.graphe_actif
        if "x" in limites:
            graphe.axe_x.minimum, graphe.axe_x.maximum = (float(v) for v in limites["x"])
        for axe in graphe.axes_y:
            if axe.identifiant not in limites:
                continue
            if axe.identifiant != "y1" and axe.grille == hub_courbes.GRILLE_ALIGNEE:
                continue      # W13 : ses bornes se déduisent de y1
            axe.minimum, axe.maximum = (float(v) for v in limites[axe.identifiant])
        self.zoom.pop(self.modele.actif, None)
        self.modifie = True
        return True

    # --- enregistrer et exporter (F1, F2) -----------------------------------

    def dossier_ecriture(self) -> Path:
        """Dossier où vont modèle et exports, contrôlé sous les racines (F2)."""
        dossier = self.dossier or self._dossier_par_defaut()
        if dossier is None:
            raise ErreurCourbes(tr("Ce tracé n'a pas encore de dossier : ajoutez une source "
                                   "ou ouvrez-le depuis une étude."))
        return hub_service.verifier_chemin(str(dossier), self.config, dossier=True)

    def nom_de_base(self) -> str:
        if self.chemin_modele is not None and hub_courbes.est_nom_de_modele(self.chemin_modele):
            return self.chemin_modele.name[: -len(hub_courbes.EXTENSION_MODELE)]
        return "courbes"

    def enregistrer(self, nom: str = "", remplacer: bool = False) -> Path:
        """Enregistre le modèle (A9 pour une réécriture).

        Sans nom : réécrit le modèle ouvert (s'il en a un et n'est pas
        autonome). Avec un nom : « Enregistrer sous » dans le dossier du
        tracé ; un fichier existant n'est remplacé que si `remplacer` est vrai
        ET que c'est un modèle de courbes (A9).
        """
        if not nom:
            if self.chemin_modele is None or self.autonome:
                raise ErreurCourbes(tr("Donnez un nom au modèle (« Enregistrer sous »)."))
            destination, remplacer = self.chemin_modele, True
            hub_service.verifier_chemin(str(destination.parent), self.config, dossier=True)
        else:
            destination = self.dossier_ecriture() / nom_de_fichier(
                nom, hub_courbes.EXTENSION_MODELE)
        contenu = hub_courbes.octets_modele(self.modele, destination)
        if destination.exists() and not remplacer:
            raise ErreurCourbes(tr("{nom} existe déjà.").format(nom=destination.name))
        if remplacer:
            ecrit = remplacer_modele_courbes(destination, contenu, hub_courbes.FORMAT_MODELE)
        else:
            ecrit = ecrire_fichier_neuf(destination, contenu)
        if self.autonome:
            # Rouvert : il relit désormais les fichiers d'origine.
            self.ouvrir_modele(ecrit)
        else:
            self.chemin_modele = Path(ecrit)
            self.dossier = self.chemin_modele.parent
            self.modifie = False
        return Path(ecrit)

    def _series_du(self, graphe: Graphe) -> list:
        if self.en_lecture:
            raise ErreurCourbes(tr("Des sources sont encore en lecture : attendez la fin."))
        series, _ = self.series()
        return hub_courbes.series_du_graphe(series, graphe.identifiant)

    def _exporter(self, nom: str, extension: str, tous: bool, fabrique) -> list[Path]:
        """Un fichier pour le graphe affiché, ou un par graphe (W14).

        Tout est calculé et tous les noms vérifiés AVANT la première écriture.
        """
        base = self.dossier_ecriture() / nom_de_fichier(nom, extension)
        graphes = self.modele.graphes if tous else [self.modele.graphe_actif]
        a_ecrire = []
        for graphe in graphes:
            series = self._series_du(graphe)
            if not series:
                if not tous:
                    raise ErreurCourbes(tr("Aucune courbe tracée à exporter ({graphe}).")
                                        .format(graphe=graphe.nom_affiche))
                continue
            chemin = hub_courbes_rendu.chemin_par_graphe(base, graphe) if tous else base
            a_ecrire.append((chemin, fabrique(graphe, series)))
        if not a_ecrire:
            raise ErreurCourbes(tr("Aucune courbe tracée à exporter."))
        noms = [c.name.lower() for c, _ in a_ecrire]
        doubles = sorted({n for n in noms if noms.count(n) > 1})
        if doubles:
            raise ErreurCourbes(tr("Deux graphes donnent le même nom ({liste}) : renommez l'un "
                                   "d'eux. Rien n'a été écrit.")
                                .format(liste=', '.join(doubles)))
        pris = [c.name for c, _ in a_ecrire if c.exists()]
        if pris:
            raise ErreurCourbes(tr("Ces fichiers existent déjà : {liste}. Un export ne remplace "
                                   "jamais un fichier ; rien n'a été écrit.")
                                .format(liste=', '.join(pris)))
        return [Path(ecrire_fichier_neuf(c, contenu)) for c, contenu in a_ecrire]

    def exporter_image(self, nom: str, format_image: str = "png",
                       tous: bool = False) -> list[Path]:
        """Image PNG ou JPEG, à la taille d'export du graphe (W7)."""
        if format_image not in ("png", "jpeg"):
            raise ErreurCourbes(tr("Format d'image inconnu : {format}").format(format=format_image))
        extension = ".png" if format_image == "png" else ".jpg"
        return self._exporter(nom, extension, tous,
                              lambda g, s: hub_courbes_rendu.rendre_image(g, s, format_image))

    def exporter_csv(self, nom: str, tous: bool = False) -> list[Path]:
        """CSV des courbes tracées, avec les réglages CSV de chaque graphe."""
        return self._exporter(nom, ".csv", tous, lambda g, s: hub_courbes.octets_csv(
            s, g.export.csv_separateur, g.export.csv_decimale))

    def exporter_autonome(self, nom: str = "") -> Path:
        """Modèle + données brutes + empreintes (T9). Ne remplace rien."""
        if self.en_lecture:
            raise ErreurCourbes(tr("Des sources sont encore en lecture : attendez la fin."))
        nom = nom or f"{self.nom_de_base()}_{time.strftime('%Y%m%d_%H%M%S')}"
        destination = self.dossier_ecriture() / nom_de_fichier(nom, hub_courbes.EXTENSION_MODELE)
        contenu = hub_courbes.octets_export_autonome(self.modele, self.tables, destination)
        return Path(ecrire_fichier_neuf(destination, contenu))

    # --- description pour la page -------------------------------------------

    def etat_source(self, identifiant: str) -> str:
        if identifiant in self.en_lecture:
            return tr("lecture en cours…")
        if identifiant in self.erreurs:
            return tr("ERREUR : {erreur}").format(erreur=self.erreurs[identifiant])
        table = self.tables.get(identifiant)
        if table is None:
            return tr("non lue")
        texte = table.description()
        if self.autonome:
            origine = self.origines.get(identifiant, {})
            texte += " — " + tr("données intégrées, origine {chemin}").format(
                chemin=origine.get("chemin", "?"))
        return texte

    def description(self) -> dict:
        """Tout ce que la page affiche, en types simples (JSON)."""
        m = self.modele
        actif = m.graphe_actif.identifiant
        try:
            dossier = str(self.dossier_ecriture())
        except (ErreurCourbes, hub_service.ErreurService):
            dossier = ""
        sources = []
        for s in m.sources:
            table = self.tables.get(s.identifiant)
            sources.append({
                "identifiant": s.identifiant, "nom": Path(s.chemin).name, "chemin": str(s.chemin),
                "etat": self.etat_source(s.identifiant),
                "erreur": s.identifiant in self.erreurs,
                "separateur": s.separateur or "", "decimale": s.decimale or "",
                "feuille": s.feuille or "",
                "feuilles": list(table.feuilles) if table is not None else [],
                "xlsx": Path(s.chemin).suffix.lower() == ".xlsx",
            })
        courbes = []
        for c in m.courbes:
            graphe = m.graphe(c.graphe)
            courbes.append({
                "identifiant": c.identifiant, "visible": c.visible,
                "libelle": c.libelle or hub_courbes.resume_definition(c, m),
                "definition": hub_courbes.resume_definition(c, m),
                "traitement": hub_courbes.resume_traitement(c),
                "graphe": graphe.nom_affiche if graphe else c.graphe,
                "autre_graphe": c.graphe != actif, "axe": c.axe,
                "couleur": c.couleur,
            })
        return {
            "titre": (self.chemin_modele.name if self.chemin_modele else tr("Nouveau tracé"))
                     + (" *" if self.modifie else ""),
            "chemin_modele": str(self.chemin_modele or ""),
            "dossier": dossier, "autonome": self.autonome, "modifie": self.modifie,
            "sources": sources, "courbes": courbes,
            "graphes": [{"value": g.identifiant, "title": g.nom_affiche} for g in m.graphes],
            "graphe_actif": actif,
            "graphes_nombre": len(m.graphes),
            "zoom": bool(self.zoom.get(actif)),
            "en_lecture": sorted(self.en_lecture),
            "nom_de_base": self.nom_de_base(),
        }
