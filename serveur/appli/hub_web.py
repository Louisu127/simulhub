# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_web.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.6 (2026-12-16 : interface traduisible, Z11 ; choix de la langue dans Réglages ;
          erreurs d'envoi de nouveau affichées quand un autre fichier passe) ;
          1.5 (2026-12-16 : hub_vue3d importé du paquet commun vue3d/, sans autre changement) ;
          1.4 (2026-12-14 : assistant d'installation de PrePoMax dans Réglages, Z10) ;
          1.3 (rangé dans serveur/appli/, imports « from coeur import … ») ; avant : 1.2 (2026-12-14) — version serveur, lots 3 à 6, et 8 (page Courbes) ;
          1.2 : bouton « Envoyer » réparé (il ne soumettait rien)
================================================================================

ROLE DU MODULE
--------------
L'appli web de SimulHub serveur, écrite avec trame (Kitware) : une page
servie par un serveur Python, des widgets Vuetify, un état partagé entre le
serveur et le navigateur. Équivalent serveur de hub_gui (bureau, Qt).

Pages (rail à gauche, comme la piste D du bureau) :
    Études    arbre projets/études, page d'une étude : phases, fichiers,
              statuts, commentaires, lancement et suivi des calculs, envoi
              de fichiers, export zip ;
    Calculs   tous les travaux, arrêt, enchaînements proposés ;
    Courbes   tracés de courbes (.csv, .xlsx, .courbes.json), comme l'assistant
              du bureau : page dans hub_web_courbes (lot 8, version 1.1) ;
    Vue 3D    un .vtkhdf (vue3d/hub_vue3d, commun avec le bureau), rendu dans le navigateur (vtk.js) ;
    Texte     lecture d'un listing ou d'un .rad, sans modification ;
    Réglages  préférences du serveur, informations, et (1.4) installation
              de PrePoMax depuis son zip (hub_service_prepomax).

Lancement (dans le conteneur, voir serveur/docker/simulhub/demarrer.sh) :
    cd /opt/simulhub && python -m serveur.appli.hub_web --server --host 0.0.0.0 --port 8080
Le .ini lu est $SIMULHUB_INI (défaut /donnees/hub_config_serveur.ini).
L'appli n'a PAS de mot de passe : elle n'est jamais publiée directement,
seul le proxy Caddy (port 7070, mot de passe) l'est (D8).

PLACE DANS L'ARCHITECTURE
-------------------------
Couche d'affichage seule. Toute décision est dans hub_service (et, au-delà,
dans le cœur commun). Les seuls traitements ici sont la mise en page, la
boucle de rafraîchissement et les trois routes HTTP (envoi, téléchargement,
export), qui délèguent elles aussi à hub_service.

INVARIANTS
----------
Z1  Aucun accès disque direct hors hub_service, sauf la lecture d'un fichier
    déjà contrôlé par hub_service.verifier_chemin (téléchargement, page
    Texte). Jamais d'écriture.
Z2  Toute erreur d'une action est montrée à l'utilisateur (bandeau), jamais
    avalée. Une exception inattendue dans un gestionnaire est elle aussi
    montrée, avec son type.
Z3  L'état d'un calcul est relu chaque seconde par une boucle asynchrone
    (hub_travaux est sans rappel vers trame) : aucun fil de calcul ne touche
    l'état trame.
Z4  Un lien « lien:/... » (adresse qui commence par « / ») ouvre une page de
    CETTE appli (Courbes, Vue 3D, Texte). Un lien « lien:@nom/... » ou « lien:http... »
    ouvre un nouvel onglet, depuis le navigateur (clic direct, pour ne pas
    être bloqué comme fenêtre surgissante).
Z5  LIMITE CONNUE, voulue pour un seul utilisateur : l'état trame est commun
    à tous les onglets ouverts sur l'appli. Deux onglets affichent la même
    chose et se suivent.
Z10 (1.4) Le zip de PrePoMax est reçu par la route POST /prepomax et
    confié à hub_service_prepomax (réception plafonnée, contrôle, extraction,
    bascule) : hub_web n'écrit toujours rien lui-même (Z1). L'installation
    tourne hors de la boucle (asyncio.to_thread) ; son résultat arrive par
    l'état, comme celui de l'envoi de fichiers.
Z11 (1.6) Tout texte affiché passe par tr() (coeur/hub_langue), texte
    français en littéral. La langue (préférence « langue ») est installée
    dans _demarrer(), AVANT la mise en page, construite à l'import : changer
    de langue demande donc un redémarrage du serveur. Les expressions
    {{ … }} de Vue restent dans le texte traduit (contrôlé par LG6). Un
    libellé calculé dans le navigateur se traduit par _js(). Jamais tr() sur
    une valeur d'état (statut, clé de page) : seul l'affichage est traduit.
================================================================================
"""

from __future__ import annotations

import asyncio
import os
import string
import traceback
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from aiohttp import web
from trame.app import get_server
from trame.ui.vuetify3 import SinglePageWithDrawerLayout
from trame.widgets import html
from trame.widgets import vuetify3 as v3

from coeur import hub_echange, hub_langue
from coeur.hub_langue import tr
from serveur.appli import hub_service as service
from serveur.appli import hub_service_prepomax as prepomax
from serveur.appli import hub_web_courbes as web_courbes
from coeur.hub_core import ErreurSimulHub, charger_configuration
from coeur.hub_etat import LIBELLES_STATUTS, libelle_statut
from coeur.hub_reglages import lire_preferences
from coeur.hub_travaux import EN_COURS

__version__ = "1.6"

INI = Path(os.environ.get("SIMULHUB_INI", "/donnees/hub_config_serveur.ini"))
INI_LIVRE = Path(__file__).resolve().parents[2] / "hub_config_serveur.ini"  # racine, au-dessus de serveur/appli/
# Catalogues de traduction (Z11) : <racine>/langues/<code>/LC_MESSAGES/simulhub.po
DOSSIER_LANGUES = Path(__file__).resolve().parents[2] / "langues"
LIMITE_TEXTE = 2 * 1024 * 1024        # page Texte : 2 derniers Mo au plus
COULEURS_STATUT = {"a_faire": "grey", "en_cours": "blue", "fait": "green",
                   "a_refaire": "orange"}

server = get_server(client_type="vue3")
state, ctrl = server.state, server.controller


# =============================================================================
# Chargement (une fois, au démarrage)
# =============================================================================

class Contexte:
    """Objets du serveur, créés au démarrage."""
    config = None
    reglages = None
    preferences = None
    gestionnaire = None
    vue3d = None                       # hub_vue3d.Vue3D, créée à la demande
    catalogue = None                   # hub_langue.Catalogue en service (Z11)
    langue_demarrage = "fr"            # langue lue au démarrage (Z11)
    demandes: dict[str, tuple[str, float, str]] = {}   # id -> (outil, échéance, nom)
    derniers_statuts: dict[str, str] = {}


ctx = Contexte()


def _demarrer() -> str:
    """Charge .ini, réglages, préférences et gestionnaire. Rend une erreur ou ""."""
    try:
        ctx.config = charger_configuration(INI)
        ctx.reglages = service.lire_reglages_serveur(INI)
        ctx.preferences = lire_preferences(INI)
        # Z11 : la langue est installée AVANT la mise en page (construite
        # plus bas, à l'import du module) : sinon les titres resteraient en
        # français. Un problème de catalogue n'empêche pas de démarrer (LG5).
        ctx.catalogue = hub_langue.charger(DOSSIER_LANGUES, "simulhub",
                                           ctx.preferences.get("langue"))
        hub_langue.installer(ctx.catalogue)
        ctx.langue_demarrage = ctx.preferences.get("langue")
        ctx.gestionnaire = service.creer_gestionnaire(ctx.config, ctx.reglages, ctx.preferences)
    except ErreurSimulHub as erreur:
        return tr("Configuration inutilisable ({ini}) : {erreur}").format(ini=INI, erreur=erreur)
    except OSError as erreur:
        return tr("Démarrage impossible : {erreur}").format(erreur=erreur)
    return ""


state.trame__title = "SimulHub"
state.erreur_fatale = _demarrer()
state.alertes = [a for a in (
    service.avertissement_version_ini(INI, INI_LIVRE) if not state.erreur_fatale else "",
    ctx.preferences.message if ctx.preferences else "",
    ctx.gestionnaire.alerte if ctx.gestionnaire else "",
    " ; ".join(ctx.catalogue.messages) if ctx.catalogue else "",
) if a]

state.page = "etudes"
state.arbre = []
state.anomalies = []
state.etude_choisie = ""
state.url_envoi = ""
state.vue = None
state.travail = {}
state.travaux = []
state.message = ""
state.message_couleur = "info"
state.message_visible = False
state.lien_message = ""
state.couleurs_statut = COULEURS_STATUT
state.statuts = [{"title": libelle_statut(v), "value": v} for v in LIBELLES_STATUTS]
state.nouveau_projet = ""
state.nouvelle_etude = ""
state.projet_pour_etude = None
state.projets_choix = []
# Dialogue de statut
state.dlg_statut = False
state.dlg_phase = ""
state.dlg_phase_libelle = ""
state.dlg_statut_valeur = "a_faire"
state.dlg_commentaire = ""
state.dlg_aval = True
state.dlg_aval_liste = []
# Dialogue d'écrasement (Q7)
state.dlg_ecraser = False
state.dlg_ecraser_phase = ""
state.dlg_ecraser_liste = []
# Commentaire d'étude
state.commentaire_etude = ""
# Page Texte
state.texte_nom = ""
state.texte_contenu = ""
state.texte_note = ""
state.texte_url = ""
# Vue 3D
state.v3d = {}
state.v3d_pas = 0
state.v3d_champ = ""
state.v3d_eroder = True
state.v3d_axe = ""
state.v3d_position = 0.5
state.v3d_inverser = False
state.v3d_pieces_masquees = []
state.v3d_plage_figee = False
state.v3d_min = 0.0
state.v3d_max = 1.0
state.v3d_disponible = True
# Réglages
for _cle in service.PREFERENCES_SERVEUR:
    setattr(state, f"pref_{_cle}", None)
state.phases_a_choix = []
state.infos = {}
# Assistant PrePoMax (Z10)
state.prepomax = {}
state.dlg_prepomax = False
state.prepomax_en_cours = False
state.prepomax_resultat = ""
state.prepomax_resultat_couleur = "info"


# =============================================================================
# Messages (Z2)
# =============================================================================

def _js(gabarit: str, **expressions: str) -> str:
    """Expression JavaScript tirée d'un texte traduit à champs {nom}.

    Chaque champ est remplacé par une expression JS (évaluée par la page), le
    reste devient des chaînes JS sûres :
        _js(tr("Outil pour « {phase} »"), phase="ph.libelle")
        -> "Outil pour « " + ph.libelle + " »"
    C'est ce qui permet de traduire un libellé calculé dans le navigateur.
    """
    morceaux = []
    for litteral, nom, _spec, _conv in string.Formatter().parse(gabarit):
        if litteral:
            morceaux.append(_js_chaine(litteral))
        if nom is not None:
            morceaux.append(f"({expressions[nom]})")
    return " + ".join(morceaux) or "''"


def _js_chaine(texte: str) -> str:
    """Chaîne JavaScript entre apostrophes, sans aucun guillemet double.

    Les expressions sont écrites par trame DANS un attribut HTML délimité
    par des guillemets doubles (:items="…") : un « " » y couperait
    l'attribut et casserait toute la page (erreur JS, page blanche).
    """
    return "'" + (texte.replace("\\", "\\\\").replace("'", "\\'")
                  .replace('"', "\\x22").replace("\n", "\\n")) + "'"


def _js_choix(choix: list[tuple[str, str]]) -> str:
    """Liste JS [{title, value}] pour un VSelect, titres traduits (Z11)."""
    return "[" + ", ".join(f"{{title: {_js_chaine(titre)}, value: {_js_chaine(valeur)}}}"
                           for titre, valeur in choix) + "]"


def _dire(texte: str, couleur: str = "info", lien: str = "") -> None:
    state.message = texte
    state.message_couleur = couleur
    state.lien_message = lien
    state.message_visible = True


def _protege(fonction):
    """Z2 : toute erreur d'un gestionnaire est montrée, jamais avalée."""
    def enveloppe(*args, **kwargs):
        try:
            return fonction(*args, **kwargs)
        except (service.ErreurService, ErreurSimulHub, hub_echange.ErreurEchange,
                prepomax.ErreurPrepomax) as erreur:
            _dire(str(erreur), "error")
        except Exception as erreur:   # noqa: BLE001 — Z2
            traceback.print_exc()
            _dire(tr("Erreur inattendue ({type}) : {erreur}").format(
                type=erreur.__class__.__name__, erreur=erreur), "error")
    enveloppe.__name__ = fonction.__name__
    return enveloppe


# =============================================================================
# Arbre et étude
# =============================================================================

def _rafraichir_arbre() -> None:
    projets, journal = service.arborescence(ctx.config)
    state.arbre = [{"nom": p.nom, "chemin": str(p.chemin),
                    "etudes": [{"nom": e.nom, "chemin": str(e.chemin)} for e in p.etudes]}
                   for p in projets]
    state.projets_choix = [{"title": p.nom, "value": str(p.chemin)} for p in projets]
    state.anomalies = journal
    if state.etude_choisie:
        etude = service.trouver_etude(projets, state.etude_choisie)
        state.vue = _enrichir(service.vue_etude(etude, ctx.config, ctx.gestionnaire.choix_outils)) \
            if etude else None
        if etude is None:
            state.etude_choisie = ""


def _url_telechargement(chemin: str) -> str:
    return "/telecharger?chemin=" + quote(chemin, safe="")


def _enrichir(vue: dict) -> dict:
    """Ajoute les adresses calculées côté serveur (téléchargement, liens Z4)."""
    def fichier(f: dict) -> dict:
        f["url_telecharger"] = _url_telechargement(f["chemin"])
        f["url_externe"] = ""
        if f["action"] == hub_echange.ACTION_LIEN and not f["cible"].startswith("/"):
            # Z4 : {hote} reste à remplacer par le navigateur.
            f["url_externe"] = service.adresse_lien(
                hub_echange.Action(f["action"], f["cible"]), f["chemin"], ctx.reglages, "{hote}")
        return f
    for branche in vue["branches"]:
        for phase in branche["phases"]:
            phase["entrees"] = [fichier(f) for f in phase["entrees"]]
            phase["sorties"] = [fichier(f) for f in phase["sorties"]]
            phase["nombre"] = len(phase["entrees"]) + len(phase["sorties"])
    vue["hors_phase"] = [fichier(f) for f in vue["hors_phase"]]
    return vue


@_protege
def choisir_etude(chemin: str) -> None:
    state.etude_choisie = chemin
    state.url_envoi = "/envoyer?etude=" + quote(chemin, safe="")
    state.page = "etudes"
    _rafraichir_arbre()
    _rafraichir_travaux(force=True)


@_protege
def actualiser() -> None:
    _rafraichir_arbre()
    _dire(tr("Liste actualisée."), "success")


@_protege
def creer_projet() -> None:
    chemin = service.nouveau_projet(state.nouveau_projet, ctx.config)
    state.nouveau_projet = ""
    _rafraichir_arbre()
    _dire(tr("Projet créé : {nom}").format(nom=chemin.name), "success")


@_protege
def creer_etude() -> None:
    if not state.projet_pour_etude:
        raise service.ErreurService(tr("Choisissez d'abord le projet."))
    chemin = service.nouvelle_etude(state.nouvelle_etude, state.projet_pour_etude, ctx.config)
    state.nouvelle_etude = ""
    choisir_etude(str(chemin))
    _dire(tr("Étude créée : {nom}").format(nom=chemin.name), "success")


# --- fichiers ---------------------------------------------------------------------

@_protege
def ouvrir_fichier(fichier: dict) -> None:
    """Clic sur le bouton d'action d'un fichier (S4, Z4)."""
    action, cible, chemin = fichier["action"], fichier["cible"], fichier["chemin"]
    if action == hub_echange.ACTION_ECHANGE:
        identifiant = service.demander_ouverture(cible, chemin, ctx.config, ctx.reglages)
        echeance = asyncio.get_event_loop().time() + ctx.reglages.delai_reponse_echange
        ctx.demandes[identifiant] = (cible, echeance, Path(chemin).name)
        outil = ctx.config.outils.get(cible)
        _dire(tr("Demande envoyée à {outil}…").format(outil=outil.libelle if outil else cible), "info")
    elif action == hub_echange.ACTION_LIEN and cible.startswith("/"):
        _ouvrir_page_interne(service.adresse_lien(
            hub_echange.Action(action, cible), chemin, ctx.reglages, ""))
    # Liens externes et téléchargements : faits par le navigateur (href).


def _ouvrir_page_interne(adresse: str) -> None:
    """Z4 : « /vue3d?fichier=... », « /texte?fichier=... » ou « /courbes?fichier=... »."""
    morceaux = urlsplit(adresse)
    fichier = parse_qs(morceaux.query).get("fichier", [""])[0]
    page = morceaux.path.strip("/")
    if page == "vue3d":
        ouvrir_vue3d(fichier)
    elif page == "texte":
        ouvrir_texte(fichier)
    elif page == "courbes":
        web_courbes.ouvrir(fichier)
    else:
        raise service.ErreurService(tr("Page inconnue : {adresse}").format(adresse=adresse))


@_protege
def ouvrir_texte(chemin: str) -> None:
    resolu = service.verifier_chemin(chemin, ctx.config)       # Z1
    taille = resolu.stat().st_size
    with open(resolu, "rb") as flux:
        if taille > LIMITE_TEXTE:
            flux.seek(taille - LIMITE_TEXTE)
        contenu = flux.read()
    state.texte_nom = resolu.name
    state.texte_contenu = contenu.decode("utf-8", errors="replace")
    state.texte_note = (tr("Fichier de {taille} : seuls les {limite} de la fin sont affichés.")
                        .format(taille=service.taille_lisible(taille),
                                limite=service.taille_lisible(LIMITE_TEXTE))
                        if taille > LIMITE_TEXTE else "")
    state.texte_url = _url_telechargement(str(resolu))
    state.page = "texte"


# --- statuts et commentaires --------------------------------------------------------

@_protege
def ouvrir_dialogue_statut(phase: dict) -> None:
    state.dlg_phase = phase["identifiant"]
    state.dlg_phase_libelle = phase["libelle"]
    state.dlg_statut_valeur = phase["statut"] or "a_faire"
    state.dlg_commentaire = ""
    state.dlg_aval = True
    state.dlg_aval_liste = service.aval_concerne(Path(state.etude_choisie), phase["identifiant"],
                                                 ctx.config)
    state.dlg_statut = True


@_protege
def valider_statut() -> None:
    modifiees = service.definir_statut(Path(state.etude_choisie), state.dlg_phase,
                                       state.dlg_statut_valeur, ctx.config,
                                       state.dlg_commentaire, state.dlg_aval)
    state.dlg_statut = False
    _rafraichir_arbre()
    if modifiees:
        _dire(tr("Statut enregistré ; à refaire aussi : {phases}.").format(
            phases=", ".join(ctx.config.libelle_phase(p) for p in modifiees)), "success")
    else:
        _dire(tr("Statut enregistré."), "success")


@_protege
def ajouter_commentaire_etude() -> None:
    service.ajouter_commentaire(Path(state.etude_choisie), ctx.config, state.commentaire_etude)
    state.commentaire_etude = ""
    _rafraichir_arbre()


@_protege
def exporter_etude() -> None:
    archive = service.exporter(state.etude_choisie, ctx.config, ctx.reglages)
    _dire(tr("Archive prête : {nom}").format(nom=archive.name), "success",
          "/export?chemin=" + quote(str(archive), safe=""))


# --- calculs ---------------------------------------------------------------------------

@_protege
def lancer(phase: str, confirme: bool = False) -> None:
    resultat, menaces = service.lancer_phase(ctx.gestionnaire, ctx.config, state.etude_choisie,
                                             phase, confirme)
    if resultat == "menaces":
        state.dlg_ecraser_phase = phase
        state.dlg_ecraser_liste = menaces
        state.dlg_ecraser = True
        return
    state.dlg_ecraser = False
    _dire(tr("« {phase} » lancé.").format(phase=ctx.config.libelle_phase(phase)), "success")
    _rafraichir_travaux(force=True)


@_protege
def arreter(identifiant: str) -> None:
    if ctx.gestionnaire.arreter(Path(identifiant)):
        _dire(tr("Arrêt demandé."), "warning")


@_protege
def enchainer(identifiant: str) -> None:
    ctx.gestionnaire.enchainer(Path(identifiant))
    _rafraichir_travaux(force=True)


@_protege
def refuser_enchainement(identifiant: str) -> None:
    ctx.gestionnaire.refuser_enchainement(Path(identifiant))
    _rafraichir_travaux(force=True)


@_protege
def oublier(identifiant: str) -> None:
    ctx.gestionnaire.oublier(Path(identifiant))
    _rafraichir_travaux(force=True)


def _rafraichir_travaux(force: bool = False) -> None:
    """Z3 : relit l'état des travaux ; rescanne l'étude d'un travail fini."""
    instantane = ctx.gestionnaire.instantane()
    travaux = [service.decrire_travail(e, lignes=0) for e in instantane]
    fini_ici = False
    for etat in instantane:
        avant = ctx.derniers_statuts.get(etat.identifiant)
        if avant == EN_COURS and etat.statut != EN_COURS:
            if etat.identifiant == state.etude_choisie:
                fini_ici = True
            couleur = "success" if etat.statut == "termine" else "error"
            libelle = service.libelle_travail(etat.statut)
            _dire(f"{etat.nom_etude} : {etat.libelle} — {libelle}"
                  f"{' : ' + etat.message if etat.message else ''}", couleur)
        ctx.derniers_statuts[etat.identifiant] = etat.statut
    if force or travaux != state.travaux:
        state.travaux = travaux
    if state.etude_choisie:
        travail = service.decrire_travail(ctx.gestionnaire.etat(Path(state.etude_choisie)))
        if force or travail != state.travail:
            state.travail = travail
    if fini_ici:
        _rafraichir_arbre()


def _relever_reponses() -> None:
    """Réponses de la boîte aux lettres (X4) et délais dépassés."""
    maintenant = asyncio.get_event_loop().time()
    for identifiant, (outil, echeance, nom) in list(ctx.demandes.items()):
        reponse = hub_echange.lire_reponse(ctx.reglages.dossier_echange, outil, identifiant)
        libelle = ctx.config.outils[outil].libelle if outil in ctx.config.outils else outil
        if reponse is not None:
            del ctx.demandes[identifiant]
            if reponse.statut == hub_echange.STATUT_OUVERT:
                lien = ctx.reglages.adresses.get(outil, "")
                _dire(tr("{nom} est ouvert dans {outil}.").format(nom=nom, outil=libelle),
                      "success", lien)
            else:
                _dire(tr("{outil} a refusé : {message}").format(outil=libelle, message=reponse.message),
                      "error")
        elif maintenant > echeance:
            del ctx.demandes[identifiant]
            hub_echange.retirer_demande(ctx.reglages.dossier_echange, outil, identifiant)
            _dire(tr("{outil} ne répond pas (conteneur arrêté ?). Demande retirée.").format(outil=libelle),
                  "error")


async def _boucle() -> None:
    """Z3 : une passe par seconde, toute erreur montrée sans arrêter la boucle."""
    while True:
        await asyncio.sleep(1.0)
        try:
            with state:
                _rafraichir_travaux()
                _relever_reponses()
        except Exception as erreur:   # noqa: BLE001 — Z2
            traceback.print_exc()
            with state:
                _dire(tr("Erreur du suivi ({type}) : {erreur}").format(
                    type=erreur.__class__.__name__, erreur=erreur), "error")


@ctrl.add("on_server_ready")
def _au_demarrage(**_):
    if not state.erreur_fatale:
        asyncio.get_event_loop().create_task(_boucle())


# =============================================================================
# Vue 3D (lot 6)
# =============================================================================

def _vue3d():
    if ctx.vue3d is None:
        from vue3d import hub_vue3d
        ctx.vue3d = hub_vue3d.Vue3D()
    return ctx.vue3d


@_protege
def ouvrir_vue3d(chemin: str) -> None:
    resolu = service.verifier_chemin(chemin, ctx.config)        # Z1
    try:
        vue = _vue3d()
    except ImportError as erreur:
        state.v3d_disponible = False
        raise service.ErreurService(
            tr("VTK n'est pas installé dans l'image ({erreur}).").format(erreur=erreur))
    from vue3d import hub_vue3d
    try:
        vue.ouvrir(resolu)
    except hub_vue3d.ErreurVue3D as erreur:
        raise service.ErreurService(str(erreur)) from None
    champs = [c.cle for c in vue.champs()]
    prefere = next((c for c in ("point:Displacement", "point:Velocity") if c in champs), "")
    vue.choisir_champ(prefere)
    vue.eroder = bool(state.v3d_eroder)
    vue.mettre_a_jour()
    vue.recadrer()
    with state:
        state.v3d_pas = 0
        state.v3d_champ = prefere
        state.v3d_pieces_masquees = []
        state.v3d = vue.resume()
        state.page = "vue3d"
    ctrl.vue3d_actualiser()
    ctrl.vue3d_recadrer()


@state.change("v3d_pas", "v3d_champ", "v3d_eroder", "v3d_axe", "v3d_position", "v3d_inverser",
              "v3d_pieces_masquees", "v3d_plage_figee", "v3d_min", "v3d_max")
def _vue3d_reglee(**_):
    vue = ctx.vue3d
    if vue is None or vue.chemin is None:
        return
    try:
        if int(state.v3d_pas) != vue.pas:
            vue.choisir_pas(int(state.v3d_pas))
        vue.choisir_champ(state.v3d_champ or "")
        vue.eroder = bool(state.v3d_eroder)
        vue.axe_coupe = state.v3d_axe or ""
        vue.position_coupe = float(state.v3d_position)
        vue.inverser_coupe = bool(state.v3d_inverser)
        for nom in vue.noms_pieces():
            vue.montrer_piece(nom, nom not in (state.v3d_pieces_masquees or []))
        vue.plage_figee = ((float(state.v3d_min), float(state.v3d_max))
                           if state.v3d_plage_figee else None)
        vue.mettre_a_jour()
        state.v3d = vue.resume()
        ctrl.vue3d_actualiser()
    except Exception as erreur:   # noqa: BLE001 — Z2
        traceback.print_exc()
        _dire(tr("Vue 3D : {erreur}").format(erreur=erreur), "error")


@_protege
def recadrer_vue3d() -> None:
    if ctx.vue3d is not None:
        ctx.vue3d.recadrer()
        ctrl.vue3d_recadrer()


# =============================================================================
# Réglages (lot 5)
# =============================================================================

def _remplir_reglages() -> None:
    p = ctx.preferences
    for cle in service.PREFERENCES_SERVEUR:
        state[f"pref_{cle}"] = p.get(cle)
    # Copie : la préférence en mémoire ne doit changer qu'à l'enregistrement.
    state.pref_outil_par_phase = dict(p.get("outil_par_phase") or {})
    state.phases_a_choix = [
        {"identifiant": ph.identifiant, "libelle": ph.libelle,
         "outils": [{"title": ctx.config.outils[o].libelle, "value": o}
                    for o in ph.outils if o in ctx.config.outils]}
        for ph in ctx.config.phases if len(ph.outils) > 1]
    r = ctx.reglages
    # Clés affichées telles quelles par la page : traduites ici.
    state.infos = {
        tr("Fichier de configuration"): str(INI),
        tr("Racines des études"): ", ".join(str(x) for x in ctx.config.racines),
        tr("Dossier des outils"): str(ctx.config.dossier_outils),
        tr("Boîte aux lettres"): str(r.dossier_echange),
        tr("Journal des calculs"): str(r.journal_travaux),
        tr("Exports"): str(r.dossier_exports),
        tr("Taille maximale d'envoi"): service.taille_lisible(r.taille_max_envoi),
        tr("Version de l'appli"): __version__,
    }
    state.langues_choix = [{"title": hub_langue.NOMS_LANGUES.get(code, code), "value": code}
                           for code in hub_langue.langues_disponibles(DOSSIER_LANGUES, "simulhub")]
    _remplir_prepomax()


def _remplir_prepomax() -> None:
    """État de PrePoMax pour la page Réglages (lecture seule)."""
    dossier = ctx.reglages.dossier_prepomax
    e = prepomax.etat(dossier)
    if e.courante:
        resume = (tr("Version en service : {version}") if e.exe
                  else tr("Version en service : {version} (PrePoMax.exe introuvable !)")
                  ).format(version=e.courante)
    elif e.copie_manuelle:
        resume = tr("Copie faite à la main : {exe} (utilisée tant qu'aucune version n'est "
                    "installée ici)").format(exe=e.exe)
    elif dossier.is_dir():
        resume = tr("Aucun PrePoMax installé.")
    else:
        resume = tr("Dossier {dossier} absent : volume prepomax_appli manquant dans la stack ?"
                    ).format(dossier=dossier)
    state.prepomax = {"resume": resume, "courante": e.courante or "",
                      "versions": e.versions, "dossier": str(dossier),
                      "plafond": service.taille_lisible(ctx.reglages.taille_max_prepomax),
                      "ok": bool(e.exe)}


@_protege
def utiliser_prepomax(nom: str) -> None:
    """Remet en service une version déjà installée (retour en arrière)."""
    prepomax.utiliser(ctx.reglages.dossier_prepomax, nom)
    _remplir_prepomax()
    _dire(tr("PrePoMax : version {nom} en service (prochaine ouverture).").format(nom=nom), "success")


def ouvrir_assistant_prepomax() -> None:
    state.prepomax_resultat = ""
    state.dlg_prepomax = True


@_protege
def enregistrer_reglages() -> None:
    valeurs = {cle: state[f"pref_{cle}"] for cle in service.PREFERENCES_SERVEUR}
    for cle in ("etudes_simultanees", "conversions_paralleles", "lignes_max_sortie"):
        try:
            valeurs[cle] = int(valeurs[cle])
        except (TypeError, ValueError):
            raise service.ErreurService(
                tr("« {cle} » : nombre entier attendu.").format(cle=cle)) from None
    valeurs["conversion_automatique"] = bool(valeurs["conversion_automatique"])
    valeurs["outil_par_phase"] = {k: v for k, v in (valeurs["outil_par_phase"] or {}).items() if v}
    service.appliquer_preferences(ctx.gestionnaire, ctx.preferences, valeurs)
    _remplir_reglages()
    _rafraichir_arbre()
    _dire(tr("Réglages enregistrés. Un changement de langue s'applique au redémarrage du serveur.")
          if valeurs.get("langue") != ctx.langue_demarrage else tr("Réglages enregistrés."),
          "success")


# =============================================================================
# Routes HTTP : envoi, téléchargement, export (Z1, S2, S3)
# =============================================================================

def _page_simple(texte: str, statut: int = 200) -> web.Response:
    return web.Response(text=f"<!doctype html><meta charset=utf-8><p>{escape(texte)}</p>",
                        content_type="text/html", status=statut)


async def _route_envoyer(requete: web.Request) -> web.Response:
    """POST multipart (champ « fichiers », plusieurs possibles) -> import (S3)."""
    etude = requete.query.get("etude", "")
    ranges, erreurs = [], []
    try:
        lecteur = await requete.multipart()
        while True:
            partie = await lecteur.next()
            if partie is None:
                break
            if partie.name != "fichiers" or not partie.filename:
                continue
            try:
                with service.Reception(partie.filename, ctx.reglages) as reception:
                    while morceau := await partie.read_chunk(1024 * 1024):
                        reception.ecrire(morceau)
                    ranges.append(reception.ranger(etude, ctx.config))
            except service.ErreurService as erreur:
                erreurs.append(str(erreur))
                # Vider la partie restante pour lire les fichiers suivants.
                while await partie.read_chunk(1024 * 1024):
                    pass
    except Exception as erreur:   # noqa: BLE001 — Z2
        erreurs.append(tr("Envoi interrompu : {erreur}").format(erreur=erreur))
    with state:
        if ranges:
            _rafraichir_arbre()
        # Parenthèses : sans elles, « [reçus] if ranges else [] + erreurs »
        # perdait les erreurs dès qu'un fichier passait (corrigé en 1.6, Z2).
        texte = "; ".join(([tr("Reçu : {fichiers}").format(fichiers=", ".join(p.name for p in ranges))]
                           if ranges else []) + erreurs)
        _dire(texte or tr("Aucun fichier reçu."), "error" if erreurs else "success")
    return _page_simple(texte or tr("Aucun fichier reçu."))


async def _route_prepomax(requete: web.Request) -> web.Response:
    """POST multipart (champ « zip ») -> installation de PrePoMax (Z10)."""
    reglages = ctx.reglages
    texte, couleur = tr("Aucun fichier reçu."), "error"
    try:
        lecteur = await requete.multipart()
        while (partie := await lecteur.next()) is not None:
            if partie.name != "zip" or not partie.filename:
                continue
            with prepomax.Reception(reglages.dossier_prepomax, reglages.taille_max_prepomax) as reception:
                while morceau := await partie.read_chunk(1024 * 1024):
                    reception.ecrire(morceau)
                reception.fermer()
                nom = await asyncio.to_thread(
                    prepomax.installer, reception.chemin, reglages.dossier_prepomax,
                    partie.filename)
            texte = tr("PrePoMax installé : {nom}. Il servira à la prochaine ouverture de "
                       "PrePoMax (un PrePoMax déjà ouvert continue sur l'ancienne version).").format(nom=nom)
            couleur = "success"
            break
    except prepomax.ErreurPrepomax as erreur:
        texte = tr("Installation refusée : {erreur}").format(erreur=erreur)
    except Exception as erreur:   # noqa: BLE001 — Z2
        traceback.print_exc()
        texte = tr("Installation interrompue ({type}) : {erreur}").format(
            type=erreur.__class__.__name__, erreur=erreur)
    with state:
        state.prepomax_en_cours = False
        state.prepomax_resultat = texte
        state.prepomax_resultat_couleur = couleur
        _remplir_prepomax()
    return _page_simple(texte)


async def _route_telecharger(requete: web.Request) -> web.StreamResponse:
    try:
        chemin = service.verifier_chemin(requete.query.get("chemin", ""), ctx.config)
    except service.ErreurService as erreur:
        return _page_simple(str(erreur), 404)
    return web.FileResponse(chemin, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(chemin.name)}"})


async def _route_export(requete: web.Request) -> web.StreamResponse:
    try:
        chemin = service.verifier_export(requete.query.get("chemin", ""), ctx.reglages)
    except service.ErreurService as erreur:
        return _page_simple(str(erreur), 404)
    return web.FileResponse(chemin, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(chemin.name)}"})


@ctrl.add("on_server_bind")
def _routes(serveur_wslink):
    serveur_wslink.app.router.add_post("/envoyer", _route_envoyer)
    serveur_wslink.app.router.add_post("/prepomax", _route_prepomax)
    serveur_wslink.app.router.add_get("/telecharger", _route_telecharger)
    serveur_wslink.app.router.add_get("/export", _route_export)


# =============================================================================
# Mise en page
# =============================================================================

def _ligne_fichier(liste: str) -> None:
    """Une ligne par fichier de `liste` (expression JS) : nom, taille, actions."""
    with v3.VListItem(v_for=f"f in {liste}", key="f.chemin", density="compact"):
        v3.VListItemTitle("{{ f.nom }}", classes="text-body-2")
        v3.VListItemSubtitle("{{ f.taille }} · {{ f.date }}")
        with v3.Template(v_slot_append=True):
            v3.VBtn("{{ f.libelle_action }}", v_if="f.action !== 'telecharger'",
                    size="small", variant="tonal", classes="mr-1",
                    href=("f.url_externe ? f.url_externe.replaceAll('{hote}', "
                          "window.location.hostname) : undefined",),
                    target="_blank",
                    click=(ouvrir_fichier, "[f]"))
            v3.VBtn(icon="mdi-download", size="small", variant="text",
                    href=("f.url_telecharger",), title=tr("Télécharger"))


def _page_etude() -> None:
    with html.Div(v_if="page === 'etudes'"):
        with v3.VAlert(v_if="!vue", type="info", variant="tonal", classes="ma-4"):
            html.Span(tr("Choisissez une étude dans la liste, ou créez-en une."))
        with html.Div(v_if="vue", classes="pa-4"):
            with html.Div(classes="d-flex align-center mb-2"):
                html.H2("{{ vue.projet }} / {{ vue.nom }}", classes="text-h5")
                v3.VSpacer()
                v3.VBtn(tr("Exporter (zip)"), prepend_icon="mdi-folder-zip", variant="tonal",
                        click=exporter_etude, classes="mr-2")
                v3.VBtn(icon="mdi-refresh", variant="text", click=actualiser,
                        title=tr("Relire le disque"))
            v3.VAlert("{{ vue.message }}", v_if="!vue.lisible", type="error", classes="mb-2")
            v3.VAlert("{{ a }}", v_for="a in vue.anomalies", key="a", type="warning",
                      density="compact", variant="tonal", classes="mb-1")

            # Envoi de fichiers (S3) : formulaire classique vers /envoyer,
            # réponse dans un cadre caché ; le résultat arrive par l'état.
            with v3.VCard(variant="outlined", classes="mb-3"):
                v3.VCardTitle(tr("Envoyer des fichiers dans l'étude"), classes="text-subtitle-1")
                with v3.VCardText():
                    with html.Form(action=("url_envoi",), method="post",
                                   enctype="multipart/form-data", target="cible_envoi",
                                   classes="d-flex align-center"):
                        html.Input(type="file", name="fichiers", multiple=True,
                                   classes="mr-4")
                        # VBtn de trame ne transmet pas « type » (il rend
                        # type="button") : on soumet le formulaire nous-mêmes.
                        v3.VBtn(tr("Envoyer"), prepend_icon="mdi-upload", color="primary",
                                # Le choix de fichiers est vidé juste après l'envoi
                                # (les données du formulaire sont déjà prises).
                                click="$event.currentTarget.closest('form').requestSubmit(); "
                                      "$event.currentTarget.closest('form').reset()")
                    html.Div(tr("Rangés selon l'extension (STEP → geometrie, .pmx → modele…). "
                                "Un fichier existant n'est jamais remplacé."),
                             classes="text-caption mt-1")
                    html.Iframe(name="cible_envoi", style="display:none")

            # Calcul en cours sur cette étude.
            with v3.VCard(v_if="travail && travail.statut", classes="mb-3",
                          color=("travail.statut === 'en_cours' ? 'blue-grey-darken-3' : "
                                 "(travail.statut === 'termine' ? 'green-darken-4' : "
                                 "'red-darken-4')",)):
                with v3.VCardTitle(classes="d-flex align-center"):
                    html.Span("{{ travail.libelle }} — {{ travail.libelle_statut }}")
                    v3.VSpacer()
                    html.Span("{{ travail.duree }}", classes="text-body-2 mr-4")
                    v3.VBtn(tr("Arrêter"), v_if="travail.statut === 'en_cours'", color="error",
                            size="small", click=(arreter, "[travail.identifiant]"))
                    v3.VBtn(tr("Fermer"), v_if="travail.statut !== 'en_cours'", size="small",
                            variant="text", click=(oublier, "[travail.identifiant]"))
                with v3.VCardText():
                    v3.VProgressLinear(v_if="travail.total > 1",
                                       model_value=("100 * travail.faits / travail.total",),
                                       height=6, classes="mb-2")
                    html.Div("{{ travail.message }}", v_if="travail.message")
                    html.Div("{{ travail.explication }}", v_if="travail.explication",
                             classes="text-caption")
                    with html.Div(v_if="travail.propositions.length", classes="mt-2"):
                        html.Span(tr("Enchaîner : {{ travail.propositions.join(', ') }} ?"))
                        v3.VBtn(tr("Oui"), size="small", color="primary", classes="ml-2",
                                click=(enchainer, "[travail.identifiant]"))
                        v3.VBtn(tr("Non"), size="small", variant="text",
                                click=(refuser_enchainement, "[travail.identifiant]"))
                    html.Pre("{{ travail.sortie }}",
                             style="max-height:320px;overflow:auto;font-size:12px;"
                                   "background:#0006;padding:8px;margin-top:8px")

            # Phases, par branche.
            with html.Div(v_for="b in vue.branches", key="b.identifiant", classes="mb-4"):
                html.H3("{{ b.libelle }}", classes="text-h6 mb-1")
                with v3.VExpansionPanels(multiple=True, variant="accordion"):
                    with v3.VExpansionPanel(v_for="ph in b.phases", key="ph.identifiant"):
                        with v3.VExpansionPanelTitle():
                            with html.Div(classes="d-flex align-center", style="width:100%"):
                                html.Span("{{ ph.libelle }}", classes="font-weight-medium")
                                v3.VChip("{{ ph.nombre }}", size="x-small", classes="ml-2",
                                         v_if="ph.nombre")
                                v3.VSpacer()
                                v3.VChip("{{ ph.libelle_statut }}", size="small",
                                         color=("couleurs_statut[ph.statut] || 'grey'",),
                                         classes="mr-2")
                        with v3.VExpansionPanelText():
                            with html.Div(classes="d-flex mb-2"):
                                v3.VBtn(tr("Lancer"), v_if="ph.lancable", color="primary",
                                        size="small", prepend_icon="mdi-play", classes="mr-2",
                                        disabled=("travail && travail.statut === 'en_cours'",),
                                        click=(lancer, "[ph.identifiant]"))
                                v3.VBtn(tr("Statut et commentaire"), size="small", variant="tonal",
                                        prepend_icon="mdi-comment-edit",
                                        click=(ouvrir_dialogue_statut, "[ph]"))
                                v3.VSpacer()
                                html.Span("{{ ph.date }}", classes="text-caption")
                            html.Div(tr("Entrées"), v_if="ph.entrees.length",
                                     classes="text-overline")
                            with v3.VList(v_if="ph.entrees.length", density="compact"):
                                _ligne_fichier("ph.entrees")
                            html.Div(tr("Sorties"), v_if="ph.sorties.length",
                                     classes="text-overline")
                            with v3.VList(v_if="ph.sorties.length", density="compact"):
                                _ligne_fichier("ph.sorties")
                            html.Div(tr("Aucun fichier."), v_if="!ph.nombre",
                                     classes="text-caption")
                            with html.Div(v_for="c in ph.commentaires", key="c.date + c.texte",
                                          classes="text-body-2 mt-1"):
                                html.Span("{{ c.date }} [{{ c.statut }}] ", classes="text-caption")
                                html.Span("{{ c.texte }}")
                                html.Span(tr(" (à refaire : {{ c.aval }})"), v_if="c.aval",
                                          classes="text-caption")

            with html.Div(v_if="vue.hors_phase.length", classes="mb-4"):
                html.H3(tr("Autres fichiers"), classes="text-h6 mb-1")
                with v3.VList(density="compact"):
                    _ligne_fichier("vue.hors_phase")

            html.H3(tr("Notes de l'étude"), classes="text-h6 mb-1")
            with html.Div(v_for="c in vue.commentaires", key="c.date + c.texte",
                          classes="text-body-2"):
                html.Span("{{ c.date }} — ", classes="text-caption")
                html.Span("{{ c.texte }}")
            with html.Div(classes="d-flex align-center mt-2"):
                v3.VTextarea(v_model=("commentaire_etude",), label=tr("Nouvelle note"),
                             rows=2, auto_grow=True, density="compact", hide_details=True)
                v3.VBtn(tr("Ajouter"), classes="ml-2", click=ajouter_commentaire_etude,
                        disabled=("!commentaire_etude",))


def _page_travaux() -> None:
    with html.Div(v_if="page === 'travaux'", classes="pa-4"):
        html.H2(tr("Calculs"), classes="text-h5 mb-2")
        v3.VAlert(tr("Aucun calcul depuis le démarrage du serveur."), v_if="!travaux.length",
                  type="info", variant="tonal")
        with v3.VTable(v_if="travaux.length", density="compact"):
            with html.Thead():
                with html.Tr():
                    for titre in (tr("Étude"), tr("Phase"), tr("Statut"), tr("Avancement"),
                                  tr("Durée"), tr("Dernière ligne"), ""):
                        html.Th(titre)
            with html.Tbody():
                with html.Tr(v_for="t in travaux", key="t.identifiant"):
                    with html.Td():
                        html.A("{{ t.nom_etude }}", href="#",
                               click=(choisir_etude, "[t.identifiant]"))
                    html.Td("{{ t.libelle }}")
                    html.Td("{{ t.libelle_statut }}")
                    html.Td("{{ t.faits }} / {{ t.total }}")
                    html.Td("{{ t.duree }}")
                    html.Td("{{ t.derniere_ligne }}", style="max-width:420px;overflow:hidden;"
                            "white-space:nowrap;text-overflow:ellipsis")
                    with html.Td():
                        v3.VBtn(tr("Arrêter"), v_if="t.statut === 'en_cours'", size="small",
                                color="error", click=(arreter, "[t.identifiant]"))
                        v3.VBtn(tr("Fermer"), v_if="t.statut !== 'en_cours'", size="small",
                                variant="text", click=(oublier, "[t.identifiant]"))


def _page_texte() -> None:
    with html.Div(v_if="page === 'texte'", classes="pa-4"):
        with html.Div(classes="d-flex align-center mb-2"):
            html.H2("{{ texte_nom }}", classes="text-h5")
            v3.VSpacer()
            v3.VBtn(tr("Télécharger"), prepend_icon="mdi-download", href=("texte_url",),
                    variant="tonal")
        v3.VAlert("{{ texte_note }}", v_if="texte_note", type="info", density="compact",
                  variant="tonal", classes="mb-2")
        html.Pre("{{ texte_contenu }}", style="font-size:12px;white-space:pre;overflow:auto;"
                                              "max-height:calc(100vh - 180px)")


def _page_vue3d() -> None:
    from trame.widgets import vtk as vtk_widgets
    # v_show ne suffit pas ici (style fixe de l'élément) : l'affichage est
    # piloté par le style lui-même. La vue reste construite quand elle est
    # cachée, pour garder la caméra d'une page à l'autre.
    with html.Div(style=("page === 'vue3d' ? 'display:flex;height:calc(100vh - 64px)' "
                         ": 'display:none'",)):
        with html.Div(style="width:320px;overflow:auto", classes="pa-3"):
            v3.VAlert(tr("Ouvrez un fichier .vtkhdf depuis la page d'une étude."),
                      v_if="!v3d.fichier", type="info", variant="tonal")
            with html.Div(v_if="v3d.fichier"):
                html.Div("{{ v3d.fichier.split('/').pop() }}", classes="text-subtitle-1 mb-2")
                html.Div(tr("Pas {{ v3d_pas + 1 }} / {{ v3d.nombre_de_pas }} — "
                            "t = {{ v3d.temps }}"), classes="text-body-2")
                v3.VSlider(v_model=("v3d_pas",), min=0, max=("v3d.nombre_de_pas - 1",), step=1,
                           hide_details=True, classes="mb-2")
                v3.VSelect(v_model=("v3d_champ",), items=("v3d.champs",), label=tr("Champ"),
                           density="compact", clearable=True, hide_details=True,
                           classes="mb-2")
                html.Div(tr("Échelle : {{ v3d.plage[0].toPrecision(4) }} → "
                            "{{ v3d.plage[1].toPrecision(4) }}"), classes="text-caption")
                v3.VCheckbox(v_model=("v3d_plage_figee",), label=tr("Figer l'échelle"),
                             density="compact", hide_details=True)
                with html.Div(v_if="v3d_plage_figee", classes="d-flex"):
                    v3.VTextField(v_model=("v3d_min",), label="min", type="number",
                                  density="compact", hide_details=True, classes="mr-1")
                    v3.VTextField(v_model=("v3d_max",), label="max", type="number",
                                  density="compact", hide_details=True)
                v3.VSwitch(v_model=("v3d_eroder",), label=tr("Masquer les éléments érodés"),
                           density="compact", hide_details=True, color="primary")
                v3.VSelect(v_model=("v3d_axe",), label=tr("Coupe"), density="compact",
                           hide_details=True, classes="mt-2",
                           items=(_js_choix([(tr("Aucune"), ""), (tr("Plan normal à X"), "x"),
                                             (tr("Plan normal à Y"), "y"),
                                             (tr("Plan normal à Z"), "z")]),))
                with html.Div(v_if="v3d_axe"):
                    v3.VSlider(v_model=("v3d_position",), min=0, max=1, step=0.01,
                               label=tr("Position"), hide_details=True)
                    v3.VCheckbox(v_model=("v3d_inverser",), label=tr("Garder l'autre côté"),
                                 density="compact", hide_details=True)
                html.Div(tr("Pièces"), classes="text-overline mt-2")
                v3.VCheckbox(v_for="p in v3d.pieces", key="p.nom", label=("p.nom",),
                             model_value=("!v3d_pieces_masquees.includes(p.nom)",),
                             density="compact", hide_details=True,
                             update_modelValue="v3d_pieces_masquees = $event ? "
                             "v3d_pieces_masquees.filter(n => n !== p.nom) : "
                             "[...v3d_pieces_masquees, p.nom]")
                v3.VBtn(tr("Recadrer"), prepend_icon="mdi-fit-to-screen", variant="tonal",
                        classes="mt-2", click=recadrer_vue3d)
                html.Div(tr("Pour garder une image, utilisez la capture d'écran du système."),
                         classes="text-caption mt-2")
        with html.Div(style="flex:1;position:relative"):
            if ctx.vue3d is None and not state.erreur_fatale:
                try:
                    _vue3d()
                except ImportError:
                    state.v3d_disponible = False
            if ctx.vue3d is not None:
                vue = vtk_widgets.VtkLocalView(ctx.vue3d.fenetre)
                ctrl.vue3d_actualiser = vue.update
                ctrl.vue3d_recadrer = vue.reset_camera
            else:
                v3.VAlert(tr("VTK absent : vues 3D indisponibles."), type="warning")


def _page_reglages() -> None:
    with html.Div(v_if="page === 'reglages'", classes="pa-4", style="max-width:760px"):
        html.H2(tr("Réglages"), classes="text-h5 mb-2")
        v3.VTextField(v_model=("pref_etudes_simultanees",), label=tr("Études calculées en même temps"),
                      type="number", density="compact")
        v3.VTextField(v_model=("pref_conversions_paralleles",),
                      label=tr("Conversions en parallèle (outils parallélisables)"), type="number",
                      density="compact")
        v3.VTextField(v_model=("pref_lignes_max_sortie",),
                      label=tr("Lignes gardées par calcul (0 = sans limite)"), type="number",
                      density="compact")
        v3.VSwitch(v_model=("pref_conversion_automatique",), color="primary",
                   label=tr("Lancer les conversions dès la fin du moteur, sans demander"))
        with html.Div(v_for="ph in phases_a_choix", key="ph.identifiant"):
            v3.VSelect(model_value=("pref_outil_par_phase[ph.identifiant]",), items=("ph.outils",),
                       update_modelValue="pref_outil_par_phase[ph.identifiant] = $event; "
                                         "flushState('pref_outil_par_phase')",
                       label=(_js(tr("Outil pour « {phase} »"), phase="ph.libelle"),),
                       density="compact",
                       clearable=True)
        # Z11 : langue de l'interface, appliquée au redémarrage du serveur.
        v3.VSelect(v_model=("pref_langue",), items=("langues_choix",),
                   label=tr("Langue de l'interface (au redémarrage du serveur)"),
                   density="compact")
        v3.VBtn(tr("Enregistrer"), color="primary", click=enregistrer_reglages)
        # PrePoMax (Z10) : état et assistant d'installation.
        html.H3("PrePoMax", classes="text-h6 mt-6 mb-1")
        with v3.VAlert(type=("prepomax.ok ? 'success' : 'warning'",), variant="tonal",
                       density="compact", classes="mb-2"):
            html.Span("{{ prepomax.resume }}")
        with html.Div(v_if="prepomax.versions && prepomax.versions.length > 1", classes="mb-2"):
            html.Div(tr("Versions installées (la précédente reste disponible pour revenir en arrière) :"),
                     classes="text-caption")
            with html.Div(v_for="v in prepomax.versions", key="v", classes="d-flex align-center"):
                html.Span("{{ v }}", classes="text-body-2 mr-2")
                v3.VChip(tr("en service"), v_if="v === prepomax.courante", size="x-small",
                         color="success")
                v3.VBtn(tr("Utiliser"), v_if="v !== prepomax.courante", size="x-small",
                        variant="tonal", click=(utiliser_prepomax, "[v]"))
        v3.VBtn(tr("Installer une version de PrePoMax…"), prepend_icon="mdi-package-down",
                variant="tonal", click=ouvrir_assistant_prepomax)
        html.H3(tr("Informations"), classes="text-h6 mt-6 mb-1")
        with v3.VTable(density="compact"):
            with html.Tbody():
                with html.Tr(v_for="(valeur, cle) in infos", key="cle"):
                    html.Td("{{ cle }}")
                    html.Td("{{ valeur }}")
        html.H3(tr("Anomalies du dernier parcours des études"), v_if="anomalies.length",
                classes="text-h6 mt-6 mb-1")
        html.Div("{{ a }}", v_for="a in anomalies", key="a", classes="text-body-2")
        html.Div(tr("Le moteur prend son nombre de fils (OMP_NUM_THREADS) dans "
                    "[environnement:opencourant] du hub_config_serveur.ini."),
                 classes="text-caption mt-4")


def _dialogue_prepomax() -> None:
    """Assistant d'installation de PrePoMax (Z10) : trois étapes sur une page."""
    with v3.VDialog(v_model=("dlg_prepomax",), max_width=640, persistent=("prepomax_en_cours",)):
        with v3.VCard():
            v3.VCardTitle(tr("Installer PrePoMax"))
            with v3.VCardText():
                html.P(tr("1. Téléchargez sur votre PC le zip Windows de PrePoMax, depuis le site "
                          "officiel de PrePoMax. Ne le dézippez pas."), classes="mb-2")
                html.P(tr("2. Choisissez ce zip ci-dessous et cliquez sur « Envoyer et installer » "
                          "(plafond : {{ prepomax.plafond }})."), classes="mb-2")
                html.P(tr("3. SimulHub vérifie le zip, le dézippe dans « {{ prepomax.dossier }} » "
                          "et met cette version en service. Rien n'est changé si le zip est refusé."),
                       classes="mb-3")
                with html.Form(action="/prepomax", method="post", enctype="multipart/form-data",
                               target="cible_prepomax", classes="d-flex align-center"):
                    html.Input(type="file", name="zip", accept=".zip", classes="mr-4",
                               disabled=("prepomax_en_cours",))
                    # VBtn ne transmet pas « type » (voir l'envoi de fichiers).
                    v3.VBtn(tr("Envoyer et installer"), prepend_icon="mdi-upload", color="primary",
                            loading=("prepomax_en_cours",),
                            click="if (!$event.currentTarget.closest('form').querySelector('input').files.length) return; "
                                  "prepomax_en_cours = true; prepomax_resultat = ''; "
                                  "$event.currentTarget.closest('form').requestSubmit()")
                html.Iframe(name="cible_prepomax", style="display:none")
                v3.VProgressLinear(v_if="prepomax_en_cours", indeterminate=True, classes="mt-3")
                html.Div(tr("Envoi puis installation en cours : quelques minutes pour un zip de "
                            "plusieurs centaines de Mo. Gardez cette page ouverte."),
                         v_if="prepomax_en_cours", classes="text-caption mt-1")
                v3.VAlert("{{ prepomax_resultat }}", v_if="prepomax_resultat",
                          type=("prepomax_resultat_couleur",), variant="tonal", classes="mt-3")
            with v3.VCardActions():
                v3.VSpacer()
                v3.VBtn(tr("Fermer"), disabled=("prepomax_en_cours",),
                        click="dlg_prepomax = false")


def _dialogues() -> None:
    _dialogue_prepomax()
    with v3.VDialog(v_model=("dlg_statut",), max_width=560):
        with v3.VCard():
            v3.VCardTitle("{{ dlg_phase_libelle }}")
            with v3.VCardText():
                v3.VSelect(v_model=("dlg_statut_valeur",), items=("statuts",), label=tr("Statut"),
                           density="compact")
                v3.VTextarea(v_model=("dlg_commentaire",), label=tr("Commentaire (facultatif)"),
                             rows=3, auto_grow=True)
                with html.Div(v_if="dlg_statut_valeur === 'a_refaire' && dlg_aval_liste.length"):
                    v3.VCheckbox(v_model=("dlg_aval",), density="compact", hide_details=True,
                                 label=(_js(tr("Passer aussi à « à refaire » : {phases}"),
                                            phases="dlg_aval_liste.join(', ')"),))
            with v3.VCardActions():
                v3.VSpacer()
                v3.VBtn(tr("Annuler"), click="dlg_statut = false")
                v3.VBtn(tr("Enregistrer"), color="primary", click=valider_statut)

    with v3.VDialog(v_model=("dlg_ecraser",), max_width=620):
        with v3.VCard():
            v3.VCardTitle(tr("Remplacer des fichiers existants ?"))
            with v3.VCardText():
                html.Div(tr("Relancer remplacera {{ dlg_ecraser_liste.length }} fichier(s) :"))
                html.Div("{{ n }}", v_for="n in dlg_ecraser_liste.slice(0, 12)", key="n",
                         classes="text-body-2")
                html.Div("…", v_if="dlg_ecraser_liste.length > 12")
            with v3.VCardActions():
                v3.VSpacer()
                v3.VBtn(tr("Annuler"), click="dlg_ecraser = false")
                v3.VBtn(tr("Remplacer et lancer"), color="error",
                        click=(lancer, "[dlg_ecraser_phase, true]"))


def _construire() -> None:
    with SinglePageWithDrawerLayout(server, theme=("'dark'",)) as mise_en_page:
        mise_en_page.title.set_text("SimulHub")
        with mise_en_page.toolbar:
            v3.VSpacer()
            for page, icone, titre in (("etudes", "mdi-folder-multiple", tr("Études")),
                                       ("travaux", "mdi-cog-play", tr("Calculs")),
                                       ("courbes", "mdi-chart-line", tr("Courbes")),
                                       ("vue3d", "mdi-cube-outline", tr("Vue 3D")),
                                       ("texte", "mdi-text-box-outline", tr("Texte")),
                                       ("reglages", "mdi-tune", tr("Réglages"))):
                v3.VBtn(titre, prepend_icon=icone,
                        variant=(f"page === '{page}' ? 'tonal' : 'text'",),
                        click=f"page = '{page}'")

        with mise_en_page.drawer as tiroir:
            tiroir.width = 300
            with html.Div(classes="pa-2"):
                with html.Div(classes="d-flex"):
                    v3.VTextField(v_model=("nouveau_projet",), label=tr("Nouveau projet"),
                                  density="compact", hide_details=True)
                    v3.VBtn(icon="mdi-plus", variant="text", click=creer_projet,
                            disabled=("!nouveau_projet",))
                v3.VSelect(v_model=("projet_pour_etude",), items=("projets_choix",),
                           label=tr("Projet de la nouvelle étude"), density="compact",
                           hide_details=True, classes="mt-2")
                with html.Div(classes="d-flex"):
                    v3.VTextField(v_model=("nouvelle_etude",), label=tr("Nouvelle étude"),
                                  density="compact", hide_details=True)
                    v3.VBtn(icon="mdi-plus", variant="text", click=creer_etude,
                            disabled=("!nouvelle_etude || !projet_pour_etude",))
            v3.VDivider()
            with v3.VList(density="compact", nav=True):
                with v3.VListGroup(v_for="p in arbre", key="p.chemin", value=("p.chemin",)):
                    with v3.Template(v_slot_activator="{ props }"):
                        v3.VListItem(v_bind="props", title=("p.nom",),
                                     prepend_icon="mdi-folder")
                    v3.VListItem(v_for="e in p.etudes", key="e.chemin", title=("e.nom",),
                                 active=("e.chemin === etude_choisie",),
                                 click=(choisir_etude, "[e.chemin]"))

        with mise_en_page.content:
            with v3.VContainer(fluid=True, classes="pa-0"):
                v3.VAlert("{{ erreur_fatale }}", v_if="erreur_fatale", type="error",
                          classes="ma-4", title=tr("SimulHub ne peut pas démarrer"))
                v3.VAlert("{{ a }}", v_for="a in alertes", key="a", type="warning",
                          variant="tonal", density="compact", classes="ma-2")
                _page_etude()
                _page_travaux()
                web_courbes.page()
                _page_texte()
                _page_vue3d()
                _page_reglages()
            _dialogues()
            with v3.VSnackbar(v_model=("message_visible",), color=("message_couleur",),
                              timeout=8000, location="bottom right", multi_line=True):
                html.Span("{{ message }}")
                with v3.Template(v_slot_actions=True):
                    v3.VBtn(tr("Ouvrir"), v_if="lien_message", variant="text", target="_blank",
                            href=("lien_message.replaceAll('{hote}', window.location.hostname)",))
                    v3.VBtn(tr("Fermer"), variant="text", click="message_visible = false")


if not state.erreur_fatale:
    _rafraichir_arbre()
    _remplir_reglages()
web_courbes.installer(server, ctx, _dire)
_construire()


def main() -> None:
    """Point d'entrée : options trame habituelles (--host, --port, --server)."""
    server.start(open_browser=False)


if __name__ == "__main__":
    main()
