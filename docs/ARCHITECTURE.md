# Carte du dépôt

Le bureau et le serveur partagent des services métier. Le préprocesseur
natif du bureau est le parcours principal en cours d'intégration ; le serveur
et le parcours CalculiX conservent leurs chaînes distinctes. Les liens ci-dessous
sont des points d'entrée et non une liste exhaustive des modules.

## Où intervenir ?

| Responsabilité | Dossier / point d'entrée |
|---|---|
| Fenêtre de bureau, pages et navigation | [bureau/hub_gui.py](../bureau/hub_gui.py), [hub_gui_liste_etudes.py](../bureau/hub_gui_liste_etudes.py), [hub_gui_contexte.py](../bureau/hub_gui_contexte.py), [hub_carte.py](../bureau/hub_carte.py) |
| Modèle CAO : arbre, fiches, bibliothèques et calcul | [hub_gui_geometrie.py](../bureau/hub_gui_geometrie.py), [hub_gui_definitions.py](../bureau/hub_gui_definitions.py), [hub_gui_calcul.py](../bureau/hub_gui_calcul.py) |
| Import CAO et maillage | [mailleur/ouvrier_gmsh.py](../mailleur/ouvrier_gmsh.py), [hub_maillage_cao.py](../mailleur/hub_maillage_cao.py), [hub_maillage_pieces.py](../mailleur/hub_maillage_pieces.py), [hub_lanceur.py](../mailleur/hub_lanceur.py) |
| Persistance et identité | [hub_fichier_modele.py](../mailleur/hub_fichier_modele.py), [hub_identite_cao.py](../mailleur/hub_identite_cao.py) |
| Entités du modèle et propriétés | [hub_definitions_cao.py](../mailleur/hub_definitions_cao.py), [hub_proprietes.py](../mailleur/hub_proprietes.py), [hub_liaisons.py](../mailleur/hub_liaisons.py), [hub_articulations.py](../mailleur/hub_articulations.py) |
| Calcul et génération des deux decks | [hub_calcul.py](../mailleur/hub_calcul.py), [hub_historiques.py](../mailleur/hub_historiques.py), [hub_export_rad.py](../mailleur/hub_export_rad.py) |
| Cartes RAD, unités, matériaux et recettes de contacts | [radcoeur/](../radcoeur/), [rad_edition.py](../radcoeur/rad_edition.py), [rad_materiaux.py](../radcoeur/rad_materiaux.py), [rad_contacts.py](../radcoeur/rad_contacts.py) |
| Maillage, CAO et rendu 3D | [vue3d/](../vue3d/), [hub_maillage.py](../vue3d/hub_maillage.py), [hub_edition_cao.py](../vue3d/hub_edition_cao.py), [hub_vue3d.py](../vue3d/hub_vue3d.py), [hub_serie.py](../vue3d/hub_serie.py), [hub_temps.py](../vue3d/hub_temps.py) |
| Pipeline, projets, études, statuts et commandes | [coeur/hub_core.py](../coeur/hub_core.py), [hub_actions.py](../coeur/hub_actions.py), [hub_etat.py](../coeur/hub_etat.py), [hub_outils.py](../coeur/hub_outils.py) |
| Courbes | [hub_courbes.py](../coeur/hub_courbes.py), [hub_courbes_rendu.py](../coeur/hub_courbes_rendu.py), [hub_gui_courbes.py](../bureau/hub_gui_courbes.py) |
| Configuration, langues et mises à jour | [hub_reglages.py](../coeur/hub_reglages.py), [hub_langue.py](../coeur/hub_langue.py), [hub_maj.py](../coeur/hub_maj.py), [maj_simulhub.py](../maj_simulhub.py) |
| Application serveur et services | [serveur/appli/hub_web.py](../serveur/appli/hub_web.py), [hub_service.py](../serveur/appli/hub_service.py), [serveur/docker/](../serveur/docker/) |
| Édition manuelle des cartes | [outils/RadEdit/](../outils/RadEdit/) (Legacy) |
| Conversion historique et exploitation | [outils/inp2rad/](../outils/inp2rad/), [outils/VTKHDF/](../outils/VTKHDF/) |

## Règles à préserver
- L'interface Qt est dans bureau/ ; Gmsh tourne dans un processus séparé.
- Le modèle .shm et le maillage sont les sources du préprocesseur, pas les
  rangs des acteurs VTK. Conserver les références persistantes et les contrôles.
- radcoeur/ reste partagé entre SimulHub et RadEdit et indépendant de Qt.
- Les modules coeur/ ne dépendent pas de bureau/ ou serveur/.
- Les tests et jeux d'essai restent distincts des données personnelles.
- Les chemins des scripts de lancement, de l'installeur, des configurations,
  des fichiers de ressources et de la mise à jour sont des contrats existants.

## Rangement du dépôt (2026-12-22)
- Guides en vigueur dans `docs/` et `collaboration/`, consignes de lots
  terminés dans [docs/historique/](historique/README.md).
- Les fichiers de la racine y restent exprès. `Lancer_SimulHub.bat`,
  `lancer_courbes.py`, `lancer_vue3d.py`, `maj_simulhub.py`,
  `installer_outil.py`, `VERSION` et
  `hub_config.ini` sont appelés par ce chemin dans les raccourcis, le `.ini`,
  l'installeur, la mise à jour et les images du serveur. Python place en outre
  le dossier du script lancé en tête de son chemin : déplacés, ces scripts ne
  trouveraient plus les paquets.
- `requirements-bureau.txt` semble faire double emploi mais sert au retour
  arrière vers une ancienne version (voir [DEPENDANCES.md](DEPENDANCES.md)).
- Ne pas versionner ce qu'un outil produit (`build/`, `install.out`) :
  voir `.gitignore`.
