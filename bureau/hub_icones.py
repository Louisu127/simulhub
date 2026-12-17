# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_icones.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-17 : icône « modele », Lucide « drafting-compass », 1.77.0) ;
          1.1 (2026-12-16 : icône « vue3d », Lucide « box », même version 1.77.0) ; 1.0
================================================================================

ROLE DU MODULE
--------------
Réserve des icônes de SimulHub, sous forme de TEXTE SVG. Aucune image n'est
livrée sur le disque : les icônes voyagent avec le code, ce qui convient au
fonctionnement portable (rien à installer, rien à retrouver dans un dossier).

Les dessins viennent du jeu d'icônes LUCIDE (paquet npm « lucide-static »,
version 1.77.0), recopiés sans modification. Seul le contenu de la balise
<svg> est conservé ; l'enveloppe est recomposée par `svg()`, qui y place la
couleur voulue. C'est ce qui permet de recolorer les icônes selon le thème
(clair ou sombre) sans stocker deux jeux.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_icones.py   CE MODULE : données pures, n'importe rien de Qt
          |
    hub_theme.py    transforme le texte SVG en QIcon, à la couleur du thème
          |
    hub_gui.py ...  demande une icône par son NOM FRANCAIS

INVARIANTS
----------
  J1  Les dessins sont ceux de Lucide, recopiés tels quels. On n'en dessine
      aucun à la main : un jeu homogène se lit mieux qu'un mélange, et c'est
      un choix de Louis (2026-11-20). Pour ajouter une icône, la recopier
      depuis le même paquet et noter son nom Lucide en commentaire.
  J2  Le texte de licence ci-dessous accompagne le code. La licence ISC (et MIT
      pour les icônes héritées de Feather) l'exige pour toute copie.
  J3  Les noms sont des noms de ROLE en français (« importer », « refaire »),
      pas des noms de dessin : changer de dessin pour un rôle ne touche que ce
      fichier, jamais les modules d'interface.
  J4  Aucun import de Qt ni d'un autre module de SimulHub : ce module se teste
      et se relit seul.

LICENCE DES DESSINS (recopiée du paquet lucide-static)
------------------------------------------------------
    ISC License

    Copyright (c) 2026 Lucide Icons and Contributors

    Permission to use, copy, modify, and/or distribute this software for any
    purpose with or without fee is hereby granted, provided that the above
    copyright notice and this permission notice appear in all copies.

    THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
    WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
    MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
    ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
    WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
    ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
    OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

    ---

    The following Lucide icons are derived from the Feather project:

    airplay, alert-circle, alert-octagon, alert-triangle, aperture, arrow-down-circle, arrow-down-left, arrow-down-right, arrow-down, arrow-left-circle, arrow-left, arrow-right-circle, arrow-right, arrow-up-circle, arrow-up-left, arrow-up-right, arrow-up, at-sign, calendar, cast, check, chevron-down, chevron-left, chevron-right, chevron-up, chevrons-down, chevrons-left, chevrons-right, chevrons-up, circle, clipboard, clock, code, columns, command, compass, corner-down-left, corner-down-right, corner-left-down, corner-left-up, corner-right-down, corner-right-up, corner-up-left, corner-up-right, crosshair, database, divide-circle, divide-square, dollar-sign, download, external-link, feather, frown, hash, headphones, help-circle, info, italic, key, layout, life-buoy, link-2, link, loader, lock, log-in, log-out, maximize, meh, minimize, minimize-2, minus-circle, minus-square, minus, monitor, moon, more-horizontal, more-vertical, move, music, navigation-2, navigation, octagon, pause-circle, percent, plus-circle, plus-square, plus, power, radio, rss, search, server, share, shopping-bag, sidebar, smartphone, smile, square, table-2, tablet, target, terminal, trash-2, trash, triangle, tv, type, upload, x-circle, x-octagon, x-square, x, zoom-in, zoom-out

    The MIT License (MIT) (for the icons listed above)

    Copyright (c) 2013-present Cole Bemis

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.
================================================================================
"""

from __future__ import annotations

__version__ = "1.2"

# Version du paquet Lucide d'où viennent les dessins (J1).
VERSION_LUCIDE = "1.77.0"

# Nom de rôle -> éléments SVG intérieurs (chemins, cercles...). Grille 24 x 24,
# trait de 2 unités, extrémités arrondies : ce sont les conventions de Lucide,
# reprises par l'enveloppe de svg().
ICONES: dict[str, str] = {
    # Rafraîchir (relire le disque) — Lucide « refresh-cw »
    "rafraichir": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/> <path d="M21 3v5h-5"/> <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/> <path d="M8 16H3v5"/>',
    # Nouveau projet — Lucide « folder-plus »
    "nouveau_projet": '<path d="M12 10v6"/> <path d="M9 13h6"/> <path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
    # Nouvelle étude — Lucide « file-plus »
    "nouvelle_etude": '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/> <path d="M14 2v5a1 1 0 0 0 1 1h5"/> <path d="M9 15h6"/> <path d="M12 18v-6"/>',
    # Importer un fichier — Lucide « file-down »
    "importer": '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/> <path d="M14 2v5a1 1 0 0 0 1 1h5"/> <path d="M12 18v-6"/> <path d="m9 15 3 3 3-3"/>',
    # Ouvrir un dossier — Lucide « folder-open »
    "dossier_ouvert": '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/>',
    # Études — Lucide « folder »
    "dossier": '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
    # Tout replier — Lucide « chevrons-down-up »
    "replier": '<path d="m7 20 5-5 5 5"/> <path d="m7 4 5 5 5-5"/>',
    # Tout déplier — Lucide « chevrons-up-down »
    "deplier": '<path d="m7 15 5 5 5-5"/> <path d="m7 9 5-5 5 5"/>',
    # Mode réduit — Lucide « minimize-2 »
    "reduire": '<path d="m14 10 7-7"/> <path d="M20 10h-6V4"/> <path d="m3 21 7-7"/> <path d="M4 14h6v6"/>',
    # Revenir à la fenêtre principale — Lucide « maximize-2 »
    "agrandir": '<path d="M15 3h6v6"/> <path d="m21 3-7 7"/> <path d="m3 21 7-7"/> <path d="M9 21H3v-6"/>',
    # Réglages — Lucide « settings »
    "reglages": '<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915"/> <circle cx="12" cy="12" r="3"/>',
    # Journal du scan — Lucide « scroll-text »
    "journal": '<path d="M15 12h-5"/> <path d="M15 8h-5"/> <path d="M19 17V5a2 2 0 0 0-2-2H4"/> <path d="M8 21h12a2 2 0 0 0 2-2v-1a1 1 0 0 0-1-1H11a1 1 0 0 0-1 1v1a2 2 0 1 1-4 0V5a2 2 0 1 0-4 0v2a1 1 0 0 0 1 1h3"/>',
    # Assistant de courbes — Lucide « chart-line »
    "courbes": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/> <path d="m19 9-5 5-4-4-3 3"/>',
    # Lancer un outil — Lucide « play »
    "lancer": '<path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z"/>',
    # Marquer la suite à refaire — Lucide « rotate-ccw »
    "refaire": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/> <path d="M3 3v5h5"/>',
    # Commentaires d'une phase — Lucide « message-square »
    "commentaire": '<path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/>',
    # Notes de l'étude — Lucide « notebook-pen »
    "notes": '<path d="M13.4 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7.4"/> <path d="M2 6h4"/> <path d="M2 10h4"/> <path d="M2 14h4"/> <path d="M2 18h4"/> <path d="M21.378 5.626a1 1 0 1 0-3.004-3.004l-5.01 5.012a2 2 0 0 0-.506.854l-.837 2.87a.5.5 0 0 0 .62.62l2.87-.837a2 2 0 0 0 .854-.506z"/>',
    # Archiver les bruts — Lucide « archive »
    "archiver": '<rect width="20" height="5" x="2" y="3" rx="1"/> <path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/> <path d="M10 12h4"/>',
    # Restaurer une archive — Lucide « archive-restore »
    "restaurer": '<rect width="20" height="5" x="2" y="3" rx="1"/> <path d="M4 8v11a2 2 0 0 0 2 2h2"/> <path d="M20 8v11a2 2 0 0 1-2 2h-2"/> <path d="m9 15 3-3 3 3"/> <path d="M12 12v9"/>',
    # Exporter en .zip — Lucide « file-archive »
    "exporter": '<path d="M13.659 22H18a2 2 0 0 0 2-2V8a2.4 2.4 0 0 0-.706-1.706l-3.588-3.588A2.4 2.4 0 0 0 14 2H6a2 2 0 0 0-2 2v11.5"/> <path d="M14 2v5a1 1 0 0 0 1 1h5"/> <path d="M8 12v-1"/> <path d="M8 18v-2"/> <path d="M8 7V6"/> <circle cx="8" cy="20" r="2"/>',
    # Arrêter un travail — Lucide « circle-stop »
    "arreter": '<circle cx="12" cy="12" r="10"/> <rect x="9" y="9" width="6" height="6" rx="1"/>',
    # Autres actions — Lucide « ellipsis »
    "plus": '<circle cx="12" cy="12" r="1"/> <circle cx="19" cy="12" r="1"/> <circle cx="5" cy="12" r="1"/>',
    # Filtrer — Lucide « search »
    "rechercher": '<path d="m21 21-4.34-4.34"/> <circle cx="11" cy="11" r="8"/>',
    # Changer d'outil — Lucide « arrow-left-right »
    "changer_outil": '<path d="M8 3 4 7l4 4"/> <path d="M4 7h16"/> <path d="m16 21 4-4-4-4"/> <path d="M20 17H4"/>',
    # Avertissement — Lucide « triangle-alert »
    "alerte": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/> <path d="M12 9v4"/> <path d="M12 17h.01"/>',
    # Information — Lucide « info »
    "information": '<circle cx="12" cy="12" r="10"/> <path d="M12 16v-4"/> <path d="M12 8h.01"/>',
    # Fermer — Lucide « x »
    "fermer": '<path d="M18 6 6 18"/> <path d="m6 6 12 12"/>',
    # Fait — Lucide « check »
    "valide": '<path d="M20 6 9 17l-5-5"/>',
    # Calculs en cours — Lucide « activity »
    "calculs": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    # Fichier — Lucide « file-text »
    "fichier": '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/> <path d="M14 2v5a1 1 0 0 0 1 1h5"/> <path d="M10 9H8"/> <path d="M16 13H8"/> <path d="M16 17H8"/>',
    # Ajouter — Lucide « plus »
    "ajouter": '<path d="M5 12h14"/> <path d="M12 5v14"/>',
    # Thème clair — Lucide « sun »
    "theme_clair": '<circle cx="12" cy="12" r="4"/> <path d="M12 2v2"/> <path d="M12 20v2"/> <path d="m4.93 4.93 1.41 1.41"/> <path d="m17.66 17.66 1.41 1.41"/> <path d="M2 12h2"/> <path d="M20 12h2"/> <path d="m6.34 17.66-1.41 1.41"/> <path d="m19.07 4.93-1.41 1.41"/>',
    # Thème sombre — Lucide « moon »
    "theme_sombre": '<path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"/>',
    # Thème du système — Lucide « monitor »
    "theme_systeme": '<rect width="20" height="14" x="2" y="3" rx="2"/> <line x1="8" x2="16" y1="21" y2="21"/> <line x1="12" x2="12" y1="17" y2="21"/>',
    # Vue 3D des résultats (1.1) — Lucide « box »
    "vue3d": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/> <path d="m3.3 7 8.7 5 8.7-5"/> <path d="M12 22V12"/>',
    # Modèle, pré-traitement (1.2) — Lucide « drafting-compass »
    "modele": '<path d="m12.99 6.74 1.93 3.44"/> <path d="M19.136 12a10 10 0 0 1-14.271 0"/> <path d="m21 21-2.16-3.84"/> <path d="m3 21 8.02-14.26"/> <circle cx="12" cy="5" r="2"/>',
}


def svg(nom: str, couleur: str = "#000000", epaisseur: float = 2.0) -> str:
    """Rend le SVG complet d'une icône, tracée dans la couleur demandée.

    Args:
        nom: nom de rôle, clé de ICONES.
        couleur: couleur du trait, au format « #RRGGBB ».
        epaisseur: épaisseur du trait sur la grille 24 x 24 (2 chez Lucide).

    Raises:
        KeyError: icône inconnue. Volontairement bruyant : une icône qui
            manquerait sans erreur laisserait un bouton vide, sans libellé,
            donc sans signification.
    """
    corps = ICONES[nom]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none" '
        f'stroke="{couleur}" stroke-width="{epaisseur:g}" '
        'stroke-linecap="round" stroke-linejoin="round">'
        f"{corps}</svg>"
    )
