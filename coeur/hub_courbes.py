# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.7 (2026-12-16 : messages, résumés et page « À propos » (texte_methodes,
          un bloc HTML par phrase) traduisibles par tr() ; « N° de ligne » et les
          noms de colonnes stockés restent en français) ; 1.6 (2026-12-16 : libellés des méthodes, grandeurs et fenêtres marqués pour la traduction) ;
          1.5 (2026-12-14 : rangé dans coeur/, imports « from coeur import … ») ; avant : 1.4
================================================================================

ROLE DU MODULE
--------------
Logique de l'assistant de courbes, sans aucune interface :

  1. LIRE des tableaux de valeurs (.csv, .xlsx) en détectant leur forme
     (encodage, séparateur, virgule décimale, ligne d'en-tête) ;
  2. décrire un TRACE sous forme de « modèle » : quelles sources, quelles
     colonnes de chaque source en X et en Y, quels filtres, quelle mise en
     forme ;
  3. CALCULER les séries à tracer : dérivée ou intégrale, filtre CFC,
     moyenne glissante, remise à zéro, valeur absolue, facteurs d'échelle et
     décalages ; opérations ENTRE courbes (+, −, ×, ÷) et courbes croisées
     (Y d'une courbe en fonction du Y d'une autre) ; spectre (FFT) d'une
     courbe, en amplitude ou en densité spectrale de puissance ;
  4. produire les TEXTES et OCTETS à enregistrer : modèle, export autonome
     (modèle + données figées), CSV des courbes tracées.

Le modèle ne contient que des références aux fichiers. Rouvert après un
recalcul, il relit les sources du moment : le tracé suit le calcul sans rien
refaire. L'export autonome, lui, embarque les données et ne dépend plus
d'aucun fichier, pour la traçabilité.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_core.py          ErreurSimulHub (seul import de SimulHub)
          |
    hub_courbes.py       CE MODULE : lit, calcule, sérialise. N'écrit rien.
          |
    hub_actions.py       écrit les octets produits ici (A2, A9)
          |
    hub_gui_courbes.py   fenêtre de l'assistant, tracé matplotlib

Ce module n'est PAS dans hub_core : le cœur porte le modèle des études et ne
lit jamais le contenu des fichiers (I3). Ici, on ne fait que ça.

FORMAT DES FICHIERS MODELE
--------------------------
JSON, extension « .courbes.json » (EXTENSION_MODELE). Clés de tête :
    format          toujours FORMAT_MODELE ; sert de signature (T8, A9)
    version_format  entier ; un fichier plus récent que ce module est refusé
    graphes         (format 5) liste de graphes, chacun avec : id, nom,
                    titre, axe_x, axes_y, grille, legende, position_legende,
                    aligner_zeros, export. Les formats 1 à 4 portaient ces
                    clés à la racine : elles sont lues comme le graphe « g1 ».
    graphe_actif    (format 5) graphe affiché à l'ouverture.
    axes_y          (format 3) liste de {id, libelle, minimum, maximum, log,
                    cote} ; « y1 » toujours présent. Les formats 1 et 2
                    avaient un seul « axe_y », lu comme l'axe y1.
    sources         liste de {id, chemin, feuille, separateur, decimale}
    courbes         liste de {id, nature, libelle, visible, couleur, style,
                    epaisseur, puis selon la nature :
                      « colonnes »  : source, x:{nom, indice}, y:{nom, indice}
                      « operation » : a, operateur (+ - * /), b
                      « croisee »   : a (donne X), b (donne Y)
                    et le traitement : operation (aucune, derivee, integrale),
                    methode_derivee, cfc, temps_en_s, moyenne_glissante,
                    remise_a_zero, valeur_absolue, facteur_x, decalage_x,
                    facteur_y, decalage_y}
    Chaque courbe porte aussi « axe » (format 3) : l'identifiant de l'axe Y
    sur lequel elle est tracée, et « graphe » (format 5) : le graphe où elle
    apparaît. Une courbe de nature « spectre » (format 5) porte « a » (la
    courbe analysée) et fft_grandeur, fft_fenetre, fft_debut, fft_fin,
    fft_retrait_moyenne.
    Format 4 (version 1.3) : chaque axe Y porte « grille » (alignee,
    pointilles, aucune) et le modèle « aligner_zeros ». Un modèle plus ancien
    s'ouvre avec l'alignement activé.
    Format 3 depuis la version 1.2 du module, format 2 depuis la 1.1. Un fichier au format 1 (sans
    identifiant de courbe ni nature) se lit toujours : ses courbes deviennent
    c1, c2… de nature « colonnes », sans opération.
    donnees         ABSENT d'un modèle ordinaire. Présent dans un export
                    autonome : {id_source: {origine, colonnes:[{nom, valeurs}]}}

INVARIANTS METIER
-----------------
  T1  Aucun import Qt, aucun processus lancé, AUCUNE écriture disque. Le
      module lit des fichiers et rend des textes ou des octets ; c'est
      hub_actions qui les écrit.
  T2  Le lecteur n'interprète JAMAIS le sens d'une colonne. Aucun nom n'est
      reconnu (pas de « time » privilégié) : c'est l'utilisateur qui choisit,
      pour chaque courbe, la colonne X et la colonne Y.
  T3  Toute détection automatique (encodage, séparateur, décimale, ligne
      d'en-tête) est RAPPORTEE dans la Table et peut être IMPOSEE par
      l'appelant. Une détection incertaine produit un avertissement. Une ligne
      écartée ou une cellule illisible est comptée et signalée, jamais
      ignorée en silence.
  T4  Une colonne est retrouvée par son NOM et sa POSITION :
        - même nom à la même position : retenue ;
        - nom présent une seule fois, ailleurs : retenue, avec avertissement ;
        - sinon : erreur.
      Jamais de repli sur la position seule. Après un recalcul qui réordonne
      les sorties, tracer une autre grandeur sous l'ancien libellé serait le
      pire des cas : faux, et lisible comme juste.
  T5  Les données lues ne sont jamais modifiées : un calcul produit une
      nouvelle série. Ordre FIXE du traitement d'une courbe (choix de Louis,
      2026-11-18) :
        1. points incomplets écartés ;
        2. opération : dérivée OU intégrale par rapport à X (ou aucune) ;
        3. filtre CFC (temps converti en secondes), puis moyenne glissante ;
        4. remise à zéro (soustraire la première valeur), puis valeur absolue ;
        5. facteurs et décalages, EN DERNIER.
      Dériver après un facteur sur X (ms → s) fausserait le résultat d'un
      facteur 1000 sans aucun message : c'est pour l'empêcher que l'ordre
      n'est pas réglable. Filtrer APRES la dérivée est voulu : on filtre la
      force obtenue, pas l'impulsion dont elle vient.
  T6  Le filtre CFC exige un pas de temps constant. Un pas irrégulier (écart
      supérieur à TOLERANCE_PAS) entraîne un rééchantillonnage linéaire,
      SIGNALE. Un temps non strictement croissant, ou une fréquence
      d'échantillonnage inférieure à la limite mathématique du filtre
      (4,155 × CFC), est refusé.
  T7  Les chemins des sources sont écrits RELATIFS au dossier du modèle quand
      c'est possible : un modèle rangé dans une étude suit l'étude copiée
      ailleurs, ou sur un disque qui a changé de lettre.
  T8  Un modèle porte `format` et `version_format`. Format absent ou inconnu,
      version plus récente : refus avec message. Cette signature est aussi
      celle que vérifie hub_actions avant d'accepter une réécriture (A9).
  T9  L'export autonome contient, pour chaque source utilisée : les colonnes
      utilisées, BRUTES (avant filtre et facteurs), le chemin d'origine, la
      taille, la date de modification et l'empreinte SHA-256 du fichier lu.
      Il se rouvre sans aucun fichier source.
  T10 (VERSION 1.1) Une courbe calculée (« operation », « croisee ») combine
      les séries de ses courbes A et B TELLES QU'ELLES SONT TRACEES, après
      leur propre traitement : on combine ce qu'on voit. B est interpolée
      linéairement sur les X de A ; les points de A hors de l'étendue de B
      sont écartés, et c'est dit. B doit avoir des X strictement croissants.
      Une division par zéro écarte le point, et c'est dit. Si A et B n'ont
      pas les mêmes facteur et décalage sur X, un avertissement le signale :
      leurs X ne sont peut-être pas dans la même unité.
      Les références circulaires (A dépend de B qui dépend de A) sont
      refusées avec un message. Une courbe masquée reste calculée si une
      courbe visible en dépend.
  T12 (VERSION 1.2) Plusieurs axes Y. L'axe « y1 » existe toujours et ne se
      retire pas ; MAX_AXES_Y axes au plus. Chaque courbe désigne un axe
      existant ; retirer un axe ramène ses courbes sur y1. L'axe est une
      affaire d'AFFICHAGE : il ne change ni le calcul d'une courbe ni les
      combinaisons (T10), qui portent sur les valeurs, pas sur leur axe.
  T13 (VERSION 1.2) La position de la légende est l'une de POSITIONS_LEGENDE
      (dans le cadre, ou à l'extérieur : dessous, à droite, à gauche). Une
      position inconnue dans un modèle est refusée à la lecture.
  T14 (VERSION 1.3) Grille des axes Y supplémentaires, réglable PAR AXE :
        « alignee »   bornes choisies pour que ses graduations tombent sur les
                      lignes de grille de y1, avec un pas rond (1, 2, 2,5, 5
                      × 10^n) : une seule grille, juste pour tous les axes ;
        « pointilles » sa propre grille, en pointillés fins ;
        « aucune ».
      L'alignement n'est jamais forcé là où il fausserait quelque chose : un
      axe aux bornes fixées par l'utilisateur, un axe en échelle log, ou un
      y1 en échelle log ne peuvent pas être alignés ; ils passent en
      pointillés et un message le dit. Le zéro n'est aligné que si les
      données de l'axe contiennent 0 et que y1 montre son zéro : sinon,
      aligner le zéro écraserait la courbe dans une petite bande.
  T15 (VERSION 1.4) Plusieurs GRAPHES par modèle (choix de Louis,
      2026-11-20). Sources et courbes sont COMMUNES au modèle ; la mise en
      forme (titre, axes, grille, légende, export) appartient à chaque graphe.
      Chaque courbe apparaît dans UN graphe (champ « graphe ») et désigne un
      axe Y de CE graphe. Une courbe calculée peut viser une courbe de
      n'importe quel graphe : les références (T10) ignorent les graphes. Il
      reste toujours au moins un graphe ; retirer un graphe ne supprime
      aucune courbe : ses courbes passent, masquées, dans le premier graphe
      restant (rien ne se perd, et une courbe dont une autre dépend survit).
      Les propriétés titre, axe_x, axes_y… du Modele désignent celles du
      graphe ACTIF : le code écrit pour un seul graphe reste juste.
  T16 (VERSION 1.4) Spectre (nature « spectre ») de la courbe A TELLE
      QU'ELLE EST TRACEE (comme T10). Etapes FIXES : plage de X retenue
      (début, fin) ; pas de temps rendu constant par rééchantillonnage
      linéaire, SIGNALE, si l'écart dépasse TOLERANCE_PAS (même règle que
      T6) ; retrait de la moyenne (option) ; fenêtre de pondération
      PERIODIQUE ; FFT réelle. X en hertz : le X de A est converti en
      secondes par temps_en_s. Grandeurs, unilatérales :
        « amplitude » : 2·|X(f)| / Σw  (|X(0)| / Σw à 0 Hz et à Nyquist) ;
                        une sinusoïde d'amplitude A centrée sur une raie
                        donne A, quelle que soit la fenêtre.
        « dsp »       : 2·|X(f)|² / (fe·Σw²), en unité²/Hz ; la somme des
                        raies × Δf redonne la variance du signal (Parseval).
      La résolution Δf = 1 / (N·Δt) est toujours ECRITE dans les messages :
      un signal court ne peut pas montrer un détail fin en fréquence. Le
      traitement propre d'une courbe spectre refuse dérivée, intégrale et
      filtre CFC (ils supposent un X en temps) ; moyenne glissante, valeur
      absolue, facteurs et décalages restent possibles. Combiner (T10) un
      spectre et une courbe en temps est refusé : leurs X n'ont rien de
      commun. Un graphe qui mélange les deux produit un message.
  T11 (VERSION 1.1) La méthode de dérivée est enregistrée DANS chaque courbe.
      La préférence de l'assistant ne fournit que la valeur proposée à la
      création : changer la préférence ne modifie jamais un tracé existant,
      et un modèle rouvert sur un autre poste donne la même courbe.

CONVENTIONS
-----------
  - Code, commentaires et messages en français.
  - ErreurCourbes dérive de ErreurSimulHub : l'interface n'attrape qu'un type.
  - Les valeurs absentes ou illisibles sont des NaN dans les tableaux numpy.
  - INDICE_LIGNE (-1) désigne la pseudo-colonne « numéro de ligne ».
================================================================================
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

from coeur.hub_core import ErreurSimulHub
from coeur.hub_langue import marquer, tr

__version__ = "1.7"

# --- Format des modèles (T8) ---------------------------------------------------
FORMAT_MODELE = "simulhub-courbes"
VERSION_FORMAT = 5
EXTENSION_MODELE = ".courbes.json"

# --- Natures de courbe et traitements (T5, T10, T11) ---------------------------
NATURE_COLONNES = "colonnes"      # deux colonnes d'une source
NATURE_OPERATION = "operation"    # A (opérateur) B
NATURE_CROISEE = "croisee"        # Y de B en fonction du Y de A
NATURE_SPECTRE = "spectre"        # FFT de la courbe A (VERSION 1.4, T16)
NATURES = (NATURE_COLONNES, NATURE_OPERATION, NATURE_CROISEE, NATURE_SPECTRE)

# --- Spectre (T16) -----------------------------------------------------------------
GRANDEUR_AMPLITUDE = "amplitude"
GRANDEUR_DSP = "dsp"
GRANDEURS_FFT = (GRANDEUR_AMPLITUDE, GRANDEUR_DSP)
# Libellés marqués pour la traduction (marquer() ne change rien) : traduits
# par tr() là où ils sont affichés (appli web : hub_service_courbes._items).
LIBELLES_GRANDEURS = {GRANDEUR_AMPLITUDE: marquer("amplitude"),
                      GRANDEUR_DSP: marquer("densité spectrale de puissance (unité²/Hz)")}
FENETRES_FFT = ("rectangulaire", "hann", "hamming", "flattop")
LIBELLES_FENETRES = {"rectangulaire": marquer("rectangulaire (aucune)"), "hann": "Hann",
                     "hamming": "Hamming", "flattop": "flat top"}
# Nombre minimal de points retenus pour un spectre : en dessous, il n'y a
# que deux ou trois raies et le résultat ne dit rien.
POINTS_MIN_SPECTRE = 8

# --- Graphes (T15) -----------------------------------------------------------------
GRAPHE_PRINCIPAL = "g1"


OPERATION_AUCUNE = "aucune"
OPERATION_DERIVEE = "derivee"
OPERATION_INTEGRALE = "integrale"
OPERATIONS = (OPERATION_AUCUNE, OPERATION_DERIVEE, OPERATION_INTEGRALE)

# Même liste que hub_reglages.METHODES_DERIVEE (vérifié par un test).
METHODES_DERIVEE = ("milieux", "centrees")
LIBELLES_METHODES = {"milieux": marquer("points milieux"),
                     "centrees": marquer("différences centrées")}

OPERATEURS = ("+", "-", "*", "/")

# --- Axes Y et légende (T12, T13) ------------------------------------------------
AXE_PRINCIPAL = "y1"
MAX_AXES_Y = 4
COTES = ("gauche", "droite")
# Positions DANS le cadre : codes de matplotlib (paramètre loc de legend).
POSITIONS_INTERIEURES = ("best", "upper right", "upper left", "lower right",
                         "lower left", "center right", "center left",
                         "upper center", "lower center")
# Positions HORS du cadre : placées par l'interface sur la figure, avec une
# mise en page qui leur réserve la place.
POSITIONS_EXTERIEURES = ("dehors_dessous", "dehors_droite", "dehors_gauche")
POSITIONS_LEGENDE = POSITIONS_INTERIEURES + POSITIONS_EXTERIEURES
GRILLE_ALIGNEE = "alignee"
GRILLE_POINTILLES = "pointilles"
GRILLE_AUCUNE = "aucune"
GRILLES_AXE = (GRILLE_ALIGNEE, GRILLE_POINTILLES, GRILLE_AUCUNE)
# Pas « ronds » proposés pour un axe aligné, dans chaque décade.
MANTISSES_PAS = (1.0, 2.0, 2.5, 5.0)
SYMBOLES_OPERATEURS = {"+": "+", "-": "−", "*": "×", "/": "÷"}

# Extensions acceptées comme sources. Le .xls (format binaire Excel 97) n'est
# volontairement pas pris en charge : il demanderait une autre bibliothèque
# (xlrd) pour un besoin non exprimé.
EXTENSIONS_SOURCES = (".csv", ".xlsx")

# Pseudo-colonne « numéro de ligne » : utile pour une source à une seule
# colonne, ou pour voir un signal sans sa base de temps.
INDICE_LIGNE = -1
# Nom STOCKÉ dans les modèles (RefColonne) : jamais traduit à l'écriture,
# seulement à l'affichage, par tr(NOM_LIGNE) (nom_colonne et les listes).
NOM_LIGNE = marquer("N° de ligne")

# Séparateurs reconnus, dans l'ordre de PREFERENCE en cas d'égalité de score.
# « » (espace) signifie : une suite quelconque de blancs, comme dans les
# fichiers à colonnes alignées.
SEPARATEURS = (";", "\t", ",", " ")
LIBELLES_SEPARATEURS = {";": "« ; »", "\t": marquer("tabulation"), ",": "« , »",
                        " ": marquer("espaces")}

# Ecart relatif admis entre le plus petit et le plus grand pas de temps avant
# rééchantillonnage (T6). 1 % couvre l'arrondi d'un temps imprimé avec quatre
# ou cinq chiffres significatifs, sans laisser passer un pas réellement variable.
TOLERANCE_PAS = 0.01

# Classes CFC courantes (SAE J211 / ISO 6487). Proposées par l'interface ;
# toute valeur positive reste acceptée.
CFC_COURANTES = (60, 180, 600, 1000)

# Rapport entre la fréquence à −3 dB du filtre CFC complet (deux passes) et
# la classe CFC. Une passe est un Butterworth à 2 pôles de coupure
# fc = 2,0775 × CFC : |H|² = 1 / (1 + (f/fc)⁴). Deux passes élèvent ce gain au
# carré ; −3 dB (gain ½ en puissance) donne (f/fc)⁴ = √2 − 1. D'où
# f(−3 dB) = 2,0775 × (√2 − 1)^¼ × CFC ≈ 1,667 × CFC : CFC 600 → 1000 Hz,
# valeurs de la norme SAE J211 (testé sur la réponse réelle du filtre discret).
FACTEUR_COUPURE_CFC = 2.0775 * (math.sqrt(2.0) - 1.0) ** 0.25

# Nombre de lignes regardées pour détecter la forme d'un CSV. Les lignes de
# FIN de fichier sont prises : l'en-tête et un éventuel préambule sont au
# début, les données sont partout ailleurs.
LIGNES_ECHANTILLON = 300


class ErreurCourbes(ErreurSimulHub):
    """Lecture, calcul ou format de modèle impossible. Le message est lisible."""


def nom_affiche(nom: str) -> str:
    """Nom de colonne compacté pour l'affichage : blancs multiples réduits à un.

    Les en-têtes de th_to_csv complètent leurs champs par des dizaines
    d'espaces (« Reaction mur (noeud principal RBODY)     52630   …   REACX »).
    Le nom ENREGISTRE reste celui du fichier (T4) : ceci ne sert qu'à l'écran.
    """
    return " ".join(str(nom).split())


# =============================================================================
# Petites fonctions utilitaires
# =============================================================================

def est_source_lisible(chemin: Path) -> bool:
    """Vrai si l'extension du fichier fait de lui une source possible.

    Sert à l'interface de SimulHub pour proposer « Tracer » dans un menu
    contextuel, sans qu'elle ait à connaître les formats (G1).
    """
    return Path(chemin).suffix.lower() in EXTENSIONS_SOURCES


def est_nom_de_modele(chemin: Path) -> bool:
    """Vrai si le NOM du fichier est celui d'un modèle de tracé.

    Le nom suffit pour proposer d'ouvrir le fichier. Il ne suffit JAMAIS pour
    accepter de le réécrire : c'est le contenu qui décide (est_texte_modele).
    """
    return Path(chemin).name.lower().endswith(EXTENSION_MODELE)


def est_texte_modele(texte: str) -> bool:
    """Vrai si le texte est un objet JSON portant la signature des modèles (T8)."""
    try:
        objet = json.loads(texte)
    except (ValueError, TypeError):
        return False
    return isinstance(objet, dict) and objet.get("format") == FORMAT_MODELE


def _nombre(texte, decimale: str) -> float | None:
    """Convertit une cellule de texte en nombre, ou None si ce n'en est pas un.

    Accepte la notation exponentielle Fortran (« 1.5D+03 »), qu'on rencontre
    dans des sorties de solveurs. Avec la virgule décimale, les espaces (dont
    l'espace insécable) sont retirés : Excel en français les insère comme
    séparateur de milliers.
    """
    if texte is None:
        return None
    propre = str(texte).strip().strip('"').strip("'").strip()
    if not propre:
        return None
    if decimale == ",":
        propre = propre.replace(" ", "").replace(" ", "").replace(",", ".")
    propre = propre.replace("D", "E").replace("d", "e")
    try:
        return float(propre)
    except ValueError:
        return None


def empreinte_fichier(chemin: Path) -> dict:
    """Taille, date de modification et SHA-256 d'un fichier (T9).

    Lu par blocs : un CSV de moteur peut peser des centaines de mégaoctets.
    """
    chemin = Path(chemin)
    calcul = hashlib.sha256()
    try:
        with open(chemin, "rb") as flux:
            for bloc in iter(lambda: flux.read(1 << 20), b""):
                calcul.update(bloc)
        info = chemin.stat()
    except OSError as erreur:
        raise ErreurCourbes(tr("Lecture impossible : {chemin} ({erreur})").format(chemin=chemin, erreur=erreur)) from erreur
    return {
        "taille": info.st_size,
        "date_modification": datetime.fromtimestamp(info.st_mtime).isoformat(
            timespec="seconds"),
        "sha256": calcul.hexdigest(),
    }


# =============================================================================
# Table : le contenu lu d'une source
# =============================================================================

@dataclass
class Table:
    """Valeurs lues dans une source, et tout ce que la lecture a décidé (T3).

    `valeurs` a une ligne par ligne de données et une colonne par colonne du
    fichier. Les cellules absentes ou illisibles valent NaN.
    """

    chemin: Path
    colonnes: list[str]
    valeurs: np.ndarray
    feuille: str | None = None          # xlsx : feuille lue
    feuilles: list[str] = field(default_factory=list)  # xlsx : toutes les feuilles
    encodage: str = ""
    separateur: str | None = None       # None pour un xlsx ou une colonne unique
    decimale: str = "."
    ligne_entete: int | None = None     # numéro de ligne (à partir de 1), ou None
    premiere_ligne_donnees: int = 1
    lignes_ignorees: int = 0
    cellules_illisibles: int = 0
    avertissements: list[str] = field(default_factory=list)
    # Données venant d'un export autonome et non du disque (T9).
    integree: bool = False

    @property
    def nombre_lignes(self) -> int:
        return int(self.valeurs.shape[0])

    def description(self) -> str:
        """Résumé d'une ligne, affiché à côté de la source dans l'assistant."""
        morceaux = [tr("{nombre_lignes} lignes").format(nombre_lignes=self.nombre_lignes), tr("{n} colonnes").format(n=len(self.colonnes))]
        if self.feuille:
            morceaux.append(tr("feuille « {feuille} »").format(feuille=self.feuille))
        if self.separateur is not None:
            morceaux.append(tr("séparateur {separateur}").format(
                separateur=tr(LIBELLES_SEPARATEURS[self.separateur])))  # LG8-ok
        if not self.integree:
            morceaux.append(tr("décimale « {decimale} »").format(decimale=self.decimale))
        if self.ligne_entete is None and not self.integree:
            morceaux.append(tr("sans en-tête"))
        if self.lignes_ignorees:
            morceaux.append(tr("{lignes_ignorees} ligne(s) écartée(s)").format(lignes_ignorees=self.lignes_ignorees))
        if self.cellules_illisibles:
            morceaux.append(tr("{cellules_illisibles} cellule(s) illisible(s)").format(cellules_illisibles=self.cellules_illisibles))
        return ", ".join(morceaux)


def _noms_de_colonnes(entete: list | None, nombre: int) -> list[str]:
    """Noms des colonnes : ceux de l'en-tête, sinon « Colonne k ».

    Les noms vides sont remplacés un par un. Les doublons sont CONSERVES tels
    quels : les renommer ferait mentir l'affichage, et T4 sait traiter un nom
    ambigu grâce à la position.
    """
    noms = []
    for rang in range(nombre):
        brut = entete[rang] if entete is not None and rang < len(entete) else None
        texte = "" if brut is None else str(brut).strip().strip('"').strip()
        noms.append(texte or f"Colonne {rang + 1}")
    return noms


def _est_ligne_de_donnees(cellules: list, decimale: str, nombre: int | None) -> bool:
    """Une ligne de données : la bonne largeur, et au moins une moitié de nombres."""
    remplies = [c for c in cellules if c is not None and str(c).strip() != ""]
    if not remplies:
        return False
    if nombre is not None and len(cellules) != nombre:
        return False
    numeriques = sum(1 for c in remplies if _nombre_cellule(c, decimale) is not None)
    return numeriques >= max(1, math.ceil(len(remplies) / 2))


def _nombre_cellule(cellule, decimale: str) -> float | None:
    """Nombre d'une cellule, qu'elle vienne d'un CSV (texte) ou d'Excel (valeur).

    Un booléen Excel n'est pas un nombre ici : True deviendrait 1.0 sans que
    personne ne l'ait voulu. Une date non plus (voir _lire_xlsx).
    """
    if isinstance(cellule, bool):
        return None
    if isinstance(cellule, (int, float)):
        return float(cellule)
    if isinstance(cellule, str):
        return _nombre(cellule, decimale)
    return None


def _construire_table(chemin: Path, lignes: list[tuple[int, list]], decimale: str,
                      largeur: int | None) -> dict:
    """Partie commune au CSV et au xlsx : début des données, en-tête, valeurs.

    Args:
        lignes  : (numéro de ligne dans le fichier, cellules), lignes vides
                  déjà retirées.
        largeur : nombre de colonnes imposé (CSV), ou None (xlsx, où les
                  lignes courtes sont complétées).

    Returns:
        Les champs de la Table, sauf ceux propres au format.
    """
    # --- première ligne de données ----------------------------------------
    # Deux lignes de données consécutives sont exigées : une ligne de titre
    # isolée qui contiendrait des chiffres (« Essai 3 ») ne doit pas être
    # prise pour le début des valeurs.
    debut = None
    for rang, (_, cellules) in enumerate(lignes):
        if not _est_ligne_de_donnees(cellules, decimale, largeur):
            continue
        suivante = lignes[rang + 1][1] if rang + 1 < len(lignes) else None
        if suivante is None or _est_ligne_de_donnees(suivante, decimale, largeur):
            debut = rang
            break
    if debut is None:
        raise ErreurCourbes(tr("Aucune ligne de valeurs numériques trouvée dans {fichier}.").format(fichier=chemin.name))

    donnees = lignes[debut:]
    if largeur is None:
        largeur = max(len(c) for _, c in donnees if _est_ligne_de_donnees(c, decimale, None))

    # --- en-tête : la ligne non vide juste au-dessus, si elle a des textes ----
    entete = None
    ligne_entete = None
    if debut > 0:
        numero, cellules = lignes[debut - 1]
        candidates = list(cellules)
        # Un « # » isolé en tête (« # temps force ») ou collé au premier nom
        # (« #temps;force ») est un marqueur de commentaire, pas un nom.
        if candidates and str(candidates[0]).strip() == "#":
            candidates = candidates[1:]
        elif candidates and str(candidates[0]).strip().startswith("#"):
            candidates[0] = str(candidates[0]).strip()[1:]
        textes = [c for c in candidates if c is not None and str(c).strip()
                  and _nombre_cellule(c, decimale) is None]
        if textes and len(candidates) <= largeur:
            entete = candidates
            ligne_entete = numero

    # --- valeurs ---------------------------------------------------------------
    valeurs = []
    ignorees = 0
    illisibles = 0
    for _, cellules in donnees:
        if not _est_ligne_de_donnees(cellules, decimale, None):
            ignorees += 1           # texte en fin de fichier, ligne de séparation…
            continue
        if len(cellules) > largeur or (len(cellules) < largeur and lignes_au_format_csv(chemin)):
            ignorees += 1           # CSV : une ligne d'une autre largeur est suspecte
            continue
        rangee = []
        for rang in range(largeur):
            cellule = cellules[rang] if rang < len(cellules) else None
            nombre = _nombre_cellule(cellule, decimale)
            if nombre is None:
                if cellule is not None and str(cellule).strip() != "":
                    illisibles += 1
                nombre = math.nan
            rangee.append(nombre)
        valeurs.append(rangee)

    tableau = np.array(valeurs, dtype=float).reshape(len(valeurs), largeur)
    colonnes = _noms_de_colonnes(entete, largeur)
    avertissements: list[str] = []

    # Colonne finale entièrement vide et sans nom : c'est un séparateur placé
    # en fin de ligne (« 1;2; »). On la retire, en le disant (T3).
    if (largeur > 1 and np.all(np.isnan(tableau[:, -1]))
            and colonnes[-1] == f"Colonne {largeur}"):
        tableau = tableau[:, :-1]
        colonnes = colonnes[:-1]
        avertissements.append(tr("Dernière colonne vide retirée (séparateur en fin de ligne)."))

    if ignorees:
        avertissements.append(
            tr("{ignorees} ligne(s) écartée(s) : largeur différente ou aucun nombre.").format(ignorees=ignorees)
        )
    if illisibles:
        avertissements.append(
            tr("{illisibles} cellule(s) non numériques remplacées par des vides.").format(illisibles=illisibles)
        )
    return {
        "colonnes": colonnes,
        "valeurs": tableau,
        "ligne_entete": ligne_entete,
        "premiere_ligne_donnees": donnees[0][0],
        "lignes_ignorees": ignorees,
        "cellules_illisibles": illisibles,
        "avertissements": avertissements,
    }


def lignes_au_format_csv(chemin: Path) -> bool:
    """Vrai pour un CSV : la largeur des lignes y est fixe, pas dans un xlsx."""
    return Path(chemin).suffix.lower() != ".xlsx"


# =============================================================================
# Lecture d'un CSV
# =============================================================================

def _decoder(octets: bytes) -> tuple[str, str]:
    """Texte et nom de l'encodage. UTF-8 d'abord, Windows-1252 en repli.

    UTF-8 en STRICT : un fichier Windows-1252 avec accents échoue alors
    franchement, au lieu d'être lu avec des caractères de remplacement.
    """
    try:
        return octets.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        return octets.decode("cp1252", errors="replace"), "windows-1252"


def _decouper(lignes: list[str], separateur: str | None) -> list[list[str]]:
    """Découpe des lignes en cellules. `None` = une seule colonne."""
    if separateur is None:
        return [[ligne] for ligne in lignes]
    if separateur == " ":
        return [ligne.split() for ligne in lignes]
    # csv.reader et non split() : un nom de colonne entre guillemets peut
    # contenir le séparateur (« "Force; mur" »).
    return [list(cellules) for cellules in csv.reader(lignes, delimiter=separateur)]


def _score(lignes: list[str], separateur: str | None, decimale: str) -> float:
    """Qualité d'un découpage : régularité de la largeur × part de nombres."""
    decoupees = _decouper(lignes, separateur)
    if not decoupees:
        return 0.0
    largeurs = Counter(len(c) for c in decoupees)
    largeur, effectif = largeurs.most_common(1)[0]
    if separateur is not None and largeur < 2:
        return 0.0
    cellules = [c for cellules in decoupees if len(cellules) == largeur for c in cellules]
    remplies = [c for c in cellules if c.strip()]
    if not remplies:
        return 0.0
    numeriques = sum(1 for c in remplies if _nombre(c, decimale) is not None)
    return (effectif / len(decoupees)) * (numeriques / len(remplies))


def _detecter_forme(lignes: list[str], separateur: str | None,
                    decimale: str | None) -> tuple[str | None, str, list[str]]:
    """Choisit séparateur et décimale, sauf ceux imposés par l'appelant (T3).

    Returns:
        (séparateur, décimale, avertissements). Séparateur None = une seule
        colonne.
    """
    echantillon = lignes[-LIGNES_ECHANTILLON:]
    candidats = []
    seps = (separateur,) if separateur is not None else SEPARATEURS
    for sep in seps:
        # Avec la virgule comme séparateur, la décimale ne peut être que le point.
        decs = (decimale,) if decimale is not None else (
            (".",) if sep == "," else (".", ","))
        for dec in decs:
            if sep == "," and dec == ",":
                continue
            candidats.append((_score(echantillon, sep, dec), sep, dec))
    if separateur is None:
        for dec in ((decimale,) if decimale is not None else (".", ",")):
            # Colonne unique : pénalisée d'un cheveu, pour qu'un vrai tableau
            # l'emporte toujours à score égal.
            candidats.append((_score(echantillon, None, dec) - 1e-6, None, dec))

    # Tri stable : à score égal, l'ordre de SEPARATEURS et le point décimal
    # l'emportent, ce qui est le cas le plus courant.
    candidats.sort(key=lambda c: -c[0])
    meilleur = candidats[0]
    avertissements = []
    if meilleur[0] <= 0.5:
        avertissements.append(
            tr("Forme du fichier difficile à reconnaître : vérifiez le séparateur "
               "et la décimale.")
        )
    for autre in candidats[1:]:
        if meilleur[0] - autre[0] > 0.02:
            break
        if autre[1] != meilleur[1]:
            avertissements.append(
                tr("Séparateur incertain entre {premier} et {second} : vérifiez le choix.").format(
                    premier=tr(LIBELLES_SEPARATEURS.get(meilleur[1], marquer("aucun"))),  # LG8-ok
                    second=tr(LIBELLES_SEPARATEURS.get(autre[1], marquer("aucun"))))  # LG8-ok
            )
            break
    return meilleur[1], meilleur[2], avertissements


def _lire_csv(chemin: Path, separateur: str | None, decimale: str | None) -> Table:
    """Lit un CSV ou un fichier texte à colonnes (T2, T3)."""
    try:
        octets = chemin.read_bytes()
    except OSError as erreur:
        raise ErreurCourbes(tr("Lecture impossible : {chemin} ({erreur})").format(chemin=chemin, erreur=erreur)) from erreur
    texte, encodage = _decoder(octets)
    numerotees = [(numero, ligne) for numero, ligne in
                  enumerate(texte.splitlines(), start=1) if ligne.strip()]
    if not numerotees:
        raise ErreurCourbes(tr("Le fichier est vide : {fichier}").format(fichier=chemin.name))

    sep, dec, avertissements = _detecter_forme(
        [ligne for _, ligne in numerotees], separateur, decimale)
    decoupees = _decouper([ligne for _, ligne in numerotees], sep)
    largeurs = Counter(len(c) for c in decoupees[-LIGNES_ECHANTILLON:])
    largeur = largeurs.most_common(1)[0][0]

    lignes = list(zip((n for n, _ in numerotees), decoupees))
    champs = _construire_table(chemin, lignes, dec, largeur)
    champs["avertissements"] = avertissements + champs["avertissements"]
    if encodage != "utf-8":
        champs["avertissements"].append(
            tr("Fichier lu en {encodage} (il n'est pas en UTF-8).").format(encodage=encodage)
        )
    return Table(chemin=chemin, encodage=encodage, separateur=sep, decimale=dec,
                 **champs)


# =============================================================================
# Lecture d'un xlsx
# =============================================================================

def _lire_xlsx(chemin: Path, feuille: str | None, decimale: str | None) -> Table:
    """Lit une feuille d'un classeur .xlsx (valeurs calculées, pas formules).

    `data_only=True` : on lit la dernière valeur calculée par Excel. Un
    classeur produit par un programme et jamais ouvert dans Excel n'a pas de
    valeur en cache pour ses formules : elles ressortent vides, ce qui est
    signalé comme des cellules vides et non inventé.
    """
    try:
        import openpyxl  # import local : seul le xlsx en a besoin
    except ImportError as erreur:
        raise ErreurCourbes(
            tr("Lecture des .xlsx impossible : la bibliothèque openpyxl n'est pas "
               "installée (voir Installer_dependances.bat).")
        ) from erreur
    try:
        classeur = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
    except Exception as erreur:  # noqa: BLE001 — openpyxl lève des types variés
        raise ErreurCourbes(tr("Classeur illisible : {fichier} ({erreur})").format(fichier=chemin.name, erreur=erreur)) from erreur
    try:
        feuilles = list(classeur.sheetnames)
        if not feuilles:
            raise ErreurCourbes(tr("Le classeur ne contient aucune feuille : {fichier}").format(fichier=chemin.name))
        nom = feuille if feuille is not None else feuilles[0]
        if nom not in feuilles:
            raise ErreurCourbes(
                tr("Feuille « {nom} » absente de {fichier}. "
                   "Feuilles présentes : {liste}.").format(nom=nom, fichier=chemin.name, liste=', '.join(feuilles))
            )
        lignes = []
        dates = 0
        for numero, rangee in enumerate(classeur[nom].iter_rows(values_only=True), start=1):
            cellules = list(rangee)
            while cellules and (cellules[-1] is None or str(cellules[-1]).strip() == ""):
                cellules.pop()
            if not cellules:
                continue
            for rang, cellule in enumerate(cellules):
                if isinstance(cellule, datetime):
                    # Une date n'a pas d'unité numérique évidente : la convertir
                    # en jours Excel ou en secondes serait un choix caché.
                    dates += 1
                    cellules[rang] = None
            lignes.append((numero, cellules))
    finally:
        classeur.close()

    if not lignes:
        raise ErreurCourbes(tr("La feuille « {nom} » est vide.").format(nom=nom))
    # Dans un xlsx, les nombres sont le plus souvent de vrais nombres : la
    # décimale ne sert qu'aux nombres saisis comme texte. Point par défaut,
    # virgule si elle reconnaît davantage de cellules.
    if decimale is None:
        textes = [c for _, cel in lignes for c in cel if isinstance(c, str)]
        points = sum(1 for c in textes if _nombre(c, ".") is not None)
        virgules = sum(1 for c in textes if _nombre(c, ",") is not None)
        decimale = "," if virgules > points else "."
    champs = _construire_table(chemin, lignes, decimale, None)
    if dates:
        champs["avertissements"].append(
            tr("{dates} cellule(s) de date ou d'heure non converties (laissées vides).").format(dates=dates)
        )
    return Table(chemin=chemin, feuille=nom, feuilles=feuilles, encodage="xlsx",
                 separateur=None, decimale=decimale, **champs)


def lire_source(chemin: Path, feuille: str | None = None,
                separateur: str | None = None, decimale: str | None = None) -> Table:
    """Lit une source de courbes (.csv ou .xlsx).

    Fonction pure, sans état : c'est ce qui autorise l'interface à l'appeler
    dans un fil séparé (W3).

    Args:
        chemin     : fichier à lire.
        feuille    : xlsx seulement ; None = première feuille.
        separateur : impose le séparateur (« ; », « , », « \\t », « » pour des
                     blancs). None = détection (T3).
        decimale   : impose la décimale (« . » ou « , »). None = détection.

    Raises:
        ErreurCourbes : fichier absent, illisible, vide, sans valeurs, ou
            d'un format non pris en charge.
    """
    chemin = Path(chemin)
    if not chemin.is_file():
        raise ErreurCourbes(tr("Fichier introuvable : {chemin}").format(chemin=chemin))
    suffixe = chemin.suffix.lower()
    if suffixe == ".xlsx":
        return _lire_xlsx(chemin, feuille, decimale)
    if suffixe == ".xls":
        raise ErreurCourbes(
            tr("Le format .xls (Excel 97-2003) n'est pas pris en charge : "
               "enregistrez le classeur en .xlsx.")
        )
    # Tout le reste est lu comme du texte à colonnes : .csv, mais aussi un .txt
    # ou un .dat ouvert volontairement par l'utilisateur.
    return _lire_csv(chemin, separateur, decimale)


# =============================================================================
# Le modèle de tracé
# =============================================================================

@dataclass
class RefColonne:
    """Désignation d'une colonne par son nom ET sa position (T4)."""

    nom: str
    indice: int


@dataclass
class SourceModele:
    """Un fichier source et la façon de le lire."""

    identifiant: str
    chemin: Path
    feuille: str | None = None
    separateur: str | None = None
    decimale: str | None = None


def _ref_vide() -> RefColonne:
    return RefColonne("", 0)


@dataclass
class Courbe:
    """Une courbe : sa définition (d'où viennent X et Y) et son traitement.

    Les trois premiers champs restent positionnels, comme en version 1.0 :
    Courbe(source, x, y) décrit une courbe de nature « colonnes ».
    """

    source: str = ""                  # nature « colonnes » : identifiant de source
    x: RefColonne = field(default_factory=_ref_vide)
    y: RefColonne = field(default_factory=_ref_vide)
    libelle: str = ""
    visible: bool = True
    facteur_x: float = 1.0
    decalage_x: float = 0.0
    facteur_y: float = 1.0
    decalage_y: float = 0.0
    cfc: float | None = None
    # Facteur qui convertit la colonne X en SECONDES, pour le filtre CFC
    # seulement : 1e-3 pour un modèle en millisecondes. Sans effet sans filtre.
    temps_en_s: float = 1.0
    couleur: str = ""
    style: str = "-"
    epaisseur: float = 1.5
    # --- version 1.1 -----------------------------------------------------------
    identifiant: str = ""             # « c1 », « c2 »… attribué par le Modele
    nature: str = NATURE_COLONNES
    a: str = ""                       # natures « operation », « croisee », « spectre »
    b: str = ""
    operateur: str = "+"
    operation: str = OPERATION_AUCUNE
    methode_derivee: str = "milieux"  # enregistrée dans la courbe (T11)
    moyenne_glissante: int = 0        # nombre de points ; 0 ou 1 = aucune
    remise_a_zero: bool = False
    valeur_absolue: bool = False
    # --- version 1.2 -----------------------------------------------------------
    axe: str = AXE_PRINCIPAL          # axe Y d'affichage (T12)
    # --- version 1.4 -----------------------------------------------------------
    # Graphe où la courbe apparaît (T15). Vide = graphe actif au moment où
    # la courbe est ajoutée au modèle (Modele.ajouter_courbe le remplit).
    graphe: str = ""
    # Spectre (nature « spectre », T16). La plage est dans l'unité du X de la
    # courbe analysée, telle que tracée ; None = depuis le début / jusqu'à la fin.
    fft_grandeur: str = GRANDEUR_AMPLITUDE
    fft_fenetre: str = "hann"
    fft_debut: float | None = None
    fft_fin: float | None = None
    fft_retrait_moyenne: bool = True

    def references(self) -> tuple[str, ...]:
        """Identifiants des courbes dont celle-ci dépend directement."""
        if self.nature in (NATURE_OPERATION, NATURE_CROISEE):
            return tuple(i for i in (self.a, self.b) if i)
        if self.nature == NATURE_SPECTRE:
            return (self.a,) if self.a else ()
        return ()


@dataclass
class Axe:
    """Libellé, bornes (None = automatique) et échelle d'un axe."""

    libelle: str = ""
    minimum: float | None = None
    maximum: float | None = None
    log: bool = False


@dataclass
class AxeY(Axe):
    """Un axe Y : celui de l'axe, plus un identifiant et un côté (T12)."""

    identifiant: str = AXE_PRINCIPAL
    cote: str = "gauche"
    grille: str = GRILLE_ALIGNEE      # T14 ; sans effet sur y1


def _axes_y_par_defaut() -> list[AxeY]:
    return [AxeY()]


@dataclass
class ReglagesExport:
    """Taille de l'image exportée et forme du CSV exporté."""

    largeur_cm: float = 16.0
    hauteur_cm: float = 10.0
    dpi: int = 200
    csv_separateur: str = ";"
    csv_decimale: str = ","


@dataclass
class Graphe:
    """Un graphe du modèle : sa mise en forme et ses axes (T15).

    Les courbes ne sont PAS ici : elles sont communes au modèle et chacune
    désigne son graphe (Courbe.graphe). Un Graphe a les mêmes attributs de mise
    en forme que l'ancien Modele (titre, axe_x, axes_y, axe()…) : le tracé
    (hub_gui_courbes.dessiner) accepte indifféremment l'un ou l'autre.
    """

    identifiant: str = GRAPHE_PRINCIPAL
    nom: str = ""                     # vide : « Graphe 1 », « Graphe 2 »…
    titre: str = ""
    axe_x: Axe = field(default_factory=Axe)
    axes_y: list[AxeY] = field(default_factory=_axes_y_par_defaut)
    grille: bool = True
    legende: bool = True
    position_legende: str = "best"
    aligner_zeros: bool = True        # T14
    export: ReglagesExport = field(default_factory=ReglagesExport)

    @property
    def nom_affiche(self) -> str:
        """Nom montré dans les onglets et les messages."""
        if self.nom.strip():
            return self.nom.strip()
        chiffres = self.identifiant[1:] if self.identifiant.startswith("g") else self.identifiant
        return tr("Graphe {numero}").format(numero=chiffres)

    @property
    def axe_y(self) -> AxeY:
        """L'axe Y principal (y1)."""
        return self.axes_y[0]

    def axe(self, identifiant: str) -> AxeY | None:
        return next((a for a in self.axes_y if a.identifiant == identifiant), None)

    def ajouter_axe_y(self) -> AxeY:
        """Nouvel axe Y à droite, d'identifiant libre (y2, y3…).

        Raises:
            ErreurCourbes : déjà MAX_AXES_Y axes. Au-delà, les graduations
                décalées se chevauchent et le graphe devient illisible.
        """
        if len(self.axes_y) >= MAX_AXES_Y:
            raise ErreurCourbes(tr("{maximum} axes Y au plus.").format(maximum=MAX_AXES_Y))
        rang = 1
        pris = {a.identifiant for a in self.axes_y}
        while f"y{rang}" in pris:
            rang += 1
        axe = AxeY(identifiant=f"y{rang}", cote="droite")
        self.axes_y.append(axe)
        return axe


def _graphes_par_defaut() -> list[Graphe]:
    return [Graphe()]


def _delegue_au_graphe(nom: str) -> property:
    """Propriété du Modele qui lit et écrit l'attribut du graphe ACTIF (T15).

    Garde juste tout le code écrit quand un modèle n'avait qu'un graphe :
    modele.titre, modele.axes_y, modele.export… désignent le graphe affiché.
    """
    def lire(self):
        return getattr(self.graphe_actif, nom)

    def ecrire(self, valeur) -> None:
        setattr(self.graphe_actif, nom, valeur)

    return property(lire, ecrire, doc=f"« {nom} » du graphe actif (T15).")


@dataclass
class Modele:
    """Tout ce qu'il faut pour refaire les tracés à partir des fichiers sources.

    Sources et courbes sont communes ; chaque graphe porte sa mise en forme
    (T15). `actif` désigne le graphe affiché, auquel renvoient les propriétés
    de mise en forme (titre, axe_x, axes_y, grille, legende, position_legende,
    aligner_zeros, export) et les méthodes d'axes Y.
    """

    graphes: list[Graphe] = field(default_factory=_graphes_par_defaut)
    actif: str = GRAPHE_PRINCIPAL
    sources: list[SourceModele] = field(default_factory=list)
    courbes: list[Courbe] = field(default_factory=list)

    # Mise en forme du graphe actif (pas des champs : des propriétés, T15).
    titre = _delegue_au_graphe("titre")
    axe_x = _delegue_au_graphe("axe_x")
    axes_y = _delegue_au_graphe("axes_y")
    grille = _delegue_au_graphe("grille")
    legende = _delegue_au_graphe("legende")
    position_legende = _delegue_au_graphe("position_legende")
    aligner_zeros = _delegue_au_graphe("aligner_zeros")
    export = _delegue_au_graphe("export")

    def source(self, identifiant: str) -> SourceModele | None:
        return next((s for s in self.sources if s.identifiant == identifiant), None)

    # --- graphes (version 1.4, T15) --------------------------------------------

    def graphe(self, identifiant: str) -> Graphe | None:
        return next((g for g in self.graphes if g.identifiant == identifiant), None)

    @property
    def graphe_actif(self) -> Graphe:
        """Le graphe affiché. Un `actif` inconnu désigne le premier graphe."""
        if not self.graphes:
            self.graphes.append(Graphe())
        return self.graphe(self.actif) or self.graphes[0]

    def ajouter_graphe(self, nom: str = "") -> Graphe:
        """Nouveau graphe vide, d'identifiant libre (g2, g3…). Ne l'active pas."""
        pris = {g.identifiant for g in self.graphes}
        rang = 1
        while f"g{rang}" in pris:
            rang += 1
        graphe = Graphe(identifiant=f"g{rang}", nom=nom)
        self.graphes.append(graphe)
        return graphe

    def retirer_graphe(self, identifiant: str) -> int:
        """Retire un graphe. Rend le nombre de courbes déplacées.

        Ses courbes ne sont pas supprimées (T15) : elles passent, MASQUEES et
        sur l'axe y1, dans le premier graphe restant. Une courbe dont une
        autre dépend survit donc toujours ; l'utilisateur la retire lui-même
        s'il n'en veut plus.

        Raises:
            ErreurCourbes : dernier graphe, ou graphe inconnu.
        """
        if self.graphe(identifiant) is None:
            raise ErreurCourbes(tr("Graphe « {identifiant} » inconnu.").format(identifiant=identifiant))
        if len(self.graphes) == 1:
            raise ErreurCourbes(tr("Le modèle garde toujours au moins un graphe."))
        self.graphes = [g for g in self.graphes if g.identifiant != identifiant]
        refuge = self.graphes[0].identifiant
        deplacees = 0
        for courbe in self.courbes:
            if courbe.graphe == identifiant:
                courbe.graphe = refuge
                courbe.axe = AXE_PRINCIPAL
                courbe.visible = False
                deplacees += 1
        if self.actif == identifiant:
            self.actif = refuge
        return deplacees

    def courbes_du_graphe(self, identifiant: str) -> list[Courbe]:
        return [c for c in self.courbes if c.graphe == identifiant]

    def deplacer_vers_graphe(self, courbe: "Courbe", identifiant: str) -> None:
        """Met une courbe dans un autre graphe ; son axe y est gardé s'il existe.

        Raises:
            ErreurCourbes : graphe inconnu.
        """
        graphe = self.graphe(identifiant)
        if graphe is None:
            raise ErreurCourbes(tr("Graphe « {identifiant} » inconnu.").format(identifiant=identifiant))
        courbe.graphe = identifiant
        if graphe.axe(courbe.axe) is None:
            courbe.axe = AXE_PRINCIPAL

    # --- axes Y du graphe actif (version 1.2, T12) ---------------------------

    @property
    def axe_y(self) -> AxeY:
        """L'axe Y principal (y1) du graphe actif."""
        return self.graphe_actif.axe_y

    def axe(self, identifiant: str) -> AxeY | None:
        return self.graphe_actif.axe(identifiant)

    def ajouter_axe_y(self) -> AxeY:
        """Nouvel axe Y dans le graphe actif (voir Graphe.ajouter_axe_y)."""
        return self.graphe_actif.ajouter_axe_y()

    def retirer_axe_y(self, identifiant: str) -> int:
        """Retire un axe Y du graphe actif ; ses courbes reviennent sur y1.

        Rend le nombre de courbes déplacées. Seules les courbes du graphe
        actif sont concernées : « y2 » d'un autre graphe est un autre axe.

        Raises:
            ErreurCourbes : axe principal (y1) ou axe inconnu.
        """
        graphe = self.graphe_actif
        if identifiant == AXE_PRINCIPAL:
            raise ErreurCourbes(tr("L'axe Y principal (y1) ne peut pas être retiré."))
        if graphe.axe(identifiant) is None:
            raise ErreurCourbes(tr("Axe Y « {identifiant} » inconnu.").format(identifiant=identifiant))
        deplacees = 0
        for courbe in self.courbes_du_graphe(graphe.identifiant):
            if courbe.axe == identifiant:
                courbe.axe = AXE_PRINCIPAL
                deplacees += 1
        graphe.axes_y = [a for a in graphe.axes_y if a.identifiant != identifiant]
        return deplacees

    def nouvel_identifiant(self) -> str:
        """Identifiant de source libre : s1, s2…, jamais réutilisé dans le modèle."""
        pris = {s.identifiant for s in self.sources}
        rang = 1
        while f"s{rang}" in pris:
            rang += 1
        return f"s{rang}"

    def ajouter_source(self, chemin: Path) -> SourceModele:
        source = SourceModele(identifiant=self.nouvel_identifiant(), chemin=Path(chemin))
        self.sources.append(source)
        return source

    def retirer_source(self, identifiant: str) -> int:
        """Retire une source, ses courbes ET les courbes calculées qui en dépendent.

        Une courbe sans source n'aurait plus aucun sens ; la garder ferait
        apparaître un message d'erreur permanent sans moyen de le corriger.
        Rend le nombre de courbes retirées.
        """
        directes = {c.identifiant for c in self.courbes
                    if c.nature == NATURE_COLONNES and c.source == identifiant}
        retirees = self.retirer_courbes(directes)
        self.sources = [s for s in self.sources if s.identifiant != identifiant]
        return retirees

    # --- courbes (version 1.1) -------------------------------------------------

    def courbe(self, identifiant: str) -> "Courbe | None":
        return next((c for c in self.courbes if c.identifiant == identifiant), None)

    def nouvel_identifiant_courbe(self) -> str:
        pris = {c.identifiant for c in self.courbes}
        rang = 1
        while f"c{rang}" in pris:
            rang += 1
        return f"c{rang}"

    def ajouter_courbe(self, courbe: "Courbe", position: int | None = None) -> "Courbe":
        """Ajoute une courbe et lui donne un identifiant libre s'il lui en manque.

        Une courbe sans graphe connu va dans le graphe ACTIF (T15).
        """
        if not courbe.identifiant or self.courbe(courbe.identifiant) is not None:
            courbe.identifiant = self.nouvel_identifiant_courbe()
        if self.graphe(courbe.graphe) is None:
            courbe.graphe = self.graphe_actif.identifiant
        if position is None:
            self.courbes.append(courbe)
        else:
            self.courbes.insert(position, courbe)
        return courbe

    def dependants(self, identifiants) -> set[str]:
        """Courbes qui dépendent, directement ou non, des courbes données."""
        cibles = set(identifiants)
        trouves: set[str] = set()
        change = True
        while change:
            change = False
            for courbe in self.courbes:
                if courbe.identifiant in trouves:
                    continue
                if set(courbe.references()) & (cibles | trouves):
                    trouves.add(courbe.identifiant)
                    change = True
        return trouves - cibles

    def retirer_courbes(self, identifiants) -> int:
        """Retire des courbes ET celles qui en dépendent (T10). Rend le nombre retiré."""
        a_retirer = set(identifiants) | self.dependants(identifiants)
        avant = len(self.courbes)
        self.courbes = [c for c in self.courbes if c.identifiant not in a_retirer]
        return avant - len(self.courbes)

    def attribuer_identifiants(self) -> None:
        """Identifiant pour les courbes qui n'en ont pas (modèle au format 1),
        et graphe pour celles qui n'en désignent aucun connu (T15)."""
        for courbe in self.courbes:
            if not courbe.identifiant:
                courbe.identifiant = self.nouvel_identifiant_courbe()
            if self.graphe(courbe.graphe) is None:
                courbe.graphe = self.graphe_actif.identifiant


# =============================================================================
# Résolution des colonnes et calcul des séries
# =============================================================================

def resoudre_colonne(table: Table, ref: RefColonne) -> tuple[int, str]:
    """Indice de la colonne désignée, et un avertissement éventuel (T4).

    Raises:
        ErreurCourbes : nom introuvable, ou présent plusieurs fois sans que la
            position permette de trancher.
    """
    if ref.indice == INDICE_LIGNE:
        return INDICE_LIGNE, ""
    if 0 <= ref.indice < len(table.colonnes) and table.colonnes[ref.indice] == ref.nom:
        return ref.indice, ""
    positions = [rang for rang, nom in enumerate(table.colonnes) if nom == ref.nom]
    if len(positions) == 1:
        return positions[0], (
            tr("La colonne « {nom} » a changé de place dans {fichier} "
               "(colonne {numero} → {nouveau}).").format(nom=ref.nom, fichier=table.chemin.name, numero=ref.indice + 1, nouveau=positions[0] + 1)
        )
    if not positions:
        raise ErreurCourbes(
            tr("Colonne « {nom} » introuvable dans {fichier}.").format(nom=ref.nom, fichier=table.chemin.name)
        )
    raise ErreurCourbes(
        tr("Plusieurs colonnes s'appellent « {nom} » dans {fichier} "
           "et la position enregistrée ({numero}) ne correspond à aucune.").format(nom=ref.nom, fichier=table.chemin.name, numero=ref.indice + 1)
    )


def valeurs_colonne(table: Table, indice: int) -> np.ndarray:
    """Copie des valeurs d'une colonne (ou des numéros de ligne)."""
    if indice == INDICE_LIGNE:
        return np.arange(1, table.nombre_lignes + 1, dtype=float)
    return np.array(table.valeurs[:, indice], dtype=float)


def nom_colonne(table: Table | None, ref: RefColonne) -> str:
    """Nom affichable d'une colonne, même si la table n'est pas chargée."""
    if ref.indice == INDICE_LIGNE:
        return tr(NOM_LIGNE)  # LG8-ok : nom stocké en français, traduit ici
    return ref.nom


@dataclass
class SerieCalculee:
    """Une courbe prête à tracer."""

    rang: int                    # position de la courbe dans le modèle
    libelle: str
    x: np.ndarray
    y: np.ndarray
    couleur: str = ""
    style: str = "-"
    epaisseur: float = 1.5
    avertissements: list[str] = field(default_factory=list)
    identifiant: str = ""
    axe: str = AXE_PRINCIPAL
    graphe: str = GRAPHE_PRINCIPAL     # T15


def frequence_coupure_cfc(cfc: float) -> float:
    """Fréquence à −3 dB du filtre CFC complet (deux passes), en hertz."""
    return FACTEUR_COUPURE_CFC * float(cfc)


def description_cfc(cfc: float, courte: bool = False) -> str:
    """Ce qu'est le filtre d'une classe donnée, en clair (affiché par l'interface).

    courte=False : « Butterworth passe-bas, 4 pôles (2 pôles en aller-retour),
    phase nulle, −3 dB ≈ 1000 Hz » ; courte=True : « Butterworth passe-bas,
    −3 dB ≈ 1000 Hz ».
    """
    coupure = f"−3 dB ≈ {frequence_coupure_cfc(cfc):.4g} Hz"
    if courte:
        return tr("Butterworth passe-bas, {coupure}").format(coupure=coupure)
    return tr("Butterworth passe-bas, 4 pôles (2 pôles en aller-retour), phase nulle, {coupure}").format(coupure=coupure)


def coefficients_cfc(cfc: float, pas: float) -> tuple[float, float, float, float, float]:
    """Coefficients (a0, a1, a2, b1, b2) d'une passe du filtre CFC.

    Formules de la norme SAE J211-1 (annexe C), reprises par l'ISO 6487 :
    filtre de Butterworth à 2 pôles, appliqué ensuite dans les deux sens pour
    obtenir 4 pôles sans déphasage. Le facteur 2,0775 place la coupure de
    l'ensemble des deux passes là où la norme l'attend.

    Args:
        cfc : classe du filtre (60, 180, 600, 1000…), en hertz.
        pas : pas de temps en SECONDES.
    """
    wd = 2.0 * math.pi * cfc * 2.0775
    wa = math.tan(wd * pas / 2.0)
    racine2 = math.sqrt(2.0)
    denominateur = 1.0 + racine2 * wa + wa * wa
    a0 = wa * wa / denominateur
    b1 = -2.0 * (wa * wa - 1.0) / denominateur
    b2 = (-1.0 + racine2 * wa - wa * wa) / denominateur
    return a0, 2.0 * a0, a0, b1, b2


def _une_passe(valeurs: list[float], coefficients) -> list[float]:
    """Une passe du filtre récursif, initialisée sur la première valeur.

    Les deux échantillons « avant le début » valent la première valeur : le
    filtre démarre en régime établi et ne fabrique pas de transitoire au
    premier point. Pour un signal d'impact qui part de zéro, c'est exact ;
    pour un signal qui démarre en pleine variation, les premiers points sont
    à lire avec prudence (comme avec toute mise en œuvre de ce filtre).
    """
    a0, a1, a2, b1, b2 = coefficients
    x1 = x2 = y1 = y2 = valeurs[0]
    sortie = []
    for x in valeurs:
        y = a0 * x + a1 * x1 + a2 * x2 + b1 * y1 + b2 * y2
        sortie.append(y)
        x2, x1 = x1, x
        y2, y1 = y1, y
    return sortie


def filtrer_cfc(temps: np.ndarray, valeurs: np.ndarray, cfc: float,
                temps_en_s: float = 1.0) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Applique un filtre CFC sans déphasage (T6).

    Args:
        temps      : base de temps, dans l'unité de la colonne.
        valeurs    : signal à filtrer.
        cfc        : classe du filtre, en hertz.
        temps_en_s : facteur qui convertit `temps` en secondes (1e-3 pour des
                     millisecondes).

    Returns:
        (temps, valeurs filtrées, avertissements). Le temps rendu est dans
        l'unité d'origine ; il diffère de l'entrée si un rééchantillonnage a
        été nécessaire.

    Raises:
        ErreurCourbes : CFC non positive, moins de trois points, temps non
            strictement croissant, ou échantillonnage trop lâche.
    """
    if cfc is None or not cfc > 0:
        raise ErreurCourbes(tr("Classe CFC invalide : {cfc}").format(cfc=cfc))
    if not temps_en_s > 0:
        raise ErreurCourbes(tr("Facteur de conversion du temps invalide : {temps_en_s}").format(temps_en_s=temps_en_s))
    if len(temps) < 3:
        raise ErreurCourbes(tr("Le filtre CFC demande au moins trois points."))
    secondes = np.asarray(temps, dtype=float) * temps_en_s
    signal = np.asarray(valeurs, dtype=float)
    ecarts = np.diff(secondes)
    if np.any(ecarts <= 0):
        raise ErreurCourbes(
            tr("Filtre CFC impossible : la colonne X n'est pas strictement croissante. "
               "Le filtre a besoin d'une base de temps.")
        )
    avertissements = []
    secondes, signal, pas, reechantillonne = _a_pas_constant(secondes, signal)
    if reechantillonne:
        avertissements.append(
            tr("Pas de temps irrégulier : signal rééchantillonné à pas constant "
               "({pas:.4g} s, {n} points) avant le filtre CFC {cfc:g}. "
               "C'est l'usage pour une sortie TH, dont les dates sont celles du "
               "premier cycle après chaque date demandée.").format(pas=pas, n=len(secondes), cfc=cfc)
        )
    frequence = 1.0 / pas
    limite = 4.155 * cfc        # wd·T/2 doit rester sous π/2 (T6)
    if frequence <= limite:
        raise ErreurCourbes(
            tr("Filtre CFC {cfc:g} impossible : échantillonnage à {frequence:.4g} Hz, "
               "il faut plus de {limite:.4g} Hz. Vérifiez l'unité de temps choisie.").format(cfc=cfc, frequence=frequence, limite=limite)
        )
    if frequence < 10.0 * cfc:
        avertissements.append(
            tr("Échantillonnage faible pour un CFC {cfc:g} ({frequence:.4g} Hz) : "
               "on recommande habituellement au moins 10 fois la classe.").format(cfc=cfc, frequence=frequence)
        )
    coefficients = coefficients_cfc(cfc, pas)
    aller = _une_passe(signal.tolist(), coefficients)
    retour = _une_passe(aller[::-1], coefficients)[::-1]
    return secondes / temps_en_s, np.array(retour, dtype=float), avertissements


def _a_pas_constant(secondes: np.ndarray, signal: np.ndarray
                    ) -> tuple[np.ndarray, np.ndarray, float, bool]:
    """Signal à pas de temps constant (T6, T16).

    Le pas retenu est la MEDIANE des écarts : un pas isolé plus long (sortie
    TH qui saute un cycle) ne change pas le pas du signal. Si l'écart entre
    le plus petit et le plus grand pas dépasse TOLERANCE_PAS, le signal est
    rééchantillonné linéairement ; l'appelant DOIT le signaler.

    Args:
        secondes : temps strictement croissant, en secondes.

    Returns:
        (temps, signal, pas, rééchantillonné ?).
    """
    ecarts = np.diff(secondes)
    pas = float(np.median(ecarts))
    if float(ecarts.max() - ecarts.min()) <= TOLERANCE_PAS * pas:
        return secondes, signal, pas, False
    nombre = int(round((secondes[-1] - secondes[0]) / pas)) + 1
    grille = secondes[0] + pas * np.arange(nombre)
    grille = grille[grille <= secondes[-1] + 0.5 * pas]
    return grille, np.interp(grille, secondes, signal), pas, True


def fenetre_ponderation(nom: str, nombre: int) -> np.ndarray:
    """Fenêtre de pondération PERIODIQUE de `nombre` points (T16).

    Périodique (dénominateur N, et non N − 1) : c'est la forme qui convient à
    l'analyse spectrale ; elle correspond à scipy.signal.get_window(nom, N).
    Coefficients du « flat top » : ceux de scipy (fenêtre à 5 termes), qui
    donnent une amplitude juste à mieux que 0,1 dB même entre deux raies.

    Raises:
        ErreurCourbes : fenêtre inconnue.
    """
    n = np.arange(nombre)
    phase = 2.0 * math.pi * n / nombre
    if nom == "rectangulaire":
        return np.ones(nombre)
    if nom == "hann":
        return 0.5 - 0.5 * np.cos(phase)
    if nom == "hamming":
        return 0.54 - 0.46 * np.cos(phase)
    if nom == "flattop":
        a = (0.21557895, 0.41663158, 0.277263158, 0.083578947, 0.006947368)
        return (a[0] - a[1] * np.cos(phase) + a[2] * np.cos(2 * phase)
                - a[3] * np.cos(3 * phase) + a[4] * np.cos(4 * phase))
    raise ErreurCourbes(tr("Fenêtre de pondération inconnue : « {nom} ».").format(nom=nom))


def spectre(x: np.ndarray, y: np.ndarray, grandeur: str = GRANDEUR_AMPLITUDE,
            fenetre: str = "hann", debut: float | None = None, fin: float | None = None,
            retrait_moyenne: bool = True, temps_en_s: float = 1.0
            ) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Spectre unilatéral d'un signal, dans l'ordre fixe de T16.

    Args:
        x, y        : signal ; x dans l'unité de la courbe tracée.
        grandeur    : « amplitude » ou « dsp ».
        fenetre     : l'une de FENETRES_FFT.
        debut, fin  : plage de x analysée (None = tout).
        temps_en_s  : facteur qui convertit x en secondes.

    Returns:
        (fréquences en Hz, valeurs, messages). Le premier message donne
        toujours le nombre de points et la résolution Δf.

    Raises:
        ErreurCourbes : réglage inconnu, plage vide ou inversée, moins de
            POINTS_MIN_SPECTRE points, X non strictement croissant.
    """
    if grandeur not in GRANDEURS_FFT:
        raise ErreurCourbes(tr("Grandeur de spectre inconnue : « {grandeur} ».").format(grandeur=grandeur))
    if fenetre not in FENETRES_FFT:
        raise ErreurCourbes(tr("Fenêtre de pondération inconnue : « {fenetre} ».").format(fenetre=fenetre))
    if not temps_en_s > 0:
        raise ErreurCourbes(tr("Facteur de conversion du temps invalide : {temps_en_s}").format(temps_en_s=temps_en_s))
    if debut is not None and fin is not None and not debut < fin:
        raise ErreurCourbes(tr("Plage du spectre vide ou inversée ({debut:g} → {fin:g}).").format(debut=debut, fin=fin))
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    garde = np.isfinite(x) & np.isfinite(y)
    if debut is not None:
        garde &= x >= debut
    if fin is not None:
        garde &= x <= fin
    x, y = x[garde], y[garde]
    if len(x) < POINTS_MIN_SPECTRE:
        raise ErreurCourbes(tr("{n} point(s) dans la plage analysée : il en faut au "
                               "moins {minimum} pour un spectre.").format(n=len(x), minimum=POINTS_MIN_SPECTRE))
    secondes = x * temps_en_s
    if np.any(np.diff(secondes) <= 0):
        raise ErreurCourbes(tr("Spectre impossible : le X de la courbe analysée n'est pas "
                               "strictement croissant (il faut une base de temps)."))
    messages = []
    secondes, signal, pas, reechantillonne = _a_pas_constant(secondes, y)
    nombre = len(signal)
    if retrait_moyenne:
        signal = signal - float(np.mean(signal))
    poids = fenetre_ponderation(fenetre, nombre)
    transformee = np.fft.rfft(signal * poids)
    frequences = np.fft.rfftfreq(nombre, pas)
    # Raies doublées pour un spectre unilatéral, sauf 0 Hz et, si N est pair,
    # la raie de Nyquist, qui n'ont pas de jumelle négative.
    double = np.full(len(frequences), 2.0)
    double[0] = 1.0
    if nombre % 2 == 0:
        double[-1] = 1.0
    if grandeur == GRANDEUR_AMPLITUDE:
        valeurs = double * np.abs(transformee) / float(np.sum(poids))
    else:
        valeurs = double * np.abs(transformee) ** 2 / (float(np.sum(poids ** 2)) / pas)
    messages.append(
        tr("spectre sur {nombre} points ({duree:.4g} s) : résolution "
           "Δf = {resolution:.4g} Hz, jusqu'à {maximum:.4g} Hz.").format(
            nombre=nombre, duree=nombre * pas, resolution=1.0 / (nombre * pas),
            maximum=0.5 / pas)
    )
    if reechantillonne:
        messages.append(tr("pas de temps irrégulier : signal rééchantillonné à pas constant "
                           "({pas:.4g} s) avant la FFT.").format(pas=pas))
    return frequences, valeurs, messages


def deriver(x: np.ndarray, y: np.ndarray, methode: str = "milieux") -> tuple[np.ndarray, np.ndarray]:
    """Dérivée de y par rapport à x (T5, étape 2).

    « milieux » : (y[k+1] − y[k]) / (x[k+1] − x[k]), placée en x milieu. Pour
    une impulsion, c'est exactement la force moyenne sur l'intervalle. La série
    rendue a UN POINT DE MOINS.
    « centrees » : différences centrées (numpy.gradient), d'ordre 2 à
    l'intérieur et d'ordre 1 aux bords ; même nombre de points, pics un peu
    lissés (moyenne sur deux intervalles).
    Les deux tiennent compte d'un pas irrégulier, ce qui est le cas des sorties
    TH : le temps y est écrit au premier cycle après chaque date demandée.

    Raises:
        ErreurCourbes : méthode inconnue, moins de deux points, ou X non
            strictement croissant (une dérivée par rapport à un X qui revient
            en arrière n'a pas de sens, et diviserait par zéro).
    """
    if methode not in METHODES_DERIVEE:
        raise ErreurCourbes(tr("Méthode de dérivée inconnue : « {methode} ».").format(methode=methode))
    if len(x) < 2:
        raise ErreurCourbes(tr("La dérivée demande au moins deux points."))
    ecarts = np.diff(x)
    if np.any(ecarts <= 0):
        raise ErreurCourbes(tr("Dérivée impossible : X n'est pas strictement croissant."))
    if methode == "milieux":
        return (x[1:] + x[:-1]) / 2.0, np.diff(y) / ecarts
    return np.array(x, dtype=float), np.gradient(y, x)


def integrer(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Intégrale cumulée de y par rapport à x, méthode des trapèzes, 0 au premier point.

    X n'a pas besoin d'être croissant : sur une courbe croisée (force en
    fonction d'un déplacement), c'est l'intégrale le long du chemin, donc le
    travail.
    """
    if len(x) < 2:
        raise ErreurCourbes(tr("L'intégrale demande au moins deux points."))
    aires = (y[1:] + y[:-1]) / 2.0 * np.diff(x)
    return np.array(x, dtype=float), np.concatenate(([0.0], np.cumsum(aires)))


def moyenne_glissante(x: np.ndarray, y: np.ndarray, points: int) -> tuple[np.ndarray, np.ndarray]:
    """Moyenne glissante centrée sur `points` points (T5, étape 3).

    Seules les fenêtres complètes sont gardées : la série perd `points − 1`
    points, répartis aux deux bords. X subit la même moyenne, ce qui place
    chaque valeur au centre de sa fenêtre, y compris pour une fenêtre paire.
    """
    if points > len(y):
        raise ErreurCourbes(
            tr("Moyenne glissante sur {points} points pour une série de {n} points.").format(points=points, n=len(y))
        )
    noyau = np.ones(points) / points
    return np.convolve(x, noyau, mode="valid"), np.convolve(y, noyau, mode="valid")


def appliquer_traitement(x: np.ndarray, y: np.ndarray,
                         courbe: Courbe) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Traitement d'une courbe, dans l'ordre FIXE de T5.

    Returns:
        (x, y, avertissements). Les tableaux reçus ne sont pas modifiés.
    """
    avertissements: list[str] = []
    if courbe.operation == OPERATION_DERIVEE:
        x, y = deriver(x, y, courbe.methode_derivee)
    elif courbe.operation == OPERATION_INTEGRALE:
        x, y = integrer(x, y)
    elif courbe.operation != OPERATION_AUCUNE:
        raise ErreurCourbes(tr("Opération inconnue : « {operation} ».").format(operation=courbe.operation))
    if courbe.cfc:
        x, y, messages = filtrer_cfc(x, y, courbe.cfc, courbe.temps_en_s)
        avertissements.extend(messages)
    if courbe.moyenne_glissante and courbe.moyenne_glissante > 1:
        x, y = moyenne_glissante(x, y, int(courbe.moyenne_glissante))
    if courbe.remise_a_zero:
        y = y - y[0]
    if courbe.valeur_absolue:
        y = np.abs(y)
    x = courbe.facteur_x * x + courbe.decalage_x
    y = courbe.facteur_y * y + courbe.decalage_y
    return x, y, avertissements


def libelle_par_defaut(courbe: Courbe, table: Table | None, source: SourceModele | None,
                       libelles: dict[str, str] | None = None) -> str:
    """Libellé quand l'utilisateur n'en a pas donné.

    « REACX (essai.csv) » pour des colonnes ; « A + B » ou « B = f(A) » pour une
    courbe calculée, avec les libellés de A et B quand ils sont connus.
    """
    libelles = libelles or {}
    if courbe.nature == NATURE_SPECTRE:
        a = libelles.get(courbe.a, courbe.a)
        if courbe.fft_grandeur == GRANDEUR_DSP:
            return tr("DSP de {courbe}").format(courbe=a)
        return tr("Spectre de {courbe}").format(courbe=a)
    if courbe.nature == NATURE_OPERATION:
        a, b = libelles.get(courbe.a, courbe.a), libelles.get(courbe.b, courbe.b)
        return f"{a} {SYMBOLES_OPERATEURS.get(courbe.operateur, courbe.operateur)} {b}"
    if courbe.nature == NATURE_CROISEE:
        a, b = libelles.get(courbe.a, courbe.a), libelles.get(courbe.b, courbe.b)
        return f"{b} = f({a})"
    nom_fichier = source.chemin.name if source is not None else courbe.source
    return f"{nom_affiche(nom_colonne(table, courbe.y))} ({nom_fichier})"


def pas_ronds(minimum: float, nombre: int = 40) -> list[float]:
    """Pas « ronds » croissants (1, 2, 2,5, 5 × 10^n), à partir de `minimum`."""
    if not minimum > 0 or not math.isfinite(minimum):
        minimum = 1e-12
    decade = math.floor(math.log10(minimum)) - 1
    pas = []
    while len(pas) < nombre:
        for mantisse in MANTISSES_PAS:
            valeur = mantisse * 10.0 ** decade
            if valeur >= minimum * (1 - 1e-12):
                pas.append(valeur)
        decade += 1
    return pas[:nombre]


@dataclass
class Alignement:
    """Bornes et graduations d'un axe Y aligné sur la grille de y1 (T14)."""

    bas: float
    haut: float
    pas: float
    graduations: list[float]
    zero_aligne: bool


def aligner_axe(bas_y1: float, haut_y1: float, graduations_y1: list[float],
                donnees_min: float, donnees_max: float,
                aligner_zero: bool = True, marge: float = 0.0) -> Alignement | None:
    """Bornes d'un axe secondaire dont les graduations tombent sur celles de y1 (T14).

    Les graduations de y1 sont régulières (pas s). On cherche, pour l'autre
    axe, un pas rond p et des bornes telles que sa graduation de rang i soit à
    la même HAUTEUR que celle de y1 de rang i : même nombre d'intervalles,
    même position relative dans le cadre. Le plus petit pas qui contient les
    données (avec une petite marge) est retenu : c'est celui qui laisse le
    moins de place vide.

    Args:
        bas_y1, haut_y1 : limites affichées de y1.
        graduations_y1  : graduations de y1 comprises dans ces limites.
        donnees_min/max : étendue des données de l'axe à aligner.
        aligner_zero    : chercher d'abord un pas qui place le zéro de l'axe à
                          la hauteur du zéro de y1. Tenté seulement si y1
                          montre 0 et si les données de l'axe contiennent 0.
        marge           : marge relative gardée autour des données. 0 par
                          défaut : les limites de y1 contiennent déjà la marge
                          de matplotlib (5 %), que l'axe aligné reçoit aussi au
                          prorata ; une marge de plus faisait souvent doubler
                          le pas (impulsion de 0 à 1,31 : pas de 0,5 au lieu
                          de 0,25, courbe sur la moitié du cadre).

    Returns:
        L'alignement, ou None si les entrées ne le permettent pas (moins de
        deux graduations, limites ou données non finies).
    """
    if len(graduations_y1) < 2 or not (math.isfinite(bas_y1) and math.isfinite(haut_y1)):
        return None
    if not (math.isfinite(donnees_min) and math.isfinite(donnees_max)) or haut_y1 <= bas_y1:
        return None
    pas_y1 = graduations_y1[1] - graduations_y1[0]
    if not pas_y1 > 0:
        return None
    etendue = donnees_max - donnees_min
    if etendue <= 0:
        etendue = abs(donnees_max) * 0.1 or 1.0
        donnees_min, donnees_max = donnees_min - etendue / 2, donnees_max + etendue / 2
    voulu_min = donnees_min - marge * etendue
    voulu_max = donnees_max + marge * etendue
    # En unités de « pas de y1 » : r = hauteur du cadre, q = position de la
    # première graduation au-dessus du bas du cadre.
    r = (haut_y1 - bas_y1) / pas_y1
    q = (graduations_y1[0] - bas_y1) / pas_y1
    n = len(graduations_y1)
    candidats = pas_ronds((voulu_max - voulu_min) / r)

    def resultat(bas: float, pas: float, zero: bool) -> Alignement:
        # Graduations calculées à partir du bas, puis arrondies au multiple de
        # pas le plus proche : supprime les 0,30000000000000004.
        # Arrondi à 12 chiffres significatifs : 3 × 0,1 vaut 0,30000000000000004
        # en flottant, ce qui s'afficherait tel quel dans le libellé de graduation.
        graduations = [float(f"{round((bas / pas) + q + i) * pas:.12g}") for i in range(n)]
        return Alignement(bas=bas, haut=bas + r * pas, pas=pas,
                          graduations=graduations, zero_aligne=zero)

    if aligner_zero and bas_y1 <= 0.0 <= haut_y1 and donnees_min <= 0.0 <= donnees_max:
        z = -bas_y1 / pas_y1                 # hauteur du zéro de y1, en pas de y1
        for pas in candidats:
            bas = -z * pas
            if bas <= voulu_min and bas + r * pas >= voulu_max:
                return resultat(bas, pas, True)
    for pas in candidats:
        m_max = math.floor(voulu_min / pas + q + 1e-9)
        m_min = math.ceil(voulu_max / pas + q - r - 1e-9)
        if m_min <= m_max:
            m = (m_min + m_max) // 2         # données centrées au mieux
            return resultat((m - q) * pas, pas, False)
    return None


def _serie(courbe: Courbe, x: np.ndarray, y: np.ndarray, rang: int, libelle: str,
           avertissements: list[str]) -> SerieCalculee:
    return SerieCalculee(rang=rang, libelle=courbe.libelle or libelle, x=x, y=y,
                         couleur=courbe.couleur, style=courbe.style,
                         epaisseur=courbe.epaisseur, avertissements=avertissements,
                         identifiant=courbe.identifiant, axe=courbe.axe,
                         graphe=courbe.graphe or GRAPHE_PRINCIPAL)


def calculer_courbe(courbe: Courbe, table: Table, rang: int = 0,
                    source: SourceModele | None = None) -> SerieCalculee:
    """Série prête à tracer pour une courbe de nature « colonnes » (T4, T5, T6).

    Raises:
        ErreurCourbes : colonne introuvable, moins de deux points exploitables,
            opération ou filtre impossible.
    """
    avertissements = []
    ix, message = resoudre_colonne(table, courbe.x)
    if message:
        avertissements.append(message)
    iy, message = resoudre_colonne(table, courbe.y)
    if message:
        avertissements.append(message)
    x = valeurs_colonne(table, ix)
    y = valeurs_colonne(table, iy)

    gardes = np.isfinite(x) & np.isfinite(y)
    ecartes = int(len(x) - gardes.sum())
    if gardes.sum() < 2:
        raise ErreurCourbes(tr("Moins de deux points ont une valeur en X et en Y."))
    if ecartes:
        avertissements.append(tr("{ecartes} point(s) sans valeur en X ou en Y écartés.").format(ecartes=ecartes))
    x, y, messages = appliquer_traitement(x[gardes], y[gardes], courbe)
    avertissements.extend(messages)
    return _serie(courbe, x, y, rang, libelle_par_defaut(courbe, table, source),
                  avertissements)


def analyser_spectre(courbe: Courbe, serie_a: SerieCalculee, rang: int = 0) -> SerieCalculee:
    """Série d'une courbe « spectre » à partir de la série TRACEE de A (T16).

    Raises:
        ErreurCourbes : traitement incompatible avec un spectre, ou spectre
            impossible (voir spectre()).
    """
    if courbe.operation != OPERATION_AUCUNE or courbe.cfc:
        raise ErreurCourbes(tr("dérivée, intégrale et filtre CFC supposent un X en temps : "
                               "ils ne s'appliquent pas à un spectre. Filtrez la courbe "
                               "analysée, ou retirez-les du traitement."))
    f, v, messages = spectre(serie_a.x, serie_a.y, courbe.fft_grandeur, courbe.fft_fenetre,
                             courbe.fft_debut, courbe.fft_fin, courbe.fft_retrait_moyenne,
                             courbe.temps_en_s)
    f, v, autres = appliquer_traitement(f, v, courbe)
    libelle = libelle_par_defaut(courbe, None, None, {courbe.a: serie_a.libelle})
    return _serie(courbe, f, v, rang, libelle, messages + autres)


def combiner(courbe: Courbe, serie_a: SerieCalculee, serie_b: SerieCalculee,
             courbe_a: Courbe | None = None, courbe_b: Courbe | None = None,
             rang: int = 0) -> SerieCalculee:
    """Série d'une courbe « operation » ou « croisee » à partir de A et B (T10).

    A et B sont des séries DEJA traitées (ce qui est tracé). B est interpolée
    sur les X de A ; le traitement propre de la courbe calculée s'applique
    ensuite.

    Raises:
        ErreurCourbes : X de B non strictement croissant, aucun point commun,
            opérateur ou nature inconnus.
    """
    avertissements = []
    if np.any(np.diff(serie_b.x) <= 0):
        raise ErreurCourbes(
            tr("les X de « {libelle} » ne sont pas strictement croissants : "
               "impossible de l'interpoler.").format(libelle=serie_b.libelle)
        )
    dans = (serie_a.x >= serie_b.x[0]) & (serie_a.x <= serie_b.x[-1])
    hors = int(len(serie_a.x) - dans.sum())
    if dans.sum() < 2:
        raise ErreurCourbes(
            tr("« {libelle} » et « {libelle2} » n'ont pas de plage de X commune.").format(libelle=serie_a.libelle, libelle2=serie_b.libelle)
        )
    if hors:
        avertissements.append(
            tr("{hors} point(s) de « {libelle} » hors de l'étendue de "
               "« {libelle2} » écartés.").format(hors=hors, libelle=serie_a.libelle, libelle2=serie_b.libelle)
        )
    if courbe_a is not None and courbe_b is not None and (
            courbe_a.facteur_x != courbe_b.facteur_x
            or courbe_a.decalage_x != courbe_b.decalage_x):
        avertissements.append(
            tr("« {libelle} » et « {libelle2} » n'ont pas les mêmes facteur "
               "et décalage sur X : vérifiez que leurs X sont dans la même unité.").format(libelle=serie_a.libelle, libelle2=serie_b.libelle)
        )
    xa, ya = serie_a.x[dans], serie_a.y[dans]
    yb = np.interp(xa, serie_b.x, serie_b.y)

    if courbe.nature == NATURE_CROISEE:
        x, y = ya, yb
    elif courbe.nature == NATURE_OPERATION:
        if courbe.operateur == "+":
            y = ya + yb
        elif courbe.operateur == "-":
            y = ya - yb
        elif courbe.operateur == "*":
            y = ya * yb
        elif courbe.operateur == "/":
            nuls = yb == 0
            if nuls.any():
                avertissements.append(tr("{n} point(s) écartés : division par zéro.").format(n=int(nuls.sum())))
            with np.errstate(divide="ignore", invalid="ignore"):
                y = ya / np.where(nuls, np.nan, yb)
            garder = ~nuls
            xa, y = xa[garder], y[garder]
            if len(y) < 2:
                raise ErreurCourbes(tr("moins de deux points après les divisions par zéro."))
        else:
            raise ErreurCourbes(tr("Opérateur inconnu : « {operateur} ».").format(operateur=courbe.operateur))
        x = xa
    else:
        raise ErreurCourbes(tr("Nature de courbe inconnue pour une combinaison : « {nature} ».").format(nature=courbe.nature))

    x, y, messages = appliquer_traitement(x, y, courbe)
    avertissements.extend(messages)
    libelle = libelle_par_defaut(courbe, None, None,
                                 {courbe.a: serie_a.libelle, courbe.b: serie_b.libelle})
    return _serie(courbe, x, y, rang, libelle, avertissements)


class _Calcul:
    """Calcul de toutes les courbes d'un modèle, dans l'ordre des dépendances (T10).

    Chaque courbe est calculée au plus une fois, à la demande : une courbe
    masquée n'est calculée que si une autre en dépend. Une référence
    circulaire est détectée par la marque « en cours ».
    """

    def __init__(self, modele: Modele, tables: dict[str, Table]) -> None:
        self.modele = modele
        self.tables = tables
        self.rangs = {c.identifiant: r for r, c in enumerate(modele.courbes)}
        self.resultats: dict[str, SerieCalculee | ErreurCourbes] = {}
        self.en_cours: set[str] = set()

    def serie(self, identifiant: str) -> SerieCalculee:
        """Série d'une courbe, ou ErreurCourbes levée avec un message lisible."""
        deja = self.resultats.get(identifiant)
        if isinstance(deja, SerieCalculee):
            return deja
        if isinstance(deja, ErreurCourbes):
            raise deja
        courbe = self.modele.courbe(identifiant)
        if courbe is None:
            raise ErreurCourbes(tr("courbe « {identifiant} » inconnue.").format(identifiant=identifiant))
        if identifiant in self.en_cours:
            raise ErreurCourbes(tr("référence circulaire autour de « {identifiant} ».").format(identifiant=identifiant))
        self.en_cours.add(identifiant)
        try:
            resultat = self._calculer(courbe)
        except ErreurCourbes as erreur:
            self.resultats[identifiant] = erreur
            raise
        finally:
            self.en_cours.discard(identifiant)
        self.resultats[identifiant] = resultat
        return resultat

    def _calculer(self, courbe: Courbe) -> SerieCalculee:
        rang = self.rangs.get(courbe.identifiant, 0)
        if courbe.nature == NATURE_COLONNES:
            source = self.modele.source(courbe.source)
            if source is None:
                raise ErreurCourbes(tr("source « {source} » inconnue.").format(source=courbe.source))
            table = self.tables.get(courbe.source)
            if table is None:
                raise ErreurCourbes(tr("{fichier} n'est pas chargé.").format(fichier=source.chemin.name))
            return calculer_courbe(courbe, table, rang, source)
        if courbe.nature == NATURE_SPECTRE:
            if not courbe.a:
                raise ErreurCourbes(tr("courbe analysée à choisir."))
            try:
                serie_a = self.serie(courbe.a)
            except ErreurCourbes as erreur:
                raise ErreurCourbes(tr("courbe analysée ({a}) : {erreur}").format(a=courbe.a, erreur=erreur)) from erreur
            return analyser_spectre(courbe, serie_a, rang)
        if courbe.nature in (NATURE_OPERATION, NATURE_CROISEE):
            if not courbe.a or not courbe.b:
                raise ErreurCourbes(tr("courbes A et B à choisir."))
            domaines = {domaine(self.modele, courbe.a), domaine(self.modele, courbe.b)}
            if DOMAINE_FREQUENCE in domaines and len(domaines) > 1:
                raise ErreurCourbes(tr("l'une des courbes A et B est un spectre (X en Hz), "
                                       "l'autre non : leurs X n'ont rien de commun (T16)."))
            series = []
            for nom, ident in (("A", courbe.a), ("B", courbe.b)):
                try:
                    series.append(self.serie(ident))
                except ErreurCourbes as erreur:
                    raise ErreurCourbes(tr("courbe {nom} ({ident}) : {erreur}").format(nom=nom, ident=ident, erreur=erreur)) from erreur
            return combiner(courbe, series[0], series[1],
                            self.modele.courbe(courbe.a), self.modele.courbe(courbe.b), rang)
        raise ErreurCourbes(tr("nature de courbe inconnue : « {nature} ».").format(nature=courbe.nature))


DOMAINE_TEMPS = "temps"           # X d'une colonne de fichier (en général le temps)
DOMAINE_FREQUENCE = "frequence"   # X d'un spectre, en Hz
DOMAINE_CROISE = "croise"         # X d'une courbe croisée : le Y d'une autre courbe


def domaine(modele: Modele, identifiant: str, _vus: set | None = None) -> str:
    """Nature du X d'une courbe : temps, fréquence ou croisé (T16).

    Une opération hérite du domaine de sa courbe A. Une référence inconnue
    ou circulaire compte comme « temps » : l'erreur est signalée au calcul.
    """
    vus = _vus if _vus is not None else set()
    courbe = modele.courbe(identifiant)
    if courbe is None or identifiant in vus:
        return DOMAINE_TEMPS
    vus.add(identifiant)
    if courbe.nature == NATURE_SPECTRE:
        return DOMAINE_FREQUENCE
    if courbe.nature == NATURE_CROISEE:
        return DOMAINE_CROISE
    if courbe.nature == NATURE_OPERATION:
        return domaine(modele, courbe.a, vus)
    return DOMAINE_TEMPS


def calculer(modele: Modele, tables: dict[str, Table]) -> tuple[list[SerieCalculee], list[str]]:
    """Séries visibles de TOUS les graphes, et un message pour chaque courbe absente.

    Une courbe qui ne peut pas être tracée n'interrompt pas les autres : elle
    produit un message, que l'interface DOIT afficher (W4). Chaque série
    porte son graphe (T15) : l'interface ne dessine que celles du graphe
    affiché (series_du_graphe).

    Returns:
        (séries tracées, dans l'ordre du modèle ; messages). Les avertissements
        d'une série tracée sont aussi recopiés dans les messages, préfixés de
        son libellé et, s'il y a plusieurs graphes, du nom de son graphe.
    """
    modele.attribuer_identifiants()
    calcul = _Calcul(modele, tables)
    plusieurs = len(modele.graphes) > 1
    noms = {g.identifiant: g.nom_affiche for g in modele.graphes}
    series = []
    messages = []
    for rang, courbe in enumerate(modele.courbes):
        if not courbe.visible:
            continue
        prefixe = f"[{noms.get(courbe.graphe, courbe.graphe)}] " if plusieurs else ""
        nom = courbe.libelle or tr("courbe {numero}").format(numero=courbe.identifiant or rang + 1)
        try:
            serie = calcul.serie(courbe.identifiant)
        except ErreurCourbes as erreur:
            messages.append(tr("{prefixe}« {nom} » non tracée : {erreur}").format(prefixe=prefixe, nom=nom, erreur=erreur))
            continue
        messages.extend(f"{prefixe}« {serie.libelle} » : {m}" for m in serie.avertissements)
        series.append(serie)
    # Un graphe qui mélange spectres et courbes en temps (T16) : un seul axe
    # X pour des hertz et des secondes, le tracé est trompeur.
    for graphe in modele.graphes:
        domaines = {domaine(modele, s.identifiant) for s in series
                    if s.graphe == graphe.identifiant}
        if DOMAINE_FREQUENCE in domaines and len(domaines) > 1:
            messages.append(tr("{graphe} : spectres (X en Hz) et courbes en "
                               "fonction d'une autre grandeur sur le même axe X. Placez les "
                               "spectres dans un graphe à part.").format(graphe=graphe.nom_affiche))
    return series, messages


def series_du_graphe(series: list[SerieCalculee], identifiant: str) -> list[SerieCalculee]:
    """Les séries d'un graphe, dans l'ordre du modèle (T15)."""
    return [s for s in series if s.graphe == identifiant]


# =============================================================================
# Résumés lisibles (affichés par l'interface, testés ici)
# =============================================================================

def resume_definition(courbe: Courbe, modele: Modele) -> str:
    """« mur.csv : temps → REACX », « c1 + c2 », « c2 = f(c1) », « spectre de c1 »."""
    if courbe.nature == NATURE_SPECTRE:
        plage = ""
        if courbe.fft_debut is not None or courbe.fft_fin is not None:
            debut = tr("début") if courbe.fft_debut is None else f"{courbe.fft_debut:g}"
            fin = tr("fin") if courbe.fft_fin is None else f"{courbe.fft_fin:g}"
            plage = tr(", X de {debut} à {fin}").format(debut=debut, fin=fin)
        fenetre = tr(LIBELLES_FENETRES.get(courbe.fft_fenetre, courbe.fft_fenetre))  # LG8-ok
        if courbe.fft_grandeur == GRANDEUR_DSP:
            modele_texte = tr("DSP de {courbe} ({fenetre}{plage})")
        else:
            modele_texte = tr("spectre de {courbe} ({fenetre}{plage})")
        return modele_texte.format(courbe=courbe.a or "?", fenetre=fenetre, plage=plage)
    if courbe.nature == NATURE_OPERATION:
        return (f"{courbe.a or '?'} {SYMBOLES_OPERATEURS.get(courbe.operateur, '?')} "
                f"{courbe.b or '?'}")
    if courbe.nature == NATURE_CROISEE:
        return f"{courbe.b or '?'} = f({courbe.a or '?'})"
    source = modele.source(courbe.source)
    fichier = source.chemin.name if source is not None else "?"
    return f"{fichier} : {nom_affiche(nom_colonne(None, courbe.x))} → " \
           f"{nom_affiche(nom_colonne(None, courbe.y))}"


def resume_traitement(courbe: Courbe) -> str:
    """Chaîne de traitement dans l'ordre où elle s'applique (T5), ou « — »."""
    etapes = []
    if courbe.operation == OPERATION_DERIVEE:
        methode = tr(LIBELLES_METHODES.get(courbe.methode_derivee, courbe.methode_derivee))  # LG8-ok
        etapes.append(tr("dérivée ({methode})").format(methode=methode))
    elif courbe.operation == OPERATION_INTEGRALE:
        etapes.append(tr("intégrale"))
    if courbe.cfc:
        etapes.append(tr("CFC {cfc:g} ({description_cfc})").format(cfc=courbe.cfc, description_cfc=description_cfc(courbe.cfc, courte=True)))
    if courbe.moyenne_glissante and courbe.moyenne_glissante > 1:
        etapes.append(tr("moyenne sur {n} pts").format(n=courbe.moyenne_glissante))
    if courbe.remise_a_zero:
        etapes.append(tr("remise à zéro"))
    if courbe.valeur_absolue:
        etapes.append(tr("valeur absolue"))
    for axe, facteur, decalage in (("X", courbe.facteur_x, courbe.decalage_x),
                                   ("Y", courbe.facteur_y, courbe.decalage_y)):
        if facteur != 1.0:
            etapes.append(f"{axe} × {facteur:g}")
        if decalage != 0.0:
            etapes.append(f"{axe} + {decalage:g}")
    return " → ".join(etapes) if etapes else "—"


def texte_methodes() -> str:
    """Description des méthodes de calcul, en HTML simple (fenêtre « À propos »).

    Le texte vit ICI, à côté des formules qu'il décrit : une modification
    d'une méthode sans mise à jour de son texte se voit dans le même fichier.
    Les valeurs chiffrées (coupures CFC) sont calculées, pas recopiées.
    (1.7) Un bloc HTML par phrase du catalogue de traduction : un
    paragraphe modifié ne fait retraduire que lui.
    """
    lignes_cfc = "".join(
        "<tr><td>CFC {c}</td><td>{f:.4g} Hz</td></tr>".format(c=c, f=frequence_coupure_cfc(c))
        for c in CFC_COURANTES)
    blocs = [
        tr("<h2>Assistant de courbes — méthodes de calcul</h2>"),
        tr("<p>Module de calcul : hub_courbes {version}, format de modèle "
           "{format}.</p>").format(version=__version__, format=VERSION_FORMAT),
        tr("<h3>Ordre du traitement d'une courbe (toujours le même)</h3>"),
        tr("""<ol>
<li>points sans valeur en X ou en Y écartés ;</li>
<li>opération : dérivée <i>ou</i> intégrale par rapport à X ;</li>
<li>filtre CFC, puis moyenne glissante ;</li>
<li>remise à zéro (soustraire la première valeur), puis valeur absolue ;</li>
<li>facteurs et décalages, en dernier.</li>
</ol>"""),
        tr("""<p>L'ordre n'est pas réglable : dériver après un facteur sur X (ms → s)
fausserait le résultat d'un facteur 1000 sans message. Filtrer après la
dérivée est voulu : on filtre la force obtenue, pas l'impulsion.</p>"""),
        tr("<h3>Filtre CFC (SAE J211-1, annexe C ; ISO 6487)</h3>"),
        tr("""<p><b>Filtre de Butterworth passe-bas</b>, à 2 pôles, discrétisé par la
transformation bilinéaire (fréquence pré-déformée par tan(ω<sub>d</sub>·T/2),
ω<sub>d</sub> = 2π × CFC × 2,0775). Il est appliqué <b>deux fois</b>, une
fois dans chaque sens : ordre 4 au total (environ −24 dB par octave au-delà de
la coupure) et <b>déphasage nul</b> (un pic reste à sa date).</p>"""),
        tr("""<p>La classe CFC n'est pas la fréquence de coupure. Coupure à −3 dB du filtre
complet ≈ {facteur} × CFC ; à la fréquence CFC, le gain est
d'environ −0,45 dB.</p>""").format(facteur=f"{FACTEUR_COUPURE_CFC:.4f}"),
        tr("""<table border="1" cellspacing="0" cellpadding="3">
<tr><th>Classe</th><th>−3 dB à</th></tr>{lignes}</table>""").format(lignes=lignes_cfc),
        tr("""<p>Pas de temps : un pas irrégulier (écart &gt; {tolerance}) est
rendu constant par interpolation linéaire, et un message le dit. Au moins
10 × CFC d'échantillonnage est conseillé (message en dessous) ; sous
4,155 × CFC, le filtre est refusé. Le filtre démarre sur la première valeur :
exact pour un signal qui part de zéro, à lire avec prudence sinon.</p>""").format(
            tolerance=f"{TOLERANCE_PAS:.0%}"),
        tr("<h3>Dérivée</h3>"),
        tr("""<ul>
<li><b>points milieux</b> : (y<sub>k+1</sub> − y<sub>k</sub>) /
(x<sub>k+1</sub> − x<sub>k</sub>), placée au milieu de l'intervalle. Pour une
impulsion, c'est exactement la force moyenne sur l'intervalle. Un point de
moins.</li>
<li><b>différences centrées</b> (numpy.gradient) : ordre 2 à l'intérieur,
ordre 1 aux bords ; même nombre de points, pics un peu lissés.</li>
</ul>"""),
        tr("""<p>Les deux tiennent compte d'un pas irrégulier. X doit être strictement
croissant.</p>"""),
        tr("<h3>Intégrale</h3>"),
        tr("""<p>Cumulée, par la méthode des trapèzes, nulle au premier point. X n'a pas
besoin d'être croissant : sur une courbe croisée (force en fonction d'un
déplacement), c'est l'intégrale le long du chemin, donc le travail.</p>"""),
        tr("<h3>Moyenne glissante</h3>"),
        tr("""<p>Centrée, sur N points ; seules les fenêtres complètes sont gardées (la
série perd N − 1 points, aux deux bords). X subit la même moyenne.</p>"""),
        tr("<h3>Courbes calculées</h3>"),
        tr("""<p>Une opération (A + B, A − B, A × B, A ÷ B) ou une courbe croisée (Y de B en
fonction du Y de A) combine les courbes <b>telles qu'elles sont tracées</b>.
B est interpolée linéairement sur les X de A ; les points hors de l'étendue de
B sont écartés, et c'est dit.</p>"""),
        tr("<h3>Spectre (FFT)</h3>"),
        tr("""<p>Analyse la courbe A <b>telle qu'elle est tracée</b>. Etapes : plage de X
retenue ; pas de temps rendu constant si besoin (signalé) ; retrait de la
moyenne (option) ; fenêtre de pondération périodique (rectangulaire, Hann,
Hamming, flat top) ; FFT réelle. X en hertz, d'après l'unité de temps choisie.</p>"""),
        tr("""<ul>
<li><b>Amplitude</b> : 2·|X(f)| / Σw, unilatérale (sans le facteur 2 à 0 Hz
et à la fréquence de Nyquist). Une sinusoïde d'amplitude A, centrée sur une
raie, donne A quelle que soit la fenêtre ; entre deux raies, seule la flat top
reste juste en amplitude (les autres sous-estiment, jusqu'à −15 % pour Hann).</li>
<li><b>Densité spectrale de puissance</b> : 2·|X(f)|² / (f<sub>e</sub>·Σw²),
en unité²/Hz. La somme des raies × Δf redonne la variance du signal.</li>
</ul>"""),
        tr("""<p><b>Résolution</b> : Δf = 1 / durée analysée (N points au pas Δt :
1 / (N·Δt)). Un signal de 4 ms ne sépare pas deux fréquences à moins de
250 Hz l'une de l'autre, quels que soient les réglages. Δf est toujours écrit
dans les messages. Fenêtres : Hann est un bon choix par défaut ; rectangulaire
pour un transitoire complet qui part et revient à zéro dans la plage ; flat
top pour lire une amplitude.</p>"""),
        tr("""<p>Un spectre refuse dérivée, intégrale et filtre CFC dans son propre
traitement (ils supposent un X en temps) : filtrez la courbe analysée.</p>"""),
        tr("<h3>Axes Y alignés</h3>"),
        tr("""<p>Un axe Y « aligné sur y1 » reçoit autant de graduations que y1, aux mêmes
hauteurs, avec un pas rond (1, 2, 2,5 ou 5 × 10<sup>n</sup>), le plus petit
qui contient ses données. Bornes fixées ou échelle logarithmique : l'axe passe
en pointillés, avec un message.</p>"""),
    ]
    return "\n" + "\n".join(blocs) + "\n"


# =============================================================================
# Sérialisation des modèles (T7, T8, T9)
# =============================================================================

def _chemin_pour_modele(chemin: Path, dossier: Path | None) -> str:
    """Chemin d'une source tel qu'écrit dans le modèle (T7).

    Relatif au dossier du modèle quand c'est possible, en barres obliques
    (lisibles sous Windows comme ailleurs). Sous Windows, deux disques
    différents n'ont pas de chemin relatif : on garde alors le chemin absolu.
    """
    chemin = Path(chemin)
    if dossier is not None:
        try:
            relatif = os.path.relpath(chemin, dossier)
        except ValueError:
            return str(chemin)
        return Path(relatif).as_posix()
    return str(chemin)


def _chemin_depuis_modele(texte: str, dossier: Path | None) -> Path:
    """Inverse de _chemin_pour_modele."""
    chemin = Path(texte)
    if not chemin.is_absolute() and dossier is not None:
        chemin = Path(os.path.normpath(Path(dossier) / chemin))
    return chemin


def _flottant_ou_rien(valeur: float | None):
    """NaN et infinis ne sont pas du JSON valide : ils deviennent null."""
    if valeur is None:
        return None
    valeur = float(valeur)
    return valeur if math.isfinite(valeur) else None


def _dict_modele(modele: Modele, dossier: Path | None) -> dict:
    """Le modèle sous forme de dictionnaire prêt pour json.dumps."""
    def axe(a: Axe) -> dict:
        return {"libelle": a.libelle, "minimum": _flottant_ou_rien(a.minimum),
                "maximum": _flottant_ou_rien(a.maximum), "log": a.log}

    def graphe(g: Graphe) -> dict:
        return {
            "id": g.identifiant,
            "nom": g.nom,
            "titre": g.titre,
            "axe_x": axe(g.axe_x),
            "axes_y": [{"id": a.identifiant, "cote": a.cote, "grille": a.grille, **axe(a)}
                       for a in g.axes_y],
            "aligner_zeros": g.aligner_zeros,
            "grille": g.grille,
            "legende": g.legende,
            "position_legende": g.position_legende,
            "export": {
                "largeur_cm": g.export.largeur_cm,
                "hauteur_cm": g.export.hauteur_cm,
                "dpi": g.export.dpi,
                "csv_separateur": g.export.csv_separateur,
                "csv_decimale": g.export.csv_decimale,
            },
        }

    return {
        "format": FORMAT_MODELE,
        "version_format": VERSION_FORMAT,
        "graphes": [graphe(g) for g in modele.graphes],
        "graphe_actif": modele.graphe_actif.identifiant,
        "sources": [
            {"id": s.identifiant, "chemin": _chemin_pour_modele(s.chemin, dossier),
             "feuille": s.feuille, "separateur": s.separateur, "decimale": s.decimale}
            for s in modele.sources
        ],
        "courbes": [_dict_courbe(c) for c in modele.courbes],
    }


def _dict_courbe(c: Courbe) -> dict:
    """Une courbe au format 2. Seuls les champs de SA nature décrivent sa définition."""
    contenu = {"id": c.identifiant, "nature": c.nature}
    if c.nature == NATURE_COLONNES:
        contenu.update({"source": c.source,
                        "x": {"nom": c.x.nom, "indice": c.x.indice},
                        "y": {"nom": c.y.nom, "indice": c.y.indice}})
    elif c.nature == NATURE_SPECTRE:
        contenu.update({"a": c.a, "fft_grandeur": c.fft_grandeur,
                        "fft_fenetre": c.fft_fenetre,
                        "fft_debut": _flottant_ou_rien(c.fft_debut),
                        "fft_fin": _flottant_ou_rien(c.fft_fin),
                        "fft_retrait_moyenne": c.fft_retrait_moyenne})
    else:
        contenu.update({"a": c.a, "b": c.b})
        if c.nature == NATURE_OPERATION:
            contenu["operateur"] = c.operateur
    contenu.update({
        "libelle": c.libelle, "visible": c.visible,
        "operation": c.operation, "methode_derivee": c.methode_derivee,
        "cfc": _flottant_ou_rien(c.cfc), "temps_en_s": c.temps_en_s,
        "moyenne_glissante": c.moyenne_glissante,
        "remise_a_zero": c.remise_a_zero, "valeur_absolue": c.valeur_absolue,
        "facteur_x": c.facteur_x, "decalage_x": c.decalage_x,
        "facteur_y": c.facteur_y, "decalage_y": c.decalage_y,
        "couleur": c.couleur, "style": c.style, "epaisseur": c.epaisseur,
        "axe": c.axe, "graphe": c.graphe,
    })
    return contenu


def modele_vers_texte(modele: Modele, dossier_modele: Path | None) -> str:
    """Texte JSON d'un modèle, chemins relatifs au dossier où il sera écrit (T7).

    Args:
        dossier_modele : dossier du FUTUR fichier modèle. Il faut le connaître
            avant d'écrire : c'est lui qui fixe les chemins relatifs.
    """
    modele.attribuer_identifiants()
    return json.dumps(_dict_modele(modele, dossier_modele), ensure_ascii=False, indent=2) + "\n"


class _Lecteur:
    """Lecture typée d'un dictionnaire JSON, avec des messages qui nomment la clé.

    Une clé absente prend sa valeur par défaut : un modèle écrit à la main avec
    le strict nécessaire doit s'ouvrir. Une clé de MAUVAIS TYPE est refusée :
    l'ignorer ferait tracer autre chose que ce qui est écrit.
    """

    def __init__(self, objet: dict, ou: str) -> None:
        if not isinstance(objet, dict):
            raise ErreurCourbes(tr("Modèle invalide : {ou} devrait être un objet.").format(ou=ou))
        self.objet = objet
        self.ou = ou

    def _brut(self, cle, defaut):
        return self.objet.get(cle, defaut)

    def texte(self, cle: str, defaut: str = "") -> str:
        valeur = self._brut(cle, defaut)
        if not isinstance(valeur, str):
            raise ErreurCourbes(tr("Modèle invalide : {ou}.{cle} devrait être un texte.").format(ou=self.ou, cle=cle))
        return valeur

    def texte_ou_rien(self, cle: str) -> str | None:
        valeur = self._brut(cle, None)
        if valeur is not None and not isinstance(valeur, str):
            raise ErreurCourbes(tr("Modèle invalide : {ou}.{cle} devrait être un texte.").format(ou=self.ou, cle=cle))
        return valeur

    def booleen(self, cle: str, defaut: bool) -> bool:
        valeur = self._brut(cle, defaut)
        if not isinstance(valeur, bool):
            raise ErreurCourbes(tr("Modèle invalide : {ou}.{cle} devrait valoir true ou false.").format(ou=self.ou, cle=cle))
        return valeur

    def nombre(self, cle: str, defaut: float) -> float:
        valeur = self._brut(cle, defaut)
        if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
            raise ErreurCourbes(tr("Modèle invalide : {ou}.{cle} devrait être un nombre.").format(ou=self.ou, cle=cle))
        return float(valeur)

    def nombre_ou_rien(self, cle: str) -> float | None:
        valeur = self._brut(cle, None)
        if valeur is None:
            return None
        return self.nombre(cle, 0.0)

    def entier(self, cle: str, defaut: int) -> int:
        valeur = self._brut(cle, defaut)
        if isinstance(valeur, bool) or not isinstance(valeur, int):
            raise ErreurCourbes(tr("Modèle invalide : {ou}.{cle} devrait être un entier.").format(ou=self.ou, cle=cle))
        return valeur

    def sous(self, cle: str) -> "_Lecteur":
        return _Lecteur(self._brut(cle, {}), f"{self.ou}.{cle}")

    def liste(self, cle: str) -> list:
        valeur = self._brut(cle, [])
        if not isinstance(valeur, list):
            raise ErreurCourbes(tr("Modèle invalide : {ou}.{cle} devrait être une liste.").format(ou=self.ou, cle=cle))
        return valeur


def octets_modele(modele: Modele, chemin_modele: Path) -> bytes:
    """Octets d'un modèle prêt à être écrit en `chemin_modele` (T7).

    Le chemin de destination est demandé, pas seulement son dossier : c'est
    la seule façon de ne pas se tromper de dossier de référence pour les
    chemins relatifs.
    """
    return modele_vers_texte(modele, Path(chemin_modele).parent).encode("utf-8")


def ouvrir_modele(chemin: Path) -> ModeleOuvert:
    """Lit un fichier modèle ou un export autonome (T7, T8).

    Les chemins relatifs des sources sont résolus depuis le dossier du FICHIER
    MODELE, jamais depuis le dossier courant du programme.

    Raises:
        ErreurCourbes : fichier illisible ou contenu invalide.
    """
    chemin = Path(chemin)
    try:
        texte = chemin.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as erreur:
        raise ErreurCourbes(tr("Modèle illisible : {chemin} ({erreur})").format(chemin=chemin, erreur=erreur)) from erreur
    return texte_vers_modele(texte, chemin.parent)


def _lire_axe(lecteur: _Lecteur) -> Axe:
    return Axe(libelle=lecteur.texte("libelle"), minimum=lecteur.nombre_ou_rien("minimum"),
               maximum=lecteur.nombre_ou_rien("maximum"), log=lecteur.booleen("log", False))


def _lire_axes_y(racine: _Lecteur) -> list[AxeY]:
    """Axes Y du modèle (T12). Formats 1 et 2 : le seul « axe_y » devient y1."""
    if "axes_y" not in racine.objet:
        ancien = _lire_axe(racine.sous("axe_y"))
        return [AxeY(libelle=ancien.libelle, minimum=ancien.minimum,
                     maximum=ancien.maximum, log=ancien.log)]
    axes = []
    for rang, brut in enumerate(racine.liste("axes_y")):
        lecteur = _Lecteur(brut, f"axes_y[{rang}]")
        base = _lire_axe(lecteur)
        axe = AxeY(libelle=base.libelle, minimum=base.minimum, maximum=base.maximum,
                   log=base.log, identifiant=lecteur.texte("id"),
                   cote=lecteur.texte("cote", "gauche"),
                   grille=lecteur.texte("grille", GRILLE_ALIGNEE))
        if axe.grille not in GRILLES_AXE:
            raise ErreurCourbes(tr("Modèle invalide : grille « {grille} » inconnue "
                                   "(axes_y[{rang}]).").format(grille=axe.grille, rang=rang))
        if not axe.identifiant or any(a.identifiant == axe.identifiant for a in axes):
            raise ErreurCourbes(tr("Modèle invalide : identifiant d'axe Y vide ou répété "
                                   "(axes_y[{rang}]).").format(rang=rang))
        if axe.cote not in COTES:
            raise ErreurCourbes(tr("Modèle invalide : côté « {cote} » inconnu "
                                   "(axes_y[{rang}]).").format(cote=axe.cote, rang=rang))
        axes.append(axe)
    if not axes or axes[0].identifiant != AXE_PRINCIPAL:
        raise ErreurCourbes(tr("Modèle invalide : le premier axe Y doit être « {axe} ».").format(axe=AXE_PRINCIPAL))
    if len(axes) > MAX_AXES_Y:
        raise ErreurCourbes(tr("Modèle invalide : {maximum} axes Y au plus.").format(maximum=MAX_AXES_Y))
    return axes


def _lire_graphe(lecteur: _Lecteur, identifiant_defaut: str) -> Graphe:
    """Un graphe (format 5), ou la mise en forme à la racine (formats 1 à 4)."""
    export = lecteur.sous("export")
    graphe = Graphe(
        identifiant=lecteur.texte("id", identifiant_defaut),
        nom=lecteur.texte("nom"),
        titre=lecteur.texte("titre"),
        axe_x=_lire_axe(lecteur.sous("axe_x")),
        axes_y=_lire_axes_y(lecteur),
        grille=lecteur.booleen("grille", True),
        legende=lecteur.booleen("legende", True),
        position_legende=lecteur.texte("position_legende", "best"),
        aligner_zeros=lecteur.booleen("aligner_zeros", True),
        export=ReglagesExport(
            largeur_cm=export.nombre("largeur_cm", 16.0),
            hauteur_cm=export.nombre("hauteur_cm", 10.0),
            dpi=export.entier("dpi", 200),
            csv_separateur=export.texte("csv_separateur", ";"),
            csv_decimale=export.texte("csv_decimale", ","),
        ),
    )
    if graphe.position_legende not in POSITIONS_LEGENDE:
        raise ErreurCourbes(
            tr("Modèle invalide : position de légende « {position_legende} » inconnue.").format(position_legende=graphe.position_legende)
        )
    return graphe


def _lire_ref(lecteur: _Lecteur) -> RefColonne:
    return RefColonne(nom=lecteur.texte("nom"), indice=lecteur.entier("indice", 0))


@dataclass
class ModeleOuvert:
    """Résultat de l'ouverture d'un fichier modèle.

    `tables_integrees` n'est rempli que pour un export autonome (T9) : les
    données viennent alors du fichier lui-même, pas des sources.
    """

    modele: Modele
    tables_integrees: dict[str, Table] = field(default_factory=dict)
    origines: dict[str, dict] = field(default_factory=dict)

    @property
    def autonome(self) -> bool:
        return bool(self.tables_integrees)


def texte_vers_modele(texte: str, dossier_modele: Path | None) -> ModeleOuvert:
    """Lit un modèle (ou un export autonome) depuis son texte JSON (T8).

    Raises:
        ErreurCourbes : JSON invalide, signature absente, version plus récente,
            clé de mauvais type, ou courbe désignant une source inconnue.
    """
    try:
        objet = json.loads(texte)
    except ValueError as erreur:
        raise ErreurCourbes(tr("Le fichier n'est pas un JSON valide ({erreur}).").format(erreur=erreur)) from erreur
    if not isinstance(objet, dict) or objet.get("format") != FORMAT_MODELE:
        raise ErreurCourbes(
            tr("Ce fichier n'est pas un modèle de courbes SimulHub "
               "(signature « {FORMAT_MODELE} » absente).").format(FORMAT_MODELE=FORMAT_MODELE)
        )
    racine = _Lecteur(objet, "modèle")
    version = racine.entier("version_format", 0)
    if version > VERSION_FORMAT:
        raise ErreurCourbes(
            tr("Modèle écrit par une version plus récente de SimulHub (format {version}, "
               "celui-ci lit jusqu'au format {VERSION_FORMAT}).").format(version=version, VERSION_FORMAT=VERSION_FORMAT)
        )

    if "graphes" in objet:
        graphes = []
        for rang, brut in enumerate(racine.liste("graphes")):
            graphe = _lire_graphe(_Lecteur(brut, f"graphes[{rang}]"), GRAPHE_PRINCIPAL)
            if not graphe.identifiant or any(g.identifiant == graphe.identifiant
                                             for g in graphes):
                raise ErreurCourbes(tr("Modèle invalide : identifiant de graphe vide ou "
                                       "répété (graphes[{rang}]).").format(rang=rang))
            graphes.append(graphe)
        if not graphes:
            raise ErreurCourbes(tr("Modèle invalide : aucun graphe."))
    else:
        # Formats 1 à 4 : la mise en forme est à la racine ; c'est le graphe g1.
        graphes = [_lire_graphe(racine, GRAPHE_PRINCIPAL)]
    modele = Modele(graphes=graphes)
    actif = racine.texte("graphe_actif", graphes[0].identifiant)
    modele.actif = actif if modele.graphe(actif) is not None else graphes[0].identifiant
    for rang, brut in enumerate(racine.liste("sources")):
        lecteur = _Lecteur(brut, f"sources[{rang}]")
        identifiant = lecteur.texte("id")
        if not identifiant or modele.source(identifiant) is not None:
            raise ErreurCourbes(tr("Modèle invalide : identifiant de source vide ou répété "
                                   "(sources[{rang}]).").format(rang=rang))
        modele.sources.append(SourceModele(
            identifiant=identifiant,
            chemin=_chemin_depuis_modele(lecteur.texte("chemin"), dossier_modele),
            feuille=lecteur.texte_ou_rien("feuille"),
            separateur=lecteur.texte_ou_rien("separateur"),
            decimale=lecteur.texte_ou_rien("decimale"),
        ))
    for rang, brut in enumerate(racine.liste("courbes")):
        lecteur = _Lecteur(brut, f"courbes[{rang}]")
        # Format 1 : ni « id » ni « nature » ; toutes les courbes sont des
        # colonnes, sans opération. Les valeurs par défaut le traduisent.
        nature = lecteur.texte("nature", NATURE_COLONNES)
        courbe = Courbe(
            identifiant=lecteur.texte("id"),
            nature=nature,
            libelle=lecteur.texte("libelle"),
            visible=lecteur.booleen("visible", True),
            operation=lecteur.texte("operation", OPERATION_AUCUNE),
            methode_derivee=lecteur.texte("methode_derivee", "milieux"),
            cfc=lecteur.nombre_ou_rien("cfc"),
            temps_en_s=lecteur.nombre("temps_en_s", 1.0),
            moyenne_glissante=lecteur.entier("moyenne_glissante", 0),
            remise_a_zero=lecteur.booleen("remise_a_zero", False),
            valeur_absolue=lecteur.booleen("valeur_absolue", False),
            facteur_x=lecteur.nombre("facteur_x", 1.0),
            decalage_x=lecteur.nombre("decalage_x", 0.0),
            facteur_y=lecteur.nombre("facteur_y", 1.0),
            decalage_y=lecteur.nombre("decalage_y", 0.0),
            couleur=lecteur.texte("couleur"),
            style=lecteur.texte("style", "-"),
            epaisseur=lecteur.nombre("epaisseur", 1.5),
            axe=lecteur.texte("axe", AXE_PRINCIPAL),
            graphe=lecteur.texte("graphe", graphes[0].identifiant),
        )
        graphe_courbe = modele.graphe(courbe.graphe)
        if graphe_courbe is None:
            raise ErreurCourbes(tr("Modèle invalide : la courbe {numero} désigne un graphe "
                                   "inconnu (« {graphe} »).").format(numero=rang + 1, graphe=courbe.graphe))
        if graphe_courbe.axe(courbe.axe) is None:
            raise ErreurCourbes(tr("Modèle invalide : la courbe {numero} désigne un axe Y "
                                   "inconnu de son graphe (« {axe} »).").format(numero=rang + 1, axe=courbe.axe))
        if nature == NATURE_COLONNES:
            courbe.source = lecteur.texte("source")
            courbe.x = _lire_ref(lecteur.sous("x"))
            courbe.y = _lire_ref(lecteur.sous("y"))
            if modele.source(courbe.source) is None:
                raise ErreurCourbes(
                    tr("Modèle invalide : la courbe {numero} désigne une source inconnue "
                       "(« {source} »).").format(numero=rang + 1, source=courbe.source)
                )
        elif nature == NATURE_SPECTRE:
            courbe.a = lecteur.texte("a")
            courbe.fft_grandeur = lecteur.texte("fft_grandeur", GRANDEUR_AMPLITUDE)
            courbe.fft_fenetre = lecteur.texte("fft_fenetre", "hann")
            courbe.fft_debut = lecteur.nombre_ou_rien("fft_debut")
            courbe.fft_fin = lecteur.nombre_ou_rien("fft_fin")
            courbe.fft_retrait_moyenne = lecteur.booleen("fft_retrait_moyenne", True)
            if courbe.fft_grandeur not in GRANDEURS_FFT:
                raise ErreurCourbes(tr("Modèle invalide : grandeur de spectre "
                                       "« {fft_grandeur} » inconnue (courbe {numero}).").format(fft_grandeur=courbe.fft_grandeur, numero=rang + 1))
            if courbe.fft_fenetre not in FENETRES_FFT:
                raise ErreurCourbes(tr("Modèle invalide : fenêtre « {fft_fenetre} » "
                                       "inconnue (courbe {numero}).").format(fft_fenetre=courbe.fft_fenetre, numero=rang + 1))
        elif nature in (NATURE_OPERATION, NATURE_CROISEE):
            courbe.a = lecteur.texte("a")
            courbe.b = lecteur.texte("b")
            courbe.operateur = lecteur.texte("operateur", "+")
            if nature == NATURE_OPERATION and courbe.operateur not in OPERATEURS:
                raise ErreurCourbes(
                    tr("Modèle invalide : opérateur « {operateur} » inconnu "
                       "(courbe {numero}).").format(operateur=courbe.operateur, numero=rang + 1)
                )
        else:
            raise ErreurCourbes(tr("Modèle invalide : nature « {nature} » inconnue "
                                   "(courbe {numero}).").format(nature=nature, numero=rang + 1))
        if courbe.operation not in OPERATIONS:
            raise ErreurCourbes(tr("Modèle invalide : opération « {operation} » "
                                   "inconnue (courbe {numero}).").format(operation=courbe.operation, numero=rang + 1))
        if courbe.methode_derivee not in METHODES_DERIVEE:
            raise ErreurCourbes(tr("Modèle invalide : méthode de dérivée "
                                   "« {methode_derivee} » inconnue (courbe {numero}).").format(methode_derivee=courbe.methode_derivee, numero=rang + 1))
        if courbe.moyenne_glissante < 0:
            raise ErreurCourbes(tr("Modèle invalide : moyenne glissante négative "
                                   "(courbe {numero}).").format(numero=rang + 1))
        if courbe.identifiant and modele.courbe(courbe.identifiant) is not None:
            raise ErreurCourbes(tr("Modèle invalide : identifiant de courbe « {identifiant} » "
                                   "répété.").format(identifiant=courbe.identifiant))
        modele.courbes.append(courbe)
    modele.attribuer_identifiants()
    # Les références se vérifient une fois toutes les courbes lues : une courbe
    # peut désigner une courbe écrite plus bas dans le fichier. Les références
    # circulaires, elles, sont signalées au calcul (T10).
    for courbe in modele.courbes:
        for ident in courbe.references():
            if modele.courbe(ident) is None:
                raise ErreurCourbes(
                    tr("Modèle invalide : la courbe « {identifiant} » désigne une "
                       "courbe inconnue (« {ident} »).").format(identifiant=courbe.identifiant, ident=ident)
                )

    ouvert = ModeleOuvert(modele=modele)
    if "donnees" in objet:
        _lire_donnees_integrees(racine.sous("donnees"), modele, ouvert)
    return ouvert


def _lire_donnees_integrees(lecteur: _Lecteur, modele: Modele, ouvert: ModeleOuvert) -> None:
    """Reconstruit les tables d'un export autonome (T9)."""
    for source in modele.sources:
        bloc = lecteur.sous(source.identifiant)
        colonnes = bloc.liste("colonnes")
        noms = []
        series = []
        for rang, brut in enumerate(colonnes):
            colonne = _Lecteur(brut, f"donnees.{source.identifiant}.colonnes[{rang}]")
            noms.append(colonne.texte("nom"))
            valeurs = colonne.liste("valeurs")
            try:
                series.append([math.nan if v is None else float(v) for v in valeurs])
            except (TypeError, ValueError) as erreur:
                raise ErreurCourbes(
                    tr("Modèle invalide : valeurs non numériques dans {ou}.").format(ou=colonne.ou)
                ) from erreur
        longueurs = {len(s) for s in series}
        if len(longueurs) > 1:
            raise ErreurCourbes(
                tr("Modèle invalide : colonnes de longueurs différentes pour la source "
                   "« {identifiant} ».").format(identifiant=source.identifiant)
            )
        nombre = longueurs.pop() if longueurs else 0
        tableau = (np.array(series, dtype=float).T if series
                   else np.empty((nombre, 0), dtype=float))
        ouvert.tables_integrees[source.identifiant] = Table(
            chemin=source.chemin, colonnes=noms, valeurs=tableau,
            encodage="intégré", integree=True,
        )
        origine = bloc._brut("origine", {})
        ouvert.origines[source.identifiant] = origine if isinstance(origine, dict) else {}


def export_autonome_vers_texte(modele: Modele, tables: dict[str, Table],
                               dossier_modele: Path | None) -> str:
    """Modèle + données brutes des colonnes utilisées + empreinte des sources (T9).

    Seules les colonnes réellement utilisées par une courbe sont embarquées,
    et les références des courbes sont renumérotées en conséquence : le
    fichier reste lisible et de taille raisonnable même pour une source de
    plusieurs centaines de colonnes.

    Raises:
        ErreurCourbes : une source utilisée n'est pas chargée, ou une colonne
            ne se résout pas (T4) — on n'exporte pas un tracé incomplet.
    """
    modele.attribuer_identifiants()
    contenu = _dict_modele(modele, dossier_modele)
    donnees = {}
    for rang_source, source in enumerate(modele.sources):
        courbes = [(rang, c) for rang, c in enumerate(modele.courbes)
                   if c.nature == NATURE_COLONNES and c.source == source.identifiant]
        if not courbes:
            # Source sans courbe : on garde sa trace, sans données.
            donnees[source.identifiant] = {"origine": {"chemin": str(source.chemin)},
                                           "colonnes": []}
            continue
        table = tables.get(source.identifiant)
        if table is None:
            raise ErreurCourbes(tr("Export impossible : {fichier} n'est pas chargé.").format(fichier=source.chemin.name))
        utilises: dict[int, int] = {}       # indice dans la table -> indice exporté
        references = {}
        for rang, courbe in courbes:
            for axe in ("x", "y"):
                indice, _ = resoudre_colonne(table, getattr(courbe, axe))
                if indice != INDICE_LIGNE and indice not in utilises:
                    utilises[indice] = len(utilises)
                references[(rang, axe)] = indice
        colonnes = []
        for indice in utilises:
            colonnes.append({
                "nom": table.colonnes[indice],
                "valeurs": [_flottant_ou_rien(v) for v in table.valeurs[:, indice]],
            })
        if table.integree:
            # Ré-export d'un export autonome : l'origine reste celle du fichier
            # d'ORIGINE, pas celle de l'export intermédiaire.
            origine = {"chemin": str(source.chemin), "note": "données reprises d'un export autonome"}
        else:
            origine = {"chemin": str(source.chemin.resolve()), **empreinte_fichier(source.chemin)}
            origine.update({"feuille": table.feuille, "separateur": table.separateur,
                            "decimale": table.decimale, "encodage": table.encodage,
                            "ligne_entete": table.ligne_entete})
        donnees[source.identifiant] = {"origine": origine, "colonnes": colonnes}
        # Renumérotation des références vers les colonnes exportées.
        for (rang, axe), indice in references.items():
            ref = contenu["courbes"][rang][axe]
            if indice == INDICE_LIGNE:
                ref["indice"] = INDICE_LIGNE
            else:
                ref["indice"] = utilises[indice]
                ref["nom"] = table.colonnes[indice]
        # La lecture des données intégrées ne dépend d'aucun réglage de lecture.
        contenu["sources"][rang_source].update({"feuille": None, "separateur": None,
                                                "decimale": None})
    contenu["donnees"] = donnees
    contenu["export_autonome"] = {"date": datetime.now().isoformat(timespec="seconds"),
                                  "version_simulhub_courbes": __version__}
    return json.dumps(contenu, ensure_ascii=False, indent=1) + "\n"


def octets_export_autonome(modele: Modele, tables: dict[str, Table],
                           chemin_export: Path) -> bytes:
    """Octets d'un export autonome destiné à `chemin_export` (T9)."""
    return export_autonome_vers_texte(modele, tables, Path(chemin_export).parent).encode("utf-8")


# =============================================================================
# Export CSV des courbes tracées
# =============================================================================

def octets_csv(series: list[SerieCalculee], separateur: str = ";",
               decimale: str = ",") -> bytes:
    """CSV des séries TRACEES (après filtre et facteurs), deux colonnes par courbe.

    Les courbes n'ont ni la même base de temps ni le même nombre de points :
    elles sont posées côte à côte, les plus courtes complétées par des cases
    vides. C'est la forme qui se relit directement dans un tableur.

    Encodé en UTF-8 avec BOM et fins de ligne CRLF : sans BOM, Excel lit les
    accents des libellés comme du Windows-1252.

    Raises:
        ErreurCourbes : aucune série, ou séparateur et décimale identiques.
    """
    if not series:
        raise ErreurCourbes(tr("Aucune courbe tracée à exporter."))
    if separateur == decimale:
        raise ErreurCourbes(tr("Le séparateur et la décimale du CSV doivent être différents."))
    if separateur not in (";", ",", "\t") or decimale not in (".", ","):
        raise ErreurCourbes(tr("Séparateur ou décimale du CSV non pris en charge."))

    def texte(valeur: float) -> str:
        if not math.isfinite(valeur):
            return ""
        brut = repr(float(valeur))
        return brut.replace(".", ",") if decimale == "," else brut

    tampon = io.StringIO()
    ecrivain = csv.writer(tampon, delimiter=separateur, lineterminator="\r\n")
    entete = []
    for serie in series:
        entete.extend([f"{serie.libelle} [X]", f"{serie.libelle} [Y]"])
    ecrivain.writerow(entete)
    longueur = max(len(s.x) for s in series)
    for rang in range(longueur):
        rangee = []
        for serie in series:
            if rang < len(serie.x):
                rangee.extend([texte(serie.x[rang]), texte(serie.y[rang])])
            else:
                rangee.extend(["", ""])
        ecrivain.writerow(rangee)
    return tampon.getvalue().encode("utf-8-sig")
