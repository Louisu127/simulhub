# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub serveur — veilleur_outil.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-14) — lot 4 ; 1.1 : import depuis le paquet coeur
================================================================================

ROLE
----
Tourne DANS LE CONTENEUR D'UN OUTIL interactif (aujourd'hui : PrePoMax sous
Wine), à côté du logiciel. Regarde chaque seconde la boîte aux lettres
/echange/<outil>/demandes/, et pour chaque demande lance une nouvelle
instance du logiciel sur le fichier demandé, puis répond.

Le format des demandes et des réponses, et tous les contrôles, sont dans
coeur/hub_echange.py (copié dans l'image de l'outil sous
/opt/veilleur/coeur/, à côté de ce fichier) : ce script ne fait que la boucle
et le lancement du processus. Depuis la version 1.1 (dépôt rangé en paquets),
l'import est « from coeur import hub_echange », comme partout ailleurs.

PLACE DANS L'ARCHITECTURE
-------------------------
Hors de SimulHub proprement dit : seul hub_echange est importé, car le reste
de SimulHub n'est pas installé dans le conteneur de l'outil.

CONFIGURATION (variables d'environnement, posées par le docker-compose)
------------------------------------------------------------------------
VEILLEUR_OUTIL       nom de l'outil (dossier sous /echange), ex. prepomax
VEILLEUR_COMMANDE    commande à lancer ; {fichier} = chemin Linux,
                     {fichier_wine} = chemin traduit pour Wine (E:\\...)
VEILLEUR_EXTENSIONS  extensions acceptées, séparées par des virgules ;
                     vide = toutes
VEILLEUR_ECHANGE     dossier d'échange (défaut /echange)
VEILLEUR_ETUDES      racine des études (défaut /etudes)
VEILLEUR_LECTEUR     lecteur Wine relié à la racine (défaut E:)

INVARIANTS (en plus de X1–X5, voir hub_echange.py)
--------------------------------------------------
Y1  La commande vient de l'environnement du conteneur, jamais de la demande
    (X3). Elle est découpée par shlex AVANT substitution du chemin : un
    chemin contenant des espaces ou des guillemets reste UN argument et ne
    peut jamais ajouter d'option ni de commande.
Y2  Chaque demande lance un nouveau processus, détaché (nouvelle session) :
    l'arrêt du veilleur ne ferme aucune fenêtre ouverte (X5).
Y4  Un logiciel qui se termine en erreur dans les premières secondes donne
    un refus avec son code, jamais une réponse « ouvert ».
Y3  Une exception dans la boucle est écrite dans le journal et la boucle
    continue : un veilleur arrêté rendrait toutes les demandes muettes.
================================================================================
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coeur import hub_echange  # noqa: E402

__version__ = "1.1"


def construire_arguments(commande: str, fichier: Path, racine: str, lecteur: str) -> list[str]:
    """Découpe la commande puis substitue le chemin dans chaque argument (Y1)."""
    arguments = shlex.split(commande)
    if not arguments:
        raise hub_echange.ErreurEchange("VEILLEUR_COMMANDE est vide.")
    remplacements = {"{fichier}": str(fichier)}
    if any("{fichier_wine}" in a for a in arguments):
        remplacements["{fichier_wine}"] = hub_echange.chemin_wine(fichier, racine, lecteur)
    resultat = []
    for argument in arguments:
        for cle, valeur in remplacements.items():
            argument = argument.replace(cle, valeur)
        resultat.append(argument)
    return resultat


def lanceur(commande: str, racine: str, lecteur: str, attente: float = 3.0):
    """Fabrique la fonction `lancer` passée à hub_echange.traiter_demande."""
    def lancer(fichier: Path) -> None:
        arguments = construire_arguments(commande, fichier, racine, lecteur)
        # Y2 : nouvelle session, sorties vers le journal du veilleur.
        processus = subprocess.Popen(arguments, cwd=str(fichier.parent),
                                     start_new_session=True, stdin=subprocess.DEVNULL)
        # Y4 : un logiciel qui s'arrête aussitôt en erreur (exécutable
        # absent, préfixe Wine cassé) donne un refus, pas un faux « ouvert ».
        try:
            code = processus.wait(timeout=attente)
        except subprocess.TimeoutExpired:
            return
        if code != 0:
            raise hub_echange.ErreurEchange(
                f"Le logiciel s'est arrêté aussitôt (code {code}). Voir le journal du "
                f"conteneur de l'outil.")
    return lancer


def main() -> int:
    outil = os.environ.get("VEILLEUR_OUTIL", "")
    commande = os.environ.get("VEILLEUR_COMMANDE", "")
    echange = os.environ.get("VEILLEUR_ECHANGE", "/echange")
    etudes = os.environ.get("VEILLEUR_ETUDES", "/etudes")
    lecteur = os.environ.get("VEILLEUR_LECTEUR", "E:")
    extensions = tuple(e.strip() for e in os.environ.get("VEILLEUR_EXTENSIONS", "").split(",")
                       if e.strip())
    if not outil or not commande:
        print("veilleur : VEILLEUR_OUTIL et VEILLEUR_COMMANDE sont obligatoires.", flush=True)
        return 2
    lancer = lanceur(commande, etudes, lecteur)
    print(f"veilleur {__version__} : outil {outil}, boîte {echange}/{outil}", flush=True)
    while True:
        try:
            for demande in hub_echange.demandes_en_attente(echange, outil):
                reponse = hub_echange.traiter_demande(demande, echange, outil, etudes,
                                                       lancer, extensions)
                if reponse is not None:
                    print(f"{time.strftime('%F %T')} {reponse.statut} : {reponse.message}",
                          flush=True)
        except Exception as erreur:  # Y3
            print(f"{time.strftime('%F %T')} erreur du veilleur : {erreur!r}", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
