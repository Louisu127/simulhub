"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Lire `rad_config.ini` et en produire un objet `Reglages` validé. C'est le seul
endroit du programme qui connaît le format du fichier de configuration et la
syntaxe des variables de chemin.

PLACE DANS L'ARCHITECTURE
-------------------------
Depuis le lot 6b (2026-12-18), ce module vit dans le paquet commun `radcoeur/`
(RC1–RC4) : SimulHub y lit, comme RadEdit, le chemin des .cfg d'OpenRADIOSS
et la chaîne des versions (choix L6-a de Louis). Le fichier lu,
rad_config.ini (et son local), reste dans outils/RadEdit/.

    rad_config.py   <-- CE MODULE : lit le .ini, résout les chemins
    rad_cartes.py       description du langage, lue dans les .cfg d'OpenRADIOSS
    rad_deck.py         lit un .rad, l'associe au catalogue
    rad_gui.py          interface

INVARIANTS
----------
  N1  Ce module ne lit QUE `rad_config.ini`. Il n'ouvre ni `.cfg` ni `.rad`,
      n'importe pas Qt et n'écrit rien.
  N2  Les chemins du `.ini` sont résolus à partir de l'emplacement RÉEL du
      fichier, jamais d'un chemin absolu enregistré. L'installation vit sur un
      disque externe dont la lettre change d'une machine à l'autre.
        {radedit}   dossier contenant rad_config.ini
        {outils}    son parent
        {simulhub}  le parent du précédent
        {disque}    lettre de lecteur réelle, avec les deux-points
  N3  Une configuration invalide fait ÉCHOUER LE DÉMARRAGE avec un message
      clair, plutôt que de laisser le programme fonctionner à moitié. Une
      version de fichier antérieure est refusée explicitement.
  N5  LA BIBLIOTHÈQUE DE CONTACTS EST FACULTATIVE (0.12). Une section
      [contacts] ABSENTE (fichier 0.11 ou antérieur) ne bloque pas le
      démarrage : `Reglages.contacts` vaut None et `motif_contacts` dit
      pourquoi. Une section PRÉSENTE mais mal remplie (base non entière,
      négative, aucun mot-clé de groupe) fait en revanche échouer le démarrage
      (N3) : une base d'identifiants mal lue produirait des identifiants en
      collision, et c'est précisément ce que cette section sert à éviter.
  N6  FICHIER LOCAL DE SURCHARGE (0.13). Si [general] fichier_local est
      renseigné dans le `.ini` livré, ce fichier (un NOM simple, dans le
      dossier du `.ini`) est lu APRÈS le livré, clé par clé. Absent, il n'est
      pas une erreur. Une section qu'il déclare et que le livré n'a pas est
      ignorée et signalée dans `Reglages.avertissements` ; `[general]
      version` et `fichier_local` n'y sont pas lus (le contrôle de version
      porte sur le fichier livré). Même règle que I22 de SimulHub : le livré
      est remplacé par une mise à jour, le local jamais.
  N4  Ce module ne modifie jamais le `.ini`. RadEdit n'a pas encore d'éditeur de
      réglages ; le jour où il en aura un, il devra procéder par édition
      chirurgicale ligne par ligne, comme hub_reglages.py dans SimulHub, sous
      peine de détruire tous les commentaires de ce fichier.

================================================================================
"""

from __future__ import annotations

import configparser
from dataclasses import dataclass, field
from pathlib import Path

from . import DOSSIER_DONNEES
from .rad_cartes import ErreurRadEdit
from .rad_fichier import MODE_DOSSIER_CACHE, MODES_SAUVEGARDE

__version__ = "0.15"  # 0.15 (2026-12-18, lot 6b) : déplacé dans radcoeur/, lit outils/RadEdit/rad_config.ini ; 0.14 : imports vers radcoeur

# Version minimale acceptée du fichier de configuration (N3).
VERSION_INI_MINIMALE = "0.9"

NOM_FICHIER = "rad_config.ini"


class ErreurConfiguration(ErreurRadEdit):
    """Fichier de configuration absent, illisible, incomplet ou périmé."""


@dataclass(frozen=True)
class ReglagesContacts:
    """Section [contacts] de rad_config.ini (0.12), une fois validée.

    Les bases d'identifiants sont celles de l'utilisateur, jamais des valeurs
    du code : RadEdit attribue le premier identifiant libre STRICTEMENT
    supérieur à la base (base 100 -> première surface 101).
    """

    base_id_surf: int
    base_id_grnod: int
    base_id_inter: int
    # Mots-clés proposés pour les surfaces et groupes de nœuds d'une recette,
    # sans identifiant : « /SURF/PART/EXT », « /GRNOD/PART ».
    mots_cles_groupes: tuple[str, ...]
    # None = rad_contacts.json livré à côté des modules.
    bibliotheque: Path | None = None
    # Optionnelle pour préserver les configurations existantes ; espace d’IDs indépendant.
    base_id_grbric: int | None = None


@dataclass
class Reglages:
    """Contenu utile de rad_config.ini, une fois validé et résolu."""

    chemin_ini: Path
    version_radioss: str
    chaine_versions: list[str]
    cfg_radioss: Path
    python: Path
    python_console: Path
    corpus_essai: Path | None
    cartes_moteur: dict[str, list[str]] = field(default_factory=dict)
    police: str = "Consolas"
    taille_police: int = 11
    pas_regle: int = 10
    colonnes_max: int = 100
    grille_colonnes: int = 10
    afficher_fins_de_ligne: bool = False
    afficher_espaces: bool = False
    repli_auto: int = 12
    repli_actif: bool = True
    mode_sauvegarde: str = MODE_DOSSIER_CACHE
    seuil_analyse: int = 40000
    analyse_en_fond: bool = True
    delai_reanalyse: int = 300
    # Bibliothèque de matériaux (0.10). None = fichier livré à côté des
    # modules ; rad_materiaux fournit alors le chemin par défaut.
    lois_materiaux: Path | None = None
    bibliotheque_materiaux: Path | None = None
    # Unités d'entrée proposées quand /BEGIN est illisible (0.11). Tuple vide
    # si la clé est absente ou vide : aucune unité n'est alors proposée, et
    # c'est à l'utilisateur de les saisir (U3 de rad_unites).
    unites_par_defaut: tuple[str, ...] = ()
    # Bibliothèque de contacts (0.12). None si la section [contacts] manque ;
    # `motif_contacts` l'explique alors, pour l'interface (N5).
    contacts: ReglagesContacts | None = None
    motif_contacts: str = ""
    # Fichier local de surcharge (0.13, N6) : déclaré par le livré, qu'il
    # existe ou non ; None sinon. Et les remarques non bloquantes de la fusion.
    chemin_local: Path | None = None
    avertissements: list[str] = field(default_factory=list)


def variables_de_chemin(chemin_ini: Path) -> dict[str, str]:
    """Construit les variables de chemin à partir de l'emplacement du .ini (N2).

    `chemin_ini` doit être un chemin absolu et existant : c'est lui qui définit
    tout le reste. On ne devine rien à partir du répertoire courant, qui dépend
    de la façon dont le programme a été lancé.
    """
    radedit = chemin_ini.resolve().parent
    outils = radedit.parent
    simulhub = outils.parent
    return {
        "{radedit}": str(radedit),
        "{outils}": str(outils),
        "{simulhub}": str(simulhub),
        # `drive` renvoie « E: » sous Windows et une chaîne vide sous Linux.
        "{disque}": radedit.drive or str(radedit.anchor),
    }


def resoudre(valeur: str, variables: dict[str, str]) -> str:
    """Remplace les variables de chemin dans une valeur brute du .ini.

    Le remplacement est littéral, sans expression régulière : une variable
    inconnue reste telle quelle, ce qui la rend visible dans le message d'erreur
    au lieu de disparaître silencieusement.
    """
    resultat = valeur.strip()
    for nom, remplacement in variables.items():
        resultat = resultat.replace(nom, remplacement)
    return resultat


def _liste_de_lignes(valeur: str) -> list[str]:
    """Découpe une valeur multiligne du .ini en éléments, ordre préservé.

    L'ordre est significatif pour la chaîne de versions (C2) : on ne trie pas.
    """
    return [ligne.strip() for ligne in valeur.splitlines() if ligne.strip()]


def _rang_version(version: str) -> tuple[int, ...]:
    """Convertit « 0.2 » en (0, 2) pour comparer deux versions numériquement.

    Une comparaison de chaînes classerait « 0.10 » AVANT « 0.2 », et un fichier
    de configuration pourtant plus récent serait refusé au démarrage. Le piège
    ne se déclencherait qu'à la dixième version, c'est-à-dire longtemps après
    qu'on l'ait oublié.

    Une version illisible donne (-1,) et est donc toujours refusée.
    """
    try:
        return tuple(int(partie) for partie in version.split("."))
    except ValueError:
        return (-1,)


def chemin_fichier_local(chemin_ini: Path, valeur: str) -> Path | None:
    """Fichier local déclaré par `[general] fichier_local` (N6), ou None.

    Raises:
        ErreurConfiguration : la valeur n'est pas un simple nom de fichier.
    """
    valeur = (valeur or "").strip()
    if not valeur:
        return None
    if "/" in valeur or "\\" in valeur or valeur in (".", ".."):
        raise ErreurConfiguration(
            f"[general] fichier_local = « {valeur} » : un simple nom de fichier "
            f"est attendu (il est cherché à côté de {Path(chemin_ini).name})."
        )
    return Path(chemin_ini).resolve().parent / valeur


def _appliquer_fichier_local(lecteur: configparser.ConfigParser,
                             chemin_local: Path) -> list[str]:
    """Fusionne le fichier local dans le lecteur du livré (N6).

    Raises:
        ErreurConfiguration : fichier local illisible (N3 : mieux vaut ne pas
            démarrer que démarrer en ignorant les réglages de l'utilisateur).
    """
    avertissements: list[str] = []
    if not chemin_local.is_file():
        return avertissements
    local = configparser.ConfigParser(interpolation=None)
    local.optionxform = str
    try:
        local.read(chemin_local, encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError) as erreur:
        raise ErreurConfiguration(
            f"Réglages personnels illisibles ({chemin_local.name}) : {erreur}"
        ) from erreur
    for section in local.sections():
        if not lecteur.has_section(section):
            avertissements.append(
                f"{chemin_local.name} : section [{section}] inconnue du fichier "
                f"livré, ignorée.")
            continue
        for cle, valeur in local.items(section, raw=True):
            if section == "general" and cle in ("version", "fichier_local"):
                avertissements.append(
                    f"{chemin_local.name} : [general] {cle} n'est lu que dans "
                    f"le fichier livré, ignoré.")
                continue
            lecteur.set(section, cle, valeur)
    return avertissements


def charger(chemin_ini: Path | None = None,
            chemin_local: Path | None = None) -> Reglages:
    """Lit et valide rad_config.ini.

    Sans argument, lit outils/RadEdit/rad_config.ini (0.15 : le module est
    dans radcoeur/, le fichier reste chez RadEdit et sert aussi à SimulHub),
    quel que soit le répertoire courant.

    `chemin_local` (0.13) remplace le fichier local déclaré par le livré :
    rad_reglages s'en sert pour vérifier un local CANDIDAT avant de l'écrire
    (R4). L'attribut `chemin_local` du résultat reste celui déclaré.

    Lève ErreurConfiguration avec un message utilisable tel quel dans une boîte
    de dialogue (N3).
    """
    if chemin_ini is None:
        # 0.15 (lot 6b) : le module est dans radcoeur/, le .ini reste chez
        # RadEdit, partagé avec SimulHub (radcoeur.DOSSIER_DONNEES, RC3).
        chemin_ini = DOSSIER_DONNEES / NOM_FICHIER
    chemin_ini = Path(chemin_ini)

    if not chemin_ini.is_file():
        raise ErreurConfiguration(f"Fichier de configuration introuvable : {chemin_ini}")

    lecteur = configparser.ConfigParser(
        # Les clés du .ini distinguent la casse pour les alias de cartes moteur.
        interpolation=None,
    )
    lecteur.optionxform = str        # ne pas mettre les clés en minuscules
    try:
        lecteur.read(chemin_ini, encoding="utf-8")
    except configparser.Error as erreur:
        raise ErreurConfiguration(
            f"Fichier de configuration illisible : {erreur}"
        ) from erreur

    # N6 : fichier local de surcharge, lu avant toute interprétation.
    local_declare = None
    if lecteur.has_section("general"):
        local_declare = chemin_fichier_local(
            chemin_ini, lecteur["general"].get("fichier_local", ""))
    avertissements: list[str] = []
    a_lire = chemin_local if chemin_local is not None else local_declare
    if local_declare is not None and a_lire is not None:
        avertissements = _appliquer_fichier_local(lecteur, Path(a_lire))

    for section in ("general", "chemins", "versions"):
        if not lecteur.has_section(section):
            raise ErreurConfiguration(
                f"Section [{section}] absente de {chemin_ini.name}."
            )

    version = lecteur["general"].get("version", "").strip()
    if _rang_version(version) < _rang_version(VERSION_INI_MINIMALE):
        raise ErreurConfiguration(
            f"{chemin_ini.name} est en version « {version or 'inconnue'} », "
            f"or RadEdit demande au moins {VERSION_INI_MINIMALE}. "
            "Reprendre le fichier livré avec cette version plutôt que de le compléter."
        )

    variables = variables_de_chemin(chemin_ini)

    chaine = _liste_de_lignes(lecteur["versions"].get("chaine", ""))
    if not chaine:
        raise ErreurConfiguration(
            "La chaîne de versions est vide dans [versions]. "
            "Sans elle, aucune description de carte ne peut être retrouvée."
        )

    version_radioss = lecteur["general"].get("version_radioss", "").strip()
    if version_radioss not in chaine:
        raise ErreurConfiguration(
            f"version_radioss = « {version_radioss} » ne figure pas dans la chaîne "
            f"déclarée en [versions]. Versions connues : {', '.join(chaine)}."
        )

    chemins = lecteur["chemins"]
    # Le contrôle porte sur la chaîne BRUTE : Path("") vaut Path("."), qui
    # passerait un contrôle fait après conversion et donnerait un chemin
    # pointant sur le répertoire courant.
    cfg_brut = resoudre(chemins.get("cfg_radioss", ""), variables)
    if not cfg_brut:
        raise ErreurConfiguration(
            "cfg_radioss n'est pas renseigné dans [chemins]. RadEdit a besoin du "
            "dossier config\\CFG de l'installation OpenRADIOSS pour connaître les "
            "cartes."
        )
    cfg = Path(cfg_brut)

    corpus_brut = resoudre(chemins.get("corpus_essai", ""), variables)
    corpus = Path(corpus_brut) if corpus_brut else None

    # Cartes du moteur : une clé par carte, les alias séparés par des virgules.
    cartes_moteur: dict[str, list[str]] = {}
    if lecteur.has_section("cartes_moteur"):
        for cle, valeur in lecteur["cartes_moteur"].items():
            alias = [a.strip().upper() for a in valeur.split(",") if a.strip()]
            if alias:
                cartes_moteur[cle.strip().upper()] = alias

    affichage = lecteur["affichage"] if lecteur.has_section("affichage") else {}

    def entier(cle: str, defaut: int) -> int:
        """Lit un entier, en refusant une valeur illisible plutôt qu'en la devinant."""
        brut = str(affichage.get(cle, defaut)).strip()
        try:
            return int(brut)
        except ValueError as erreur:
            raise ErreurConfiguration(
                f"[affichage] {cle} = « {brut} » n'est pas un nombre entier."
            ) from erreur

    # Mode de sauvegarde : une valeur inconnue est REFUSÉE plutôt que ramenée
    # au défaut. Une faute de frappe sur « aucune » ne doit pas se solder par
    # des sauvegardes qu'on croyait désactivées, ni l'inverse.
    fichiers = lecteur["fichiers"] if lecteur.has_section("fichiers") else {}
    mode_sauvegarde = str(
        fichiers.get("mode_sauvegarde", MODE_DOSSIER_CACHE)
    ).strip().lower()
    if mode_sauvegarde not in MODES_SAUVEGARDE:
        raise ErreurConfiguration(
            f"[fichiers] mode_sauvegarde = « {mode_sauvegarde} » n'est pas "
            f"reconnu. Valeurs possibles : {', '.join(MODES_SAUVEGARDE)}."
        )

    # Chemins de la bibliothèque de matériaux : facultatifs. Vides, ils
    # désignent les fichiers livrés à côté des modules. Renseignés, ils
    # permettent de partager une bibliothèque entre plusieurs installations.
    # Trois codes attendus : masse, longueur, temps. Toute autre longueur est
    # ignorée plutôt que complétée — proposer « Mg mm » complété d'un « s »
    # supposé serait exactement la supposition que U3 interdit. Les codes ne
    # sont pas validés ici : c'est rad_unites qui sait le faire, et il le fera
    # au moment de s'en servir, avec un message utilisable.
    unites_brut = tuple(lecteur["general"].get("unites_par_defaut", "").split())
    if len(unites_brut) != 3:
        unites_brut = ()

    contacts, motif_contacts = _lire_contacts(lecteur, chemins, variables)

    lois_brut = resoudre(chemins.get("lois_materiaux", ""), variables)
    biblio_brut = resoudre(chemins.get("bibliotheque_materiaux", ""), variables)

    return Reglages(
        chemin_ini=chemin_ini,
        version_radioss=version_radioss,
        chaine_versions=chaine,
        cfg_radioss=cfg,
        python=Path(resoudre(chemins.get("python", ""), variables)),
        python_console=Path(resoudre(chemins.get("python_console", ""), variables)),
        corpus_essai=corpus,
        cartes_moteur=cartes_moteur,
        police=str(affichage.get("police", "Consolas")).strip() or "Consolas",
        taille_police=entier("taille_police", 11),
        pas_regle=entier("pas_regle", 10),
        colonnes_max=entier("colonnes_max", 100),
        grille_colonnes=entier("grille_colonnes", 10),
        afficher_fins_de_ligne=str(
            affichage.get("afficher_fins_de_ligne", "non")
        ).strip().lower() in ("oui", "yes", "true", "1"),
        afficher_espaces=str(
            affichage.get("afficher_espaces", "non")
        ).strip().lower() in ("oui", "yes", "true", "1"),
        repli_auto=entier("repli_auto", 12),
        # Un réglage oui/non : tout ce qui n'est pas explicitement « non » vaut
        # oui, pour qu'une faute de frappe ne désactive pas silencieusement une
        # fonctionnalité.
        repli_actif=str(affichage.get("repli_actif", "oui")).strip().lower()
        not in ("non", "no", "false", "0"),
        mode_sauvegarde=mode_sauvegarde,
        seuil_analyse=entier("seuil_analyse", 40000),
        delai_reanalyse=entier("delai_reanalyse", 300),
        analyse_en_fond=str(affichage.get("analyse_en_fond", "oui")).strip().lower()
        not in ("non", "no", "false", "0"),
        lois_materiaux=Path(lois_brut) if lois_brut else None,
        bibliotheque_materiaux=Path(biblio_brut) if biblio_brut else None,
        unites_par_defaut=unites_brut,
        contacts=contacts,
        motif_contacts=motif_contacts,
        chemin_local=local_declare,
        avertissements=avertissements,
    )


def _lire_contacts(lecteur, chemins, variables) -> tuple[ReglagesContacts | None, str]:
    """Lit la section [contacts] (N5). Retourne (réglages, motif d'absence).

    Section absente : (None, motif). Section présente mais invalide :
    ErreurConfiguration (N3), avec la clé fautive dans le message.
    """
    if not lecteur.has_section("contacts"):
        return None, (
            "La section [contacts] est absente de rad_config.ini (fichier "
            "antérieur à la 0.12). La bibliothèque de contacts est désactivée ; "
            "reprendre la section depuis le rad_config.ini livré pour l'activer."
        )
    section = lecteur["contacts"]

    def base(cle: str) -> int:
        brut = str(section.get(cle, "")).strip()
        try:
            valeur = int(brut)
        except ValueError:
            raise ErreurConfiguration(
                f"[contacts] {cle} = « {brut} » n'est pas un nombre entier."
            ) from None
        if valeur < 0:
            raise ErreurConfiguration(
                f"[contacts] {cle} = {valeur} : une base d'identifiants ne peut "
                "pas être négative."
            )
        return valeur

    mots_cles = tuple(
        "/" + m.strip().strip("/").upper()
        for m in _liste_de_lignes(section.get("mots_cles_groupes", ""))
    )
    if not mots_cles:
        raise ErreurConfiguration(
            "[contacts] mots_cles_groupes est vide : au moins un mot-clé de "
            "surface ou de groupe de nœuds est nécessaire (ex. /SURF/PART/EXT)."
        )
    for mot_cle in mots_cles:
        premier = mot_cle.split("/")[1]
        if premier not in ("SURF", "GRNOD", "GRBRIC"):
            raise ErreurConfiguration(
                f"[contacts] mots_cles_groupes : « {mot_cle} » n'est ni une "
                "surface (/SURF/...), ni un groupe de nœuds (/GRNOD/...), ni un groupe de solides (/GRBRIC/...)."
            )
        if premier == "GRBRIC" and mot_cle != "/GRBRIC/PART":
            raise ErreurConfiguration(f"[contacts] {mot_cle} : une recette utilise des identifiants de pièces ; utiliser /GRBRIC/PART.")
        if any(s.strip().isdigit() for s in mot_cle.split("/")[1:]):
            raise ErreurConfiguration(
                f"[contacts] mots_cles_groupes : « {mot_cle} » contient un "
                "identifiant. Écrire le mot-clé sans identifiant : RadEdit "
                "l'ajoute lui-même."
            )

    # Un ancien .ini conserve ses bases ; le groupe de solides est également proposé.
    if "/GRBRIC/PART" not in mots_cles:
        mots_cles += ("/GRBRIC/PART",)
    biblio_brut = resoudre(chemins.get("bibliotheque_contacts", ""), variables)
    return ReglagesContacts(
        base_id_surf=base("base_id_surf"),
        base_id_grnod=base("base_id_grnod"),
        base_id_inter=base("base_id_inter"),
        mots_cles_groupes=mots_cles,
        base_id_grbric=base("base_id_grbric") if "base_id_grbric" in section else None,
        bibliotheque=Path(biblio_brut) if biblio_brut else None,
    ), ""

