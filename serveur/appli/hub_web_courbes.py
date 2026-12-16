# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_web_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-16 : textes traduisibles, Z12) ;
          1.1 (2026-12-14 : rangé dans serveur/appli/, imports « from coeur import … ») ; avant : 1.0 (2026-12-14) — version serveur, lot 8
================================================================================

ROLE DU MODULE
--------------
La page « Courbes » de l'appli web (trame) : l'équivalent serveur de
l'assistant de courbes du bureau.

    +-------------------------------+--------------------------------------+
    | [Sources] [Courbes] [Forme]   | titre du tracé   Enregistrer  Exporter|
    |  liste des sources, ou des    | [Graphe 1][Spectre] +  −   zoom      |
    |  courbes, ou mise en forme    |                                      |
    |                               |     image du graphe (matplotlib),    |
    |                               |     zoom par rectangle à la souris   |
    |                               | messages (W4)                        |
    +-------------------------------+--------------------------------------+

On y arrive par un .csv ou un .courbes.json de la page d'une étude
(outil assistant_courbes = « lien:/courbes?fichier=... », Z4), ou par le
bouton de la barre.

PLACE DANS L'ARCHITECTURE
-------------------------
Affichage seul. Tout le travail est dans hub_service_courbes (F1–F6) ;
hub_web appelle installer() au démarrage et page() en construisant la mise
en page, et ouvrir() pour un lien « /courbes ».

INVARIANTS
----------
Z6  Aucune décision ici : chaque geste appelle une méthode de l'Atelier,
    puis la page est entièrement redécrite (description, image, messages).
    Un état d'affichage ne peut donc pas diverger du modèle.
Z7  Les lectures de sources tournent dans un fil (asyncio.to_thread), avec
    le jeton de l'Atelier (F6) ; l'état trame n'est touché que dans la
    boucle de l'appli.
Z8  Le rectangle de zoom est suivi dans le navigateur seulement (état
    « client_only ») : un mouvement de souris ne fait pas d'aller-retour
    avec le serveur. Seul le rectangle final est envoyé.
Z9  Quitter un tracé modifié (nouveau tracé, autre fichier ouvert) demande
    confirmation ; rien n'est enregistré sans un geste explicite.
Z12 (1.2) Comme Z11 de hub_web : tout texte affiché passe par tr()/trn(),
    texte français en littéral ; un libellé calculé dans le navigateur passe
    par js_chaine() (hub_web_js), jamais de guillemet double dans une
    expression. Les clés d'état (crb_onglet, actions de confirmation) ne
    sont jamais traduites.
================================================================================
"""

from __future__ import annotations

import asyncio
import traceback

from trame.widgets import html
from trame.widgets import vuetify3 as v3

from coeur.hub_langue import tr, trn
from serveur.appli import hub_service_courbes as sc
from serveur.appli.hub_web_js import js_chaine, js_choix

__version__ = "1.2"


class _Page:
    """Liens vers l'appli : serveur trame, contexte, messages."""
    server = None
    state = None
    ctx = None
    dire = None
    atelier: sc.Atelier | None = None
    en_attente = ""          # fichier à ouvrir après confirmation (Z9)
    # Source ouverte depuis une étude : sa première courbe est créée une fois
    # la source LUE, pour partir de ses vraies colonnes 1 et 2 (T2).
    courbe_apres_lecture = ""


P = _Page()


def _protege(fonction):
    """Z2 : toute erreur est montrée dans le bandeau, jamais avalée."""
    def enveloppe(*args, **kwargs):
        try:
            return fonction(*args, **kwargs)
        except Exception as erreur:   # noqa: BLE001 — Z2
            if not isinstance(erreur, sc.ErreurCourbes) and \
                    erreur.__class__.__name__ not in ("ErreurService", "ErreurAction"):
                traceback.print_exc()
            P.dire(str(erreur), "error")
            _decrire()
    enveloppe.__name__ = fonction.__name__
    return enveloppe


def _atelier() -> sc.Atelier:
    if P.atelier is None:
        P.atelier = sc.Atelier(P.ctx.config)
    return P.atelier


def _methode() -> str:
    """Méthode de dérivée proposée (préférence partagée avec le bureau, W9)."""
    try:
        return P.ctx.preferences.get("courbes_methode_derivee") or "milieux"
    except Exception:   # noqa: BLE001 — préférence absente : valeur du bureau
        return "milieux"


# =============================================================================
# Description de la page (Z6)
# =============================================================================

def _decrire(image: bool = True) -> None:
    """Redécrit toute la page depuis l'atelier."""
    a = _atelier()
    s = P.state
    try:
        if image:
            s.crb_image = a.image_ecran_url()
    except Exception as erreur:   # noqa: BLE001 — Z2 : dessin impossible, dit
        traceback.print_exc()
        s.crb_image = ""
        P.dire(tr("Dessin impossible : {erreur}").format(erreur=erreur), "error")
    s.crb_messages = a.messages()
    s.crb = a.description()
    s.crb_colonnes = {src.identifiant: a.colonnes(src.identifiant) for src in a.modele.sources}
    s.crb_fichiers = a.fichiers_proposes()
    s.crb_forme = a.forme_en_dict()
    s.crb_courbes_choix = [{"value": c.identifiant,
                            "title": f"{c.identifiant} — {c.libelle or c.identifiant}"}
                           for c in a.modele.courbes]


def _lancer_lectures(identifiants=None) -> None:
    """Z7 : lectures dans un fil, résultat rangé dans la boucle."""
    a = _atelier()
    lectures = a.lectures_a_faire(identifiants)
    _decrire(image=False)
    for lecture in lectures:
        asyncio.get_event_loop().create_task(_lire(lecture))


async def _lire(lecture: sc.Lecture) -> None:
    table, erreur = await asyncio.to_thread(sc.lire_table, lecture)
    a = _atelier()
    if a.lecture_terminee(lecture, table, erreur):
        if P.courbe_apres_lecture == lecture.identifiant:
            P.courbe_apres_lecture = ""
            if table is not None and not a.modele.courbes:
                a.ajouter_courbe(lecture.identifiant, methode=_methode())
        with P.state:
            _decrire(image=not a.en_lecture)


# =============================================================================
# Ouvrir, nouveau (Z9)
# =============================================================================

def ouvrir(chemin: str) -> None:
    """Lien « /courbes?fichier=... » depuis la page d'une étude."""
    a = _atelier()
    if a.modifie:
        P.en_attente = chemin
        P.state.crb_confirmer = tr("Le tracé ouvert a des modifications non enregistrées. "
                                   "Les abandonner ?")
        P.state.crb_confirmer_action = "ouvrir"
        P.state.crb_dlg_confirmer = True
        P.state.page = "courbes"
        return
    _ouvrir_maintenant(chemin)


@_protege
def _ouvrir_maintenant(chemin: str) -> None:
    nature = _atelier().ouvrir_fichier(chemin)
    P.courbe_apres_lecture = (_atelier().modele.sources[0].identifiant
                              if nature == "source" else "")
    P.state.page = "courbes"
    P.state.crb_onglet = "courbes" if nature == "source" else "sources"
    _lancer_lectures()


@_protege
def nouveau() -> None:
    a = _atelier()
    if a.modifie:
        P.state.crb_confirmer = tr("Le tracé ouvert a des modifications non enregistrées. "
                                   "Les abandonner ?")
        P.state.crb_confirmer_action = "nouveau"
        P.state.crb_dlg_confirmer = True
        return
    _nouveau_maintenant()


def _nouveau_maintenant() -> None:
    a = _atelier()
    a.nouveau(P.state.etude_choisie or None)
    P.state.crb_onglet = "sources"
    _decrire()
    if a.etude is None:
        P.dire(tr("Nouveau tracé : choisissez d'abord une étude (page Études) pour y "
                  "prendre des fichiers."), "info")


@_protege
def confirmer() -> None:
    """Réponse « oui » de la boîte de confirmation (Z9, retraits)."""
    action = P.state.crb_confirmer_action
    P.state.crb_dlg_confirmer = False
    if action == "ouvrir":
        _atelier().modifie = False
        _ouvrir_maintenant(P.en_attente)
    elif action == "nouveau":
        _atelier().modifie = False
        _nouveau_maintenant()
    elif action.startswith("retirer_source:"):
        nombre = _atelier().retirer_source(action.split(":", 1)[1])
        _decrire()
        P.dire(trn("Source retirée ({n} courbe retirée).",
                   "Source retirée ({n} courbes retirées).", nombre).format(n=nombre), "success")
    elif action.startswith("retirer_courbe:"):
        nombre = _atelier().retirer_courbe(action.split(":", 1)[1])
        _decrire()
        P.dire(trn("{n} courbe retirée.", "{n} courbes retirées.", nombre).format(n=nombre),
               "success")
    elif action.startswith("retirer_graphe:"):
        nombre = _atelier().retirer_graphe(action.split(":", 1)[1])
        _decrire()
        if nombre:
            P.dire(trn("{n} courbe passée, masquée, dans le premier graphe.",
                       "{n} courbes passées, masquées, dans le premier graphe.",
                       nombre).format(n=nombre), "info")


def _demander(texte: str, action: str) -> None:
    P.state.crb_confirmer = texte
    P.state.crb_confirmer_action = action
    P.state.crb_dlg_confirmer = True


# =============================================================================
# Sources
# =============================================================================

@_protege
def ajouter_source() -> None:
    chemin = P.state.crb_ajout
    if not chemin:
        raise sc.ErreurCourbes(tr("Choisissez d'abord un fichier."))
    identifiant = _atelier().ajouter_source(chemin)
    P.state.crb_ajout = None
    _lancer_lectures({identifiant})


@_protege
def retirer_source(identifiant: str) -> None:
    nombre = _atelier().courbes_d_une_source(identifiant)
    if nombre:
        _demander(trn("{n} courbe utilise cette source, directement ou par une courbe "
                      "calculée, et sera retirée.",
                      "{n} courbes utilisent cette source, directement ou par une courbe "
                      "calculée, et seront retirées.", nombre).format(n=nombre),
                  f"retirer_source:{identifiant}")
        return
    _atelier().retirer_source(identifiant)
    _decrire()


@_protege
def regler_source(identifiant: str, separateur, decimale, feuille) -> None:
    if _atelier().regler_lecture(identifiant, separateur, decimale, feuille):
        _lancer_lectures({identifiant})


@_protege
def relire() -> None:
    _lancer_lectures()


# =============================================================================
# Courbes
# =============================================================================

def _editer(identifiant: str) -> None:
    P.state.crb_edit = _atelier().courbe_en_dict(identifiant)
    P.state.crb_dlg_courbe = True


@_protege
def editer_courbe(identifiant: str) -> None:
    _editer(identifiant)


@_protege
def ajouter_courbe(genre: str) -> None:
    a = _atelier()
    selection = P.state.crb_selection or ""
    if genre == "colonnes":
        identifiant = a.ajouter_courbe(methode=_methode())
    elif genre == "calculee":
        identifiant = a.ajouter_calculee(selection, methode=_methode())
    else:
        identifiant = a.ajouter_spectre(selection, methode=_methode())
    _decrire()
    _editer(identifiant)


@_protege
def appliquer_courbe(fiche: dict) -> None:
    _atelier().appliquer_courbe(fiche)
    P.state.crb_dlg_courbe = False
    _decrire()


@_protege
def geste_courbe(geste: str, identifiant: str) -> None:
    a = _atelier()
    P.state.crb_selection = identifiant
    if geste == "monter":
        a.deplacer_courbe(identifiant, -1)
    elif geste == "descendre":
        a.deplacer_courbe(identifiant, 1)
    elif geste == "dupliquer":
        P.state.crb_selection = a.dupliquer_courbe(identifiant)
    elif geste == "retirer":
        dependants = a.dependants(identifiant)
        if dependants:
            _demander(tr("Ces courbes calculées dépendent de {courbe} et seront retirées "
                         "aussi : {liste}.").format(courbe=identifiant,
                                                     liste=", ".join(dependants)),
                      f"retirer_courbe:{identifiant}")
            return
        a.retirer_courbe(identifiant)
    elif geste in ("montrer", "masquer"):
        a.basculer_visible(identifiant, geste == "montrer")
    _decrire()


# =============================================================================
# Graphes, mise en forme, zoom
# =============================================================================

@_protege
def choisir_graphe(identifiant: str) -> None:
    if identifiant and identifiant != _atelier().modele.actif:
        _atelier().choisir_graphe(identifiant)
        _decrire()


@_protege
def ajouter_graphe() -> None:
    _atelier().ajouter_graphe()
    _decrire()
    P.dire(tr("Graphe créé : placez-y des courbes (fiche d'une courbe, « Graphe »), "
              "ou créez un spectre."), "info")


@_protege
def retirer_graphe() -> None:
    a = _atelier()
    graphe = a.modele.graphe_actif
    nombre = len(a.modele.courbes_du_graphe(graphe.identifiant))
    if nombre:
        _demander(trn("{graphe} contient {n} courbe. Elle ne sera pas supprimée : elle "
                      "passera, masquée, dans le premier graphe restant.",
                      "{graphe} contient {n} courbes. Elles ne seront pas supprimées : elles "
                      "passeront, masquées, dans le premier graphe restant.",
                      nombre).format(graphe=graphe.nom_affiche, n=nombre),
                  f"retirer_graphe:{graphe.identifiant}")
        return
    a.retirer_graphe(graphe.identifiant)
    _decrire()


@_protege
def appliquer_forme(forme: dict) -> None:
    _atelier().appliquer_forme(forme)
    _decrire()
    P.dire(tr("Mise en forme appliquée."), "success")


@_protege
def axe_y(geste: str, identifiant: str = "") -> None:
    a = _atelier()
    if geste == "ajouter":
        nouveau = a.ajouter_axe_y()
        P.dire(tr("Axe {axe} ajouté : choisissez-le dans la fiche des courbes "
                  "qui doivent l'utiliser.").format(axe=nouveau), "info")
    else:
        nombre = a.retirer_axe_y(identifiant)
        if nombre:
            P.dire(trn("{n} courbe ramenée sur l'axe y1.", "{n} courbes ramenées sur l'axe y1.",
                       nombre).format(n=nombre), "info")
    _decrire()


@_protege
def zoomer(x0, y0, x1, y1) -> None:
    if _atelier().zoomer(float(x0), float(y0), float(x1), float(y1)):
        _decrire()


@_protege
def zoom(geste: str) -> None:
    a = _atelier()
    if geste == "figer":
        if not a.figer_zoom():
            raise sc.ErreurCourbes(tr("Aucun zoom à figer : tracez d'abord un rectangle sur "
                                      "le graphe."))
        P.dire(tr("Zoom recopié dans les bornes des axes du graphe."), "success")
    else:
        a.vue_entiere()
    _decrire()


# =============================================================================
# Enregistrer, exporter
# =============================================================================

@_protege
def enregistrer() -> None:
    a = _atelier()
    if a.chemin_modele is None or a.autonome:
        demander_nom("enregistrer")
        return
    chemin = a.enregistrer()
    _decrire(image=False)
    P.dire(tr("Modèle enregistré : {nom}").format(nom=chemin.name), "success")


def demander_nom(mode: str) -> None:
    a = _atelier()
    P.state.crb_nom_mode = mode
    P.state.crb_nom = (a.nom_de_base() if mode != "autonome" else "")
    P.state.crb_tous = False
    P.state.crb_remplacer = False
    P.state.crb_dlg_nom = True


@_protege
def valider_nom() -> None:
    a = _atelier()
    s = P.state
    mode, nom, tous = s.crb_nom_mode, s.crb_nom or "", bool(s.crb_tous)
    if mode == "enregistrer":
        ecrits = [a.enregistrer(nom, remplacer=bool(s.crb_remplacer))]
    elif mode in ("png", "jpeg"):
        ecrits = a.exporter_image(nom, mode, tous)
    elif mode == "csv":
        ecrits = a.exporter_csv(nom, tous)
    else:
        ecrits = [a.exporter_autonome(nom)]
    s.crb_dlg_nom = False
    _decrire(image=mode == "enregistrer" and a.autonome)
    P.dire(tr("Écrit : {fichiers}").format(fichiers=", ".join(p.name for p in ecrits)),
           "success")


# =============================================================================
# Installation et page
# =============================================================================

def installer(server, ctx, dire) -> None:
    """Branche la page sur l'appli (appelé une fois par hub_web)."""
    P.server, P.state, P.ctx, P.dire = server, server.state, ctx, dire
    s = server.state
    s.crb = {}
    s.crb_image = ""
    s.crb_messages = []
    s.crb_colonnes = {}
    s.crb_fichiers = []
    s.crb_forme = {}
    s.crb_courbes_choix = []
    s.crb_choix = sc.choix()
    s.crb_onglet = "sources"
    s.crb_ajout = None
    s.crb_selection = ""
    s.crb_edit = None
    s.crb_dlg_courbe = False
    s.crb_dlg_nom = False
    s.crb_nom = ""
    s.crb_nom_mode = ""
    s.crb_tous = False
    s.crb_remplacer = False
    s.crb_dlg_confirmer = False
    s.crb_confirmer = ""
    s.crb_confirmer_action = ""
    # Z8 : le rectangle de zoom reste dans le navigateur.
    s.crb_z0 = None
    s.crb_z1 = None
    s.client_only("crb_z0", "crb_z1")
    server.trigger("crb_zoom")(zoomer)
    server.trigger("crb_regler")(regler_source)
    server.trigger("crb_geste")(geste_courbe)
    server.trigger("crb_editer")(editer_courbe)
    server.trigger("crb_axe")(axe_y)
    if ctx.config is not None:
        _decrire(image=True)


_GLISSER = ("crb_z0 && (crb_z1 = [$event.offsetX, $event.offsetY])")
_LACHER = ("crb_z0 && crb_z1 && trigger('crb_zoom', ["
           "crb_z0[0] * $event.target.naturalWidth / $event.target.clientWidth, "
           "crb_z0[1] * $event.target.naturalHeight / $event.target.clientHeight, "
           "crb_z1[0] * $event.target.naturalWidth / $event.target.clientWidth, "
           "crb_z1[1] * $event.target.naturalHeight / $event.target.clientHeight]); "
           "crb_z0 = null; crb_z1 = null")
_RECTANGLE = ("crb_z0 && crb_z1 ? `position:absolute;pointer-events:none;"
              "border:1px dashed #1976d2;background:rgba(25,118,210,.15);"
              "left:${Math.min(crb_z0[0], crb_z1[0])}px;top:${Math.min(crb_z0[1], crb_z1[1])}px;"
              "width:${Math.abs(crb_z1[0] - crb_z0[0])}px;"
              "height:${Math.abs(crb_z1[1] - crb_z0[1])}px` : 'display:none'")


def _onglet_sources() -> None:
    with html.Div(v_if="crb_onglet === 'sources'"):
        v3.VAlert(tr("Un export autonome ne relit aucun fichier : ses données sont dans le "
                     "modèle. « Enregistrer sous » en fait un modèle ordinaire."),
                  v_if="crb.autonome", type="info", variant="tonal", density="compact",
                  classes="mb-2")
        with html.Div(v_if="!crb.autonome", classes="d-flex align-center mb-2"):
            v3.VAutocomplete(v_model=("crb_ajout",), items=("crb_fichiers",),
                             label=tr("Fichier de l'étude (.csv, .xlsx)"), density="compact",
                             hide_details=True,
                             no_data_text=tr("Aucun fichier : choisissez une étude, ou "
                                             "ouvrez un .csv depuis sa page."))
            v3.VBtn(tr("Ajouter"), prepend_icon="mdi-plus", variant="tonal", classes="ml-2",
                    click=ajouter_source, disabled=("!crb_ajout",))
        with v3.VCard(v_for="src in crb.sources", key="src.identifiant", variant="outlined",
                      classes="mb-2"):
            with v3.VCardText(classes="pa-2"):
                with html.Div(classes="d-flex align-center"):
                    html.Div("{{ src.nom }}", classes="text-subtitle-2",
                             title=("src.chemin",))
                    v3.VSpacer()
                    v3.VBtn(icon="mdi-close", size="small", variant="text",
                            title=tr("Retirer la source"), disabled=("crb.autonome",),
                            click=(retirer_source, "[src.identifiant]"))
                html.Div("{{ src.etat }}", classes=("src.erreur ? 'text-error text-caption' "
                                                    ": 'text-caption'",))
                with html.Div(v_if="!crb.autonome", classes="d-flex mt-1"):
                    v3.VSelect(model_value=("src.separateur",), items=("crb_choix.separateurs",),
                               label=tr("Séparateur"), density="compact", hide_details=True,
                               v_if="!src.xlsx", classes="mr-1",
                               update_modelValue="trigger('crb_regler', [src.identifiant, "
                                                 "$event, src.decimale, src.feuille])")
                    v3.VSelect(model_value=("src.decimale",), items=("crb_choix.decimales",),
                               label=tr("Décimale"), density="compact", hide_details=True,
                               classes="mr-1",
                               update_modelValue="trigger('crb_regler', [src.identifiant, "
                                                 "src.separateur, $event, src.feuille])")
                    v3.VSelect(model_value=("src.feuille",), items=("src.feuilles",),
                               label=tr("Feuille"), density="compact", hide_details=True,
                               v_if="src.xlsx",
                               update_modelValue="trigger('crb_regler', [src.identifiant, "
                                                 "src.separateur, src.decimale, $event])")
        v3.VBtn(tr("Relire les sources"), prepend_icon="mdi-refresh", variant="text",
                v_if="crb.sources && crb.sources.length && !crb.autonome", click=relire)


def _onglet_courbes() -> None:
    with html.Div(v_if="crb_onglet === 'courbes'"):
        with html.Div(classes="d-flex flex-wrap mb-2", style="gap:4px"):
            v3.VBtn(tr("Courbe"), prepend_icon="mdi-chart-line", variant="tonal", size="small",
                    click=(ajouter_courbe, "['colonnes']"),
                    title=tr("Deux colonnes d'un fichier (colonnes 1 et 2 au départ)"))
            v3.VBtn(tr("Calculée"), prepend_icon="mdi-calculator", variant="tonal", size="small",
                    click=(ajouter_courbe, "['calculee']"),
                    title=tr("A op B, ou Y de B en fonction du Y de A (courbe choisie = A)"))
            v3.VBtn(tr("Spectre"), prepend_icon="mdi-sine-wave", variant="tonal", size="small",
                    click=(ajouter_courbe, "['spectre']"),
                    title=tr("FFT de la courbe choisie, dans un graphe de spectres"))
        html.Div(tr("Aucune courbe."), v_if="!crb.courbes || !crb.courbes.length",
                 classes="text-caption")
        with v3.VList(density="compact", classes="pa-0"):
            with v3.VListItem(v_for="c in crb.courbes", key="c.identifiant",
                              active=("crb_selection === c.identifiant",),
                              click="crb_selection = c.identifiant",
                              classes=("c.autre_graphe ? 'text-disabled' : ''",)):
                with v3.Template(v_slot_prepend=True):
                    v3.VCheckboxBtn(model_value=("c.visible",), density="compact",
                                    update_modelValue="trigger('crb_geste', [$event ? 'montrer' "
                                                      ": 'masquer', c.identifiant])")
                v3.VListItemTitle("{{ c.identifiant }} · {{ c.libelle }}")
                v3.VListItemSubtitle(tr("{{ c.definition }} — {{ c.traitement }} — "
                                        "{{ c.graphe }}, axe {{ c.axe }}"))
                with v3.Template(v_slot_append=True):
                    v3.VBtn(icon="mdi-pencil", size="x-small", variant="text", title=tr("Modifier"),
                            click="trigger('crb_editer', [c.identifiant])")
                    with v3.VMenu():
                        with v3.Template(v_slot_activator="{ props }"):
                            v3.VBtn(icon="mdi-dots-vertical", size="x-small", variant="text",
                                    v_bind="props")
                        with v3.VList(density="compact"):
                            for geste, texte in (("monter", tr("Monter")),
                                                 ("descendre", tr("Descendre")),
                                                 ("dupliquer", tr("Dupliquer")),
                                                 ("retirer", tr("Retirer"))):
                                v3.VListItem(title=texte, click=f"trigger('crb_geste', "
                                                                f"['{geste}', c.identifiant])")


def _onglet_forme() -> None:
    with html.Div(v_if="crb_onglet === 'forme'"):
        f = "crb_forme"
        v3.VTextField(v_model=(f"{f}.nom",), label=tr("Nom du graphe (onglet, fichiers exportés)"),
                      density="compact", hide_details=True, classes="mb-2")
        v3.VTextField(v_model=(f"{f}.titre",), label=tr("Titre"), density="compact",
                      hide_details=True, classes="mb-2")
        html.Div(tr("Axe X"), classes="text-overline")
        with html.Div(classes="d-flex", style="gap:4px"):
            v3.VTextField(v_model=(f"{f}.x_libelle",), label=tr("Libellé"), density="compact",
                          hide_details=True)
            v3.VTextField(v_model=(f"{f}.x_min",), label="min", density="compact",
                          hide_details=True, style="max-width:90px")
            v3.VTextField(v_model=(f"{f}.x_max",), label="max", density="compact",
                          hide_details=True, style="max-width:90px")
            v3.VCheckbox(v_model=(f"{f}.x_log",), label="log", density="compact",
                         hide_details=True, style="max-width:80px")
        with html.Div(classes="d-flex align-center"):
            html.Div(tr("Axes Y"), classes="text-overline")
            v3.VSpacer()
            v3.VBtn(tr("Axe Y"), prepend_icon="mdi-plus", size="x-small", variant="text",
                    click="trigger('crb_axe', ['ajouter'])")
        with v3.VCard(v_for="ax in crb_forme.axes_y", key="ax.identifiant", variant="outlined",
                      classes="mb-1"):
            with v3.VCardText(classes="pa-2"):
                with html.Div(classes="d-flex align-center", style="gap:4px"):
                    html.B("{{ ax.identifiant }}")
                    v3.VTextField(v_model=("ax.libelle",), label=tr("Libellé"), density="compact",
                                  hide_details=True)
                    v3.VBtn(icon="mdi-close", size="x-small", variant="text",
                            v_if="ax.identifiant !== 'y1'", title=tr("Retirer l'axe"),
                            click="trigger('crb_axe', ['retirer', ax.identifiant])")
                with html.Div(classes="d-flex mt-1", style="gap:4px"):
                    v3.VSelect(v_model=("ax.cote",), items=("crb_choix.cotes",), label=tr("Côté"),
                               density="compact", hide_details=True)
                    v3.VTextField(v_model=("ax.min",), label="min", density="compact",
                                  hide_details=True, style="max-width:80px")
                    v3.VTextField(v_model=("ax.max",), label="max", density="compact",
                                  hide_details=True, style="max-width:80px")
                    v3.VCheckbox(v_model=("ax.log",), label="log", density="compact",
                                 hide_details=True, style="max-width:70px")
                v3.VSelect(v_model=("ax.grille",), items=("crb_choix.grilles",), label=tr("Grille"),
                           density="compact", hide_details=True, classes="mt-1",
                           v_if="ax.identifiant !== 'y1'")
        with html.Div(classes="d-flex flex-wrap", style="gap:0 12px"):
            v3.VCheckbox(v_model=(f"{f}.grille",), label=tr("Grille"), density="compact",
                         hide_details=True)
            v3.VCheckbox(v_model=(f"{f}.aligner_zeros",), label=tr("Aligner les zéros"),
                         density="compact", hide_details=True)
            v3.VCheckbox(v_model=(f"{f}.legende",), label=tr("Légende"), density="compact",
                         hide_details=True)
        v3.VSelect(v_model=(f"{f}.position_legende",), items=("crb_choix.positions",),
                   label=tr("Position de la légende"), density="compact", hide_details=True,
                   classes="mb-2")
        html.Div(tr("Export"), classes="text-overline")
        with html.Div(classes="d-flex", style="gap:4px"):
            v3.VTextField(v_model=(f"{f}.largeur_cm",), label=tr("largeur (cm)"), density="compact",
                          hide_details=True)
            v3.VTextField(v_model=(f"{f}.hauteur_cm",), label=tr("hauteur (cm)"), density="compact",
                          hide_details=True)
            v3.VTextField(v_model=(f"{f}.dpi",), label="dpi", density="compact",
                          hide_details=True)
        with html.Div(classes="d-flex mt-1", style="gap:4px"):
            v3.VSelect(v_model=(f"{f}.csv_separateur",), label=tr("CSV : séparateur"),
                       items=(js_choix([("« ; »", ";"), ("« , »", ","),
                                        (tr("tabulation"), "\t")]),),
                       density="compact", hide_details=True)
            v3.VSelect(v_model=(f"{f}.csv_decimale",), label=tr("CSV : décimale"),
                       items=(js_choix([("« , »", ","), ("« . »", ".")]),),
                       density="compact", hide_details=True)
        v3.VBtn(tr("Appliquer"), color="primary", classes="mt-3",
                click=(appliquer_forme, "[crb_forme]"))


def _fiche_courbe() -> None:
    """Boîte d'une courbe : définition, traitement (ordre T5), apparence."""
    e = "crb_edit"
    with v3.VDialog(v_model=("crb_dlg_courbe",), max_width=720, scrollable=True):
        with v3.VCard(v_if=e):
            v3.VCardTitle(tr("Courbe {{ crb_edit.identifiant }}"))
            with v3.VCardText():
                html.Div(tr("Définition"), classes="text-overline")
                v3.VSelect(v_model=(f"{e}.nature",), items=("crb_choix.natures",),
                           label=tr("Nature"), density="compact", hide_details=True, classes="mb-2")
                with html.Div(v_if=f"{e}.nature === 'colonnes'"):
                    v3.VSelect(v_model=(f"{e}.source",), label=tr("Fichier"), density="compact",
                               hide_details=True, classes="mb-2",
                               items=("crb.sources.map(s => ({value: s.identifiant, "
                                      "title: s.nom}))",))
                    for axe in ("x", "y"):
                        v3.VAutocomplete(
                            v_model=(f"{e}.{axe}",), label=tr("Colonne {axe}")
                                                           .format(axe=axe.upper()),
                            density="compact", hide_details=True, classes="mb-2",
                            items=(f"(crb_colonnes[{e}.source] || []).concat({e}.perdue_{axe} "
                                   f"? [{{value: {sc.GARDER}, title: {e}.perdue_{axe}}}] : [])",))
                with html.Div(v_if=f"{e}.nature !== 'colonnes'"):
                    v3.VSelect(v_model=(f"{e}.a",), items=(f"{e}.candidates",),
                               label=(f"{e}.nature === 'croisee' ? "
                                      f"{js_chaine(tr('Courbe A (donne X)'))} : "
                                      f"{e}.nature === 'spectre' ? "
                                      f"{js_chaine(tr('Courbe analysée'))} : "
                                      f"{js_chaine(tr('Courbe A'))}",),
                               density="compact", hide_details=True, classes="mb-2")
                    v3.VSelect(v_model=(f"{e}.operateur",), items=("crb_choix.operateurs",),
                               label=tr("Opérateur"), density="compact", hide_details=True,
                               classes="mb-2", v_if=f"{e}.nature === 'operation'")
                    v3.VSelect(v_model=(f"{e}.b",), items=(f"{e}.candidates",),
                               label=(f"{e}.nature === 'croisee' ? "
                                      f"{js_chaine(tr('Courbe B (donne Y)'))} : "
                                      f"{js_chaine(tr('Courbe B'))}",),
                               density="compact", hide_details=True, classes="mb-2",
                               v_if=f"{e}.nature === 'operation' || {e}.nature === 'croisee'")
                    html.Div(tr("Une courbe calculée combine les courbes TELLES QU'ELLES SONT "
                                "TRACÉES (après leur traitement) ; B est interpolée sur les X "
                                "de A."), v_if=f"{e}.nature !== 'spectre'",
                             classes="text-caption mb-2")
                with html.Div(v_if=f"{e}.nature === 'spectre'"):
                    with html.Div(classes="d-flex", style="gap:4px"):
                        v3.VSelect(v_model=(f"{e}.fft_grandeur",), items=("crb_choix.grandeurs",),
                                   label=tr("Grandeur"), density="compact", hide_details=True)
                        v3.VSelect(v_model=(f"{e}.fft_fenetre",), items=("crb_choix.fenetres",),
                                   label=tr("Fenêtre"), density="compact", hide_details=True)
                    with html.Div(classes="d-flex mt-1", style="gap:4px"):
                        v3.VTextField(v_model=(f"{e}.fft_debut",), label=tr("X de début"),
                                      placeholder=tr("début"), density="compact",
                                      hide_details=True)
                        v3.VTextField(v_model=(f"{e}.fft_fin",), label=tr("X de fin"),
                                      placeholder=tr("fin"), density="compact", hide_details=True)
                    v3.VCheckbox(v_model=(f"{e}.fft_retrait_moyenne",), density="compact",
                                 hide_details=True,
                                 label=tr("Retirer la moyenne (sinon la raie à 0 Hz "
                                          "écrase le reste)"))
                    html.Div(tr("Résolution Δf = 1 / durée analysée ; elle est écrite dans "
                                "les messages."), classes="text-caption")

                html.Div(tr("Traitement, dans cet ordre"), classes="text-overline mt-2")
                with html.Div(v_if=f"{e}.nature !== 'spectre'"):
                    with html.Div(classes="d-flex", style="gap:4px"):
                        v3.VSelect(v_model=(f"{e}.operation",), items=("crb_choix.operations",),
                                   label=tr("1. Opération"), density="compact", hide_details=True)
                        v3.VSelect(v_model=(f"{e}.methode_derivee",),
                                   items=("crb_choix.methodes",), label=tr("méthode de dérivée"),
                                   density="compact", hide_details=True,
                                   disabled=(f"{e}.operation !== 'derivee'",))
                    with html.Div(classes="d-flex mt-1", style="gap:4px"):
                        v3.VCombobox(v_model=(f"{e}.cfc",), items=("crb_choix.cfc",),
                                     label=tr("2. Filtre CFC (vide = aucun)"), density="compact",
                                     hide_details=True, clearable=True)
                        v3.VSelect(v_model=(f"{e}.temps_en_s",), items=("crb_choix.unites_temps",),
                                   label=tr("unité de X (filtre)"), density="compact",
                                   hide_details=True)
                    html.Div(tr("Filtre actuel : {{ crb_edit.cfc_description }}"),
                             classes="text-caption")
                html.Div(tr("Spectre : dérivée, intégrale et filtre CFC ne s'appliquent pas "
                            "(filtrez la courbe analysée)."), v_if=f"{e}.nature === 'spectre'",
                         classes="text-caption text-warning")
                with html.Div(classes="d-flex mt-1 align-center", style="gap:4px"):
                    v3.VTextField(v_model=(f"{e}.moyenne_glissante",), type="number",
                                  label=tr("moyenne glissante (points, 0 = aucune)"),
                                  density="compact", hide_details=True)
                    v3.VCheckbox(v_model=(f"{e}.remise_a_zero",), label=tr("3. remise à zéro"),
                                 density="compact", hide_details=True)
                    v3.VCheckbox(v_model=(f"{e}.valeur_absolue",), label=tr("valeur absolue"),
                                 density="compact", hide_details=True)
                with html.Div(classes="d-flex mt-1", style="gap:4px"):
                    for champ, texte in (("facteur_x", tr("4. facteur X")),
                                         ("decalage_x", tr("décalage X")),
                                         ("facteur_y", tr("facteur Y")),
                                         ("decalage_y", tr("décalage Y"))):
                        v3.VTextField(v_model=(f"{e}.{champ}",), label=texte, density="compact",
                                      hide_details=True)

                html.Div(tr("Apparence"), classes="text-overline mt-2")
                with html.Div(classes="d-flex", style="gap:4px"):
                    v3.VTextField(v_model=(f"{e}.libelle",), 
                                  label=tr("Libellé (vide = automatique)"),
                                  density="compact", hide_details=True)
                    v3.VCheckbox(v_model=(f"{e}.visible",), label=tr("tracer"), density="compact",
                                 hide_details=True, style="max-width:110px")
                with html.Div(classes="d-flex mt-1 align-center", style="gap:4px"):
                    v3.VSelect(v_model=(f"{e}.graphe",), items=("crb.graphes",), label=tr("Graphe"),
                               density="compact", hide_details=True)
                    v3.VSelect(v_model=(f"{e}.axe",), items=(f"{e}.axes",), label=tr("Axe Y"),
                               density="compact", hide_details=True,
                               hint=tr("axes du graphe d'origine ; un autre graphe : y1"))
                    v3.VSelect(v_model=(f"{e}.style",), items=("crb_choix.styles",),
                               label=tr("Trait"),
                               density="compact", hide_details=True)
                    v3.VTextField(v_model=(f"{e}.epaisseur",), label=tr("Épaisseur"),
                                  density="compact", hide_details=True, style="max-width:90px")
                with html.Div(classes="d-flex mt-1 align-center", style="gap:4px"):
                    v3.VTextField(v_model=(f"{e}.couleur",), 
                                  label=tr("Couleur (vide = automatique)"),
                                  density="compact", hide_details=True)
                    html.Input(type="color", value=(f"{e}.couleur || '#1f77b4'",),
                               input=f"{e}.couleur = $event.target.value",
                               style="width:42px;height:32px;border:none;background:none")
            with v3.VCardActions():
                v3.VSpacer()
                v3.VBtn(tr("Annuler"), click="crb_dlg_courbe = false")
                v3.VBtn(tr("Appliquer"), color="primary", click=(appliquer_courbe, "[crb_edit]"))


def _dialogues() -> None:
    _fiche_courbe()
    with v3.VDialog(v_model=("crb_dlg_nom",), max_width=520):
        with v3.VCard():
            v3.VCardTitle("{{ {enregistrer: " + js_chaine(tr("Enregistrer le modèle sous"))
                          + ", png: " + js_chaine(tr("Image PNG"))
                          + ", jpeg: " + js_chaine(tr("Image JPEG"))
                          + ", csv: " + js_chaine(tr("Courbes en CSV"))
                          + ", autonome: " + js_chaine(tr("Export autonome (données figées)"))
                          + "}[crb_nom_mode] }}")
            with v3.VCardText():
                html.Div(tr("Dans : {{ crb.dossier }}"), classes="text-caption mb-2")
                v3.VTextField(v_model=("crb_nom",), label=tr("Nom du fichier"),
                              placeholder=("crb_nom_mode === 'autonome' ? "
                                           + js_chaine(tr("(vide : nom daté)")) + " : ''",),
                              density="compact", hide_details=True, autofocus=True)
                v3.VCheckbox(v_model=("crb_tous",), density="compact", hide_details=True,
                             v_if="['png', 'jpeg', 'csv'].includes(crb_nom_mode) "
                                  "&& crb.graphes_nombre > 1",
                             label=tr("Tous les graphes (un fichier par graphe)"))
                v3.VCheckbox(v_model=("crb_remplacer",), density="compact", hide_details=True,
                             v_if="crb_nom_mode === 'enregistrer'",
                             label=tr("Remplacer s'il existe (seulement un modèle de courbes)"))
                html.Div(tr("Un export ne remplace jamais un fichier existant."),
                         v_if="crb_nom_mode !== 'enregistrer'", classes="text-caption")
            with v3.VCardActions():
                v3.VSpacer()
                v3.VBtn(tr("Annuler"), click="crb_dlg_nom = false")
                v3.VBtn(tr("Écrire"), color="primary", click=valider_nom)
    with v3.VDialog(v_model=("crb_dlg_confirmer",), max_width=520):
        with v3.VCard():
            v3.VCardTitle(tr("Confirmer"))
            v3.VCardText("{{ crb_confirmer }}")
            with v3.VCardActions():
                v3.VSpacer()
                v3.VBtn(tr("Non"), click="crb_dlg_confirmer = false")
                v3.VBtn(tr("Oui"), color="error", click=confirmer)


def page() -> None:
    """La page Courbes (appelée dans le contenu de la mise en page de hub_web)."""
    with html.Div(v_if="page === 'courbes'", style="display:flex;height:calc(100vh - 96px)"):
        with html.Div(style="width:440px;overflow:auto;border-right:1px solid "
                            "rgba(128,128,128,.3)", classes="pa-2"):
            with v3.VTabs(v_model=("crb_onglet",), density="compact", grow=True):
                v3.VTab(tr("Sources"), value="sources")
                v3.VTab(tr("Courbes"), value="courbes")
                v3.VTab(tr("Mise en forme"), value="forme")
            with html.Div(classes="pt-2"):
                _onglet_sources()
                _onglet_courbes()
                _onglet_forme()
        with html.Div(style="flex:1;overflow:auto", classes="pa-2"):
            with html.Div(classes="d-flex align-center flex-wrap", style="gap:4px"):
                html.Div("{{ crb.titre }}", classes="text-h6 mr-2", title=("crb.chemin_modele",))
                v3.VChip(tr("lecture…"), v_if="crb.en_lecture && crb.en_lecture.length",
                         size="small", color="info")
                v3.VSpacer()
                v3.VBtn(tr("Nouveau"), prepend_icon="mdi-file-outline", variant="text",
                        size="small", click=nouveau)
                v3.VBtn(tr("Enregistrer"), prepend_icon="mdi-content-save", variant="text",
                        size="small", click=enregistrer)
                v3.VBtn(tr("Enregistrer sous"), variant="text", size="small",
                        click=(demander_nom, "['enregistrer']"))
                with v3.VMenu():
                    with v3.Template(v_slot_activator="{ props }"):
                        v3.VBtn(tr("Exporter"), prepend_icon="mdi-export", variant="tonal",
                                size="small", v_bind="props")
                    with v3.VList(density="compact"):
                        for mode, texte in (("png", tr("Image PNG")), ("jpeg", tr("Image JPEG")),
                                            ("csv", tr("Courbes en CSV")),
                                            ("autonome", tr("Export autonome (données figées)"))):
                            v3.VListItem(title=texte, click=(demander_nom, f"['{mode}']"))
            with html.Div(classes="d-flex align-center", style="gap:4px"):
                with v3.VTabs(model_value=("crb.graphe_actif",), density="compact",
                              update_modelValue=(choisir_graphe, "[$event]")):
                    v3.VTab("{{ g.title }}", v_for="g in crb.graphes", key="g.value",
                            value=("g.value",))
                v3.VBtn(icon="mdi-plus", size="small", variant="text", title=tr("Nouveau graphe"),
                        click=ajouter_graphe)
                v3.VBtn(icon="mdi-minus", size="small", variant="text",
                        title=tr("Retirer le graphe affiché"), click=retirer_graphe,
                        disabled=("crb.graphes_nombre < 2",))
                v3.VSpacer()
                v3.VBtn(tr("Vue entière"), prepend_icon="mdi-fit-to-screen", size="small",
                        variant="text", click=(zoom, "['entiere']"), disabled=("!crb.zoom",))
                v3.VBtn(tr("Figer le zoom"), prepend_icon="mdi-pin", size="small",
                        variant="text", click=(zoom, "['figer']"), disabled=("!crb.zoom",))
            with html.Div(style="position:relative;display:inline-block;max-width:100%"):
                html.Img(src=("crb_image",), v_if="crb_image", draggable="false",
                         style="max-width:100%;user-select:none;cursor:crosshair;display:block",
                         mousedown="crb_z0 = [$event.offsetX, $event.offsetY]; crb_z1 = null",
                         mousemove=_GLISSER, mouseup=_LACHER,
                         mouseleave="crb_z0 = null; crb_z1 = null")
                html.Div(style=(_RECTANGLE,))
            html.Div(tr("Tracez un rectangle sur le graphe pour zoomer. Le zoom ne change pas "
                        "le modèle tant qu'il n'est pas figé."), classes="text-caption",
                     v_if="crb_image")
            with html.Div(v_if="crb_messages.length", classes="mt-2"):
                html.Div(tr("Messages"), classes="text-overline")
                html.Div("{{ m }}", v_for="m in crb_messages", key="m", classes="text-body-2")
    _dialogues()
