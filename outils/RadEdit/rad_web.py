# -*- coding: utf-8 -*-
"""
================================================================================
RadEdit — rad_web.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 0.2 (2026-12-16 : textes affichés en anglais, voir G20 de rad_gui) ;
          0.1 (2026-12-14) — RadEdit web, premier pas (lot 7 du serveur)
================================================================================

ROLE DU MODULE
--------------
RadEdit dans un navigateur, appli web SEPAREE et autonome (décision D1
révisée) : éditeur Monaco (trame-code, l'éditeur de VS Code), sommaire des
mots-clés cliquable, enregistrement fidèle. C'est le premier pas prévu par la
conception (section 5ter) ; l'insertion de cartes et les bibliothèques de
matériaux et de contacts viendront ensuite, sur le même cœur.

Ouverture : https://<serveur>:7072/?fichier=/etudes/<projet>/<étude>/....rad
SimulHub serveur produit ce lien (outil radedit, « lien:@radedit/... »).

Lancement (conteneur radedit) :
    python rad_web.py --server --host 0.0.0.0 --port 8080
Variables : RADEDIT_RACINE (défaut /etudes), RADEDIT_EXTENSIONS (défaut
.rad), RADEDIT_SAUVEGARDE (mode F4, défaut dossier_cache).

PLACE DANS L'ARCHITECTURE
-------------------------
Affichage seul ; toute la logique est dans rad_session (H1–H4), et toute
écriture dans rad_fichier (F1–F6). Pas de mot de passe ici : seul le proxy
Caddy (port 7072, même mot de passe que SimulHub) est publié.

INVARIANTS
----------
H5  Le texte de l'éditeur n'est PAS synchronisé à chaque frappe (un deck de
    150 000 lignes pèse plusieurs Mo) : il est lu dans l'éditeur au moment
    d'enregistrer, et envoyé une fois.
H6  Un deck modifié et non enregistré n'est jamais remplacé par l'ouverture
    d'un autre : l'ouverture est refusée tant qu'on n'a pas choisi
    d'abandonner les modifications.
H7  Toute erreur est montrée (bandeau), jamais avalée.
LIMITE CONNUE : comme pour SimulHub web, l'état est commun à tous les onglets
ouverts sur RadEdit web : un seul deck à la fois.
================================================================================
"""

from __future__ import annotations

# Chantier R : rend le paquet commun radcoeur/ trouvable (avant tout import
# de radcoeur). Voir rad_racine.py, Q1 et Q2.
import rad_racine  # noqa: F401,E402

import os
import traceback
from urllib.parse import parse_qs

from trame.app import get_server
from trame.ui.vuetify3 import SinglePageWithDrawerLayout
from trame.widgets import client, code, html
from trame.widgets import vuetify3 as v3

from radcoeur import rad_fichier
import rad_session

__version__ = "0.3"  # 0.3 (2026-12-18) : imports vers radcoeur, chantier R

RACINE = os.environ.get("RADEDIT_RACINE", "/etudes")
EXTENSIONS = tuple(e.strip() for e in os.environ.get("RADEDIT_EXTENSIONS", ".rad").split(",")
                   if e.strip())
MODE = os.environ.get("RADEDIT_SAUVEGARDE", rad_fichier.MODE_DOSSIER_CACHE)

server = get_server(client_type="vue3")
state, ctrl = server.state, server.controller

state.trame__title = "RadEdit"
state.nom = ""
state.chemin = ""
state.texte_initial = ""
state.version_texte = 0          # change à chaque chargement : force Monaco
state.modifie = False
state.sommaire = []
state.filtre = ""
state.message = ""
state.message_couleur = "info"
state.message_visible = False
state.dlg_conflit = False
state.dlg_abandon = False
state.chemin_en_attente = ""
state.infos = ""


class _Contexte:
    session: rad_session.Session | None = None


ctx = _Contexte()


def _dire(texte: str, couleur: str = "info") -> None:
    state.message, state.message_couleur, state.message_visible = texte, couleur, True


def _protege(fonction):
    """H7."""
    def enveloppe(*args, **kwargs):
        try:
            return fonction(*args, **kwargs)
        except rad_fichier.ErreurFichier as erreur:
            _dire(str(erreur), "error")
        except Exception as erreur:   # noqa: BLE001 — H7
            traceback.print_exc()
            _dire(f"Unexpected error ({erreur.__class__.__name__}): {erreur}", "error")
    enveloppe.__name__ = fonction.__name__
    return enveloppe


def _afficher(session: rad_session.Session) -> None:
    ctx.session = session
    doc = session.document
    state.nom = session.chemin.name
    state.chemin = str(session.chemin)
    state.texte_initial = doc.texte
    state.version_texte += 1
    state.modifie = False
    state.sommaire = [{"ligne": e.ligne, "mot": e.mot_cle, "libelle": e.libelle}
                      for e in session.entrees]
    fin = "Windows (CRLF)" if doc.fin_de_ligne == "\r\n" else "Unix (LF)"
    state.infos = f"{doc.nombre_de_lignes} lines · {fin} line endings" + (
        " · MIXED line endings: they will be made uniform when saved"
        if doc.melange else "")


@_protege
def ouvrir(chemin: str, abandonner: bool = False) -> None:
    """Ouvre un deck (H1), sauf si le deck courant a des modifications (H6)."""
    if state.modifie and not abandonner and chemin != state.chemin:
        state.chemin_en_attente = chemin
        state.dlg_abandon = True
        return
    state.dlg_abandon = False
    _afficher(rad_session.ouvrir(chemin, RACINE, EXTENSIONS))


@_protege
def ouvrir_depuis_adresse(recherche: str) -> None:
    """Lit « ?fichier=... » de l'adresse de la page, au chargement."""
    chemin = parse_qs((recherche or "").lstrip("?")).get("fichier", [""])[0]
    if chemin:
        ouvrir(chemin)
    elif ctx.session is None:
        _dire("Open RadEdit from SimulHub (RadEdit button on a .rad file).", "info")


@_protege
def enregistrer(texte: str, forcer: bool = False) -> None:
    """H5 : `texte` est lu dans l'éditeur au moment du clic."""
    if ctx.session is None:
        return
    try:
        sauvegarde = rad_session.enregistrer(ctx.session, texte, MODE, forcer)
    except rad_session.ErreurConflit as erreur:
        state.dlg_conflit = True
        _dire(str(erreur), "warning")
        return
    state.dlg_conflit = False
    state.modifie = False
    doc = ctx.session.document
    state.infos = f"{doc.nombre_de_lignes} lines · line endings " + (
        "Windows (CRLF)" if doc.fin_de_ligne == "\r\n" else "Unix (LF)")
    state.sommaire = [{"ligne": e.ligne, "mot": e.mot_cle, "libelle": e.libelle}
                      for e in ctx.session.entrees]
    _dire(f"{state.nom} saved" + (" (copy of the previous version: "
                                  f"{sauvegarde.parent.name}/{sauvegarde.name})"
                                  if sauvegarde else "") + ".", "success")


@_protege
def recharger() -> None:
    if ctx.session is not None:
        _afficher(rad_session.ouvrir(ctx.session.chemin, RACINE, EXTENSIONS))
        state.dlg_conflit = False
        _dire("Deck reloaded from disk.", "info")


# Expression JS qui lit le texte dans l'éditeur (H5).
TEXTE_EDITEUR = "trame.refs.editeur.editor.getValue()"
ALLER_A = ("trame.refs.editeur.editor.revealLineInCenter(e.ligne);"
           "trame.refs.editeur.editor.setPosition({lineNumber: e.ligne, column: 1});"
           "trame.refs.editeur.editor.focus()")


with SinglePageWithDrawerLayout(server, theme=("'dark'",)) as mise_en_page:
    client.ClientTriggers(mounted=(ouvrir_depuis_adresse, "[window.location.search]"))
    mise_en_page.title.set_text("RadEdit")
    with mise_en_page.toolbar:
        html.Span("{{ nom }}{{ modifie ? ' *' : '' }}", classes="ml-4 text-subtitle-1")
        html.Span("{{ infos }}", classes="ml-4 text-caption")
        v3.VSpacer()
        v3.VBtn("Reload", prepend_icon="mdi-refresh", variant="text", click=recharger,
                disabled=("!chemin",))
        v3.VBtn("Save", prepend_icon="mdi-content-save", color="primary",
                variant=("modifie ? 'flat' : 'text'",), disabled=("!chemin",),
                click=(enregistrer, f"[{TEXTE_EDITEUR}]"))

    with mise_en_page.drawer as tiroir:
        tiroir.width = 320
        v3.VTextField(v_model=("filtre",), label="Filter keywords", density="compact",
                      hide_details=True, clearable=True, classes="ma-2")
        html.Div("Outline as of the last load or save.",
                 classes="text-caption mx-2 mb-1")
        # Défilement virtuel : un deck réel compte des dizaines de milliers de
        # mots-clés (/NODE...), qu'une liste ordinaire mettrait des secondes à
        # construire.
        with v3.VVirtualScroll(
                items=("sommaire.filter(x => !filtre || "
                       "x.libelle.toLowerCase().includes(filtre.toLowerCase()))",),
                item_height=40, style="height:calc(100vh - 190px)"):
            with v3.Template(v_slot_default="{ item: e }"):
                v3.VListItem(title=("e.libelle",), subtitle=("'line ' + e.ligne",),
                             density="compact", click=ALLER_A)

    with mise_en_page.content:
        with html.Div(style="height:calc(100vh - 64px)"):
            code.Editor(
                ref="editeur", key=("version_texte",),
                value=("texte_initial",), language="plaintext", theme="vs-dark",
                options=("{fontSize: 13, renderWhitespace: 'boundary', "
                         "scrollBeyondLastLine: false, automaticLayout: true}",),
                style="height:100%",
                input="modifie = true")

        with v3.VDialog(v_model=("dlg_conflit",), max_width=560):
            with v3.VCard():
                v3.VCardTitle("The file has changed on disk")
                v3.VCardText("It was modified since it was opened. Reloading loses your changes; "
                             "replacing erases those made elsewhere.")
                with v3.VCardActions():
                    v3.VSpacer()
                    v3.VBtn("Cancel", click="dlg_conflit = false")
                    v3.VBtn("Reload", click=recharger)
                    v3.VBtn("Replace with my version", color="error",
                            click=(enregistrer, f"[{TEXTE_EDITEUR}, true]"))

        with v3.VDialog(v_model=("dlg_abandon",), max_width=560):
            with v3.VCard():
                v3.VCardTitle("Unsaved changes")
                v3.VCardText("{{ nom }} has unsaved changes. Opening another file would discard "
                             "them.")
                with v3.VCardActions():
                    v3.VSpacer()
                    v3.VBtn("Keep this file", click="dlg_abandon = false")
                    v3.VBtn("Discard and open", color="error",
                            click=(ouvrir, "[chemin_en_attente, true]"))

        with v3.VSnackbar(v_model=("message_visible",), color=("message_couleur",),
                          timeout=8000, location="bottom right", multi_line=True):
            html.Span("{{ message }}", style="white-space:pre-line")


def main() -> None:
    """Point d'entrée : options trame habituelles (--host, --port, --server)."""
    server.start(open_browser=False)


if __name__ == "__main__":
    main()
