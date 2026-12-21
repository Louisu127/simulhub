# -*- coding: utf-8 -*-
"""SimulHub — exécution des cas de référence sur le solveur configuré (VR3).
VERSION : 1.0 (2026-12-21). CLI sans Qt, sans écrasement des études existantes.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from dataclasses import asdict
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

RACINE = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(RACINE))

import numpy as np

from coeur import hub_core, hub_outils, hub_diagnostics_rad as dr
from mailleur import hub_cas_reference as cr
from radcoeur import rad_ressources
from radcoeur.rad_cartes import ErreurRadEdit

__version__ = "1.0"


def executer(config, identifiant, fichier, dossier, timeout):
    """Même gabarit et environnement que le pipeline, aucun shell.

    La sortie console est séparée du listing natif du solveur.
    Le délai maximum vaut pour chaque processus, pas pour toute la campagne.
    """
    outil = config.outils[identifiant]
    stat = fichier.stat()
    f = hub_core.Fichier(fichier, "", fichier.stem, None, stat.st_size, stat.st_mtime)
    variables = hub_outils.variables_pour(f, dossier, config)
    args = hub_outils.decouper(hub_outils.resoudre(outil.commande, variables))
    env = hub_outils.construire_environnement(config.environnements.get(outil.environnement))
    log = dossier / (identifiant + ".log")
    debut = time.monotonic()
    resultat = {"outil": identifiant, "commande": args, "console": log.name}
    try:
        with log.open("wb") as sortie:
            p = subprocess.run(args, cwd=dossier, env=env, stdout=sortie, stderr=subprocess.STDOUT,
                               timeout=timeout, check=False)
        resultat["code_retour"] = p.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        resultat["erreur"] = str(exc)
    resultat["duree_s"] = round(time.monotonic()-debut, 3)
    return resultat


def phase(config, outil, fichier, dossier, timeout):
    r = executer(config, outil, fichier, dossier, timeout)
    listing = fichier.with_suffix(".out")
    r["listing"] = listing.name
    if listing.is_file():
        bilan = dr.lire(listing)
        r["diagnostic"] = asdict(bilan)
        r["etat_listing"] = bilan.etat
    else:
        r["etat_listing"] = "absent"
    # Même un code retour 0 ne suffit pas. Ne jamais ignorer une erreur
    # native, ni accepter un listing qui ne confirme pas la fin normale.
    r["ok"] = (r.get("code_retour") == 0 and r["etat_listing"] in ("reussi", "avertissements"))
    return r


# Quelques libellés des convertisseurs TH, avec correspondance exacte de
# l'identifiant du nœud. Un format absent/ambigu doit échouer explicitement.
_VARIABLES = {"DZ": ("DZ", "D Z", "Z DISPLACEMENT", "DISPLACEMENT Z"),
              "REACZ": ("REACZ", "REAC Z", "Z REACTION FORCE", "REACTION FORCE Z", "Z REACTION", "REACTION Z")}


def colonne_nodale(noms, noeud, variable):
    candidats = []
    for i, nom in enumerate(noms):
        mots = re.findall(r"[A-Z]+|\d+", nom.upper())
        nombres = [int(x) for x in mots if x.isdigit()]
        if not nombres or nombres[0] != noeud or not ({"NODE", "NODES", "NODAL"} & set(mots)):
            continue
        # Le libellé de la grandeur est à la fin (th_to_csv).
        fin = " ".join(mots)
        if any(fin.endswith(" " + alias) for alias in _VARIABLES[variable]):
            candidats.append(i)
    if len(candidats) != 1:
        raise ValueError(f"Colonne {variable}, nœud {noeud} : {len(candidats)} correspondance(s). "
                         "Vérifier le format CSV de th_to_csv.")
    return candidats[0]


def verifier_csv(chemin, mesures, fin, pas):
    """VR4. Vérifie la dernière fenêtre de 10 % du calcul, pas seulement
    un maximum isolé. Toutes les valeurs retenues doivent être finies.
    Pour les réactions, sommer à chaque instant avant de prendre le module.
    """
    # La lecture stricte ne saute aucune ligne illisible de l’historique.
    with Path(chemin).open(encoding="utf-8-sig", errors="replace", newline="") as fichier:
        lecteur = csv.reader(fichier)
        noms = next(lecteur, [])
        lignes = [ligne for ligne in lecteur if ligne]
    if not noms or not lignes or any(len(ligne) != len(noms) for ligne in lignes):
        raise ValueError("CSV vide ou ligne incomplète.")
    candidats = [i for i, nom in enumerate(noms) if nom.strip().lower() == "time"]
    if len(candidats) != 1:
        raise ValueError("Colonne time absente ou ambiguë.")
    def valeurs(indices):
        return np.array([[float(ligne[i].replace("D", "E")) for i in indices] for ligne in lignes])

    t = valeurs(candidats)[:, 0]
    # Un historique arrêté trop tôt ou contenant un redémarrage n'est pas
    # le calcul de référence demandé, même si les derniers nombres coïncident.
    if (len(t) < 10 or not np.isfinite(t).all() or np.any(np.diff(t) <= 0)
            or abs(t[0]) > pas*1.1 or abs(t[-1]-fin) > pas*1.1):
        raise ValueError(f"Historique incomplet ou non croissant (fin attendue {fin:g} s).")
    masque = t >= .9*fin
    if np.count_nonzero(masque) < 5:
        raise ValueError("Pas assez de points dans la fenêtre finale.")
    controles = []
    for mesure in mesures:
        indices = [colonne_nodale(noms, n, mesure.variable) for n in mesure.noeuds]
        v = valeurs(indices)
        if not np.isfinite(v).all():
            raise ValueError(f"Valeur non finie : {mesure.nom}.")
        v = v[masque]
        if mesure.reduction == "somme_absolue":
            v = np.abs(v.sum(axis=1))
        elif mesure.reduction == "somme":
            v = v.sum(axis=1)
        elif mesure.reduction != "chaque":
            raise ValueError(mesure.reduction)
        mini, maxi = float(v.min()), float(v.max())
        controles.append({**asdict(mesure), "observe_min": mini, "observe_max": maxi,
                          "ok": mesure.minimum <= mini <= maxi <= mesure.maximum})
    return controles


def lancer_cas(nom, ressources, config, dossier, timeout, generation_seule=False):
    dossier.mkdir(exist_ok=False)
    bilan = {"cas": nom, "statut": "echec", "phases": []}
    try:
        cas = cr.construire(nom, ressources)
        rad = cas.generer(dossier)
        bilan["generation"] = {"starter": rad.copie.name, "engine": rad.moteur.name,
                              "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                                         for f in (rad.copie, rad.moteur)},
                              "catalogue": cas.ressources.catalogue.version,
                              "attendus": [asdict(m) for m in cas.mesures], "rapport": rad.lignes}
        if generation_seule:
            bilan["statut"] = "genere_non_valide"
            return bilan
        for outil, fichier in (("starter_radioss", rad.copie), ("moteur_radioss", rad.moteur)):
            r = phase(config, outil, fichier, dossier, timeout)
            bilan["phases"].append(r)
            if not r["ok"]:
                return bilan
        # Un seul fichier TH dans un dossier neuf, pour une seule phase Engine.
        th = [p for p in dossier.iterdir() if p.is_file() and re.fullmatch(re.escape(nom)+r"(?:\d{4})?T01", p.name, re.I)]
        if len(th) != 1:
            raise ValueError(f"Un fichier T01 attendu, {len(th)} trouvé(s).")
        conversion = executer(config, "th_to_csv", th[0], dossier, timeout)
        bilan["phases"].append(conversion)
        if conversion.get("code_retour") != 0:
            return bilan
        csvs = list(dossier.glob("*.csv"))
        if len(csvs) != 1:
            raise ValueError(f"Un CSV attendu après conversion, {len(csvs)} trouvé(s).")
        bilan["historique"] = csvs[0].name
        controles = verifier_csv(csvs[0], cas.mesures, float(cas.calcul.fin), float(cas.calcul.historique))
        bilan["mesures"] = controles
        if all(c["ok"] for c in controles):
            bilan["statut"] = ("avertissements" if any(p.get("etat_listing") == "avertissements"
                                                        for p in bilan["phases"]) else "reussi")
    except (OSError, ValueError, KeyError, hub_core.ErreurSimulHub, ErreurRadEdit) as exc:
        bilan["erreur"] = str(exc)
    finally:
        (dossier / "rapport.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=2), encoding="utf-8")
    return bilan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cas", choices=cr.CAS, nargs="+", default=list(cr.CAS))
    parser.add_argument("--config", type=Path, default=RACINE / "hub_config.ini")
    parser.add_argument("--rad-config", type=Path, help="rad_config.ini de RadEdit, sinon le réglage habituel")
    parser.add_argument("--sortie", type=Path, default=Path.cwd() / "validations_radioss")
    parser.add_argument("--timeout", type=int, default=300, help="secondes maximum par outil")
    parser.add_argument("--generation-seule", action="store_true", help="exporter sans prétendre valider le calcul")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout doit être positif")
    try:
        config = None if args.generation_seule else hub_core.charger_configuration(args.config)
        ressources = rad_ressources.charger(args.rad_config)
        args.sortie.mkdir(parents=True, exist_ok=True)
        dossier = Path(tempfile.mkdtemp(prefix="campagne_", dir=args.sortie.resolve()))
    except (OSError, hub_core.ErreurSimulHub) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Campagne : {dossier}", flush=True)
    bilans = []
    for nom in dict.fromkeys(args.cas):
        r = lancer_cas(nom, ressources, config, dossier / nom, args.timeout, args.generation_seule)
        bilans.append(r)
        print(f"{nom} : {r['statut']} {r.get('erreur', '')}", flush=True)
    (dossier / "rapport.json").write_text(json.dumps(bilans, ensure_ascii=False, indent=2), encoding="utf-8")
    acceptes = {"genere_non_valide"} if args.generation_seule else {"reussi"}
    return 0 if all(r["statut"] in acceptes for r in bilans) else 1


if __name__ == "__main__":
    sys.exit(main())
