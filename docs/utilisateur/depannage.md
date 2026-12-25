# Dépannage et limites

Version 0.1, 2026-12-25, pour SimulHub 8.0.

## Problèmes fréquents

### Installation et études

| Ce que vous voyez | Cause probable | Que faire |
| --- | --- | --- |
| SimulHub ne démarre pas | Composants Python manquants | Lancez `Installer_dependances.bat` |
| Aucun projet n'apparaît | Racine introuvable | Lisez la page **Journal**, puis corrigez **Réglages → Racines** |
| « La première racine est introuvable » | Dossier absent ou disque débranché | Créez le dossier ou branchez le disque |
| Une étude manque | Dossier au mauvais niveau, ou nom commençant par `_` | Placez-la dans un projet, lui-même dans la racine |
| Un fichier est « hors pipeline » | Son nom ne suit pas les règles | Il reste utilisable, mais aucune phase ne le lit |

### Modèle

| Ce que vous voyez | Cause probable | Que faire |
| --- | --- | --- |
| Une pièce reste en tétraèdres | Elle n'est pas un balayage de la face choisie | Changez de face, ou découpez la pièce |
| Sélection **À réparer** | La CAO a changé | Choisissez les bonnes faces, puis **Remplacer par le choix** |
| **Nœuds** et **Éléments** sont grisés | Maillage absent ou périmé | Cliquez sur **Mailler** |
| « Catalogue des cartes indisponible » | Solveur absent | Installez OpenCourant dans **Outils externes** |
| Un matériau n'est pas dans la bibliothèque | Étude venue d'un autre poste | Importez le matériau, puis **Enregistrer** |

### Calcul

| Ce que vous voyez | Cause probable | Que faire |
| --- | --- | --- |
| « Programme introuvable » | Solveur ou outil absent | Vérifiez **Réglages → Outils externes** |
| Le listing ne s'ouvre pas | Notepad++ absent | Installez-le, ou ouvrez le `.out` avec un autre éditeur |
| Le Starter s'arrête | Erreur dans le modèle | Lisez la **première** erreur du listing : les suivantes en découlent souvent |
| Le pas de temps s'effondre | Élément très déformé | Regardez la dernière image, puis le maillage à cet endroit |
| L'énergie augmente sans raison | Pénétration de départ, ou contact trop raide ou trop souple | **Contrôler les jeux**, puis réglage du contact |
| Les pièces se traversent | Contact absent ou rôle mal rempli | Vérifiez la fiche du contact |
| Le calcul est très long | Une maille très petite | Cherchez un petit détail de CAO, réglez **Taille mini** |

### Résultats

| Ce que vous voyez | Cause probable | Que faire |
| --- | --- | --- |
| Un champ manque en 3D | Sortie non cochée | Cochez-la dans **Durée et sorties**, puis relancez le calcul |
| Une courbe manque | Historique non demandé | Ajoutez l'historique, puis relancez le calcul |
| Une force ne redescend jamais | C'est une impulsion | Dérivez-la, voir [Lire une force](resultats.md#lire-une-force) |

## Ce que SimulHub ne fait pas

- Pas de coques, de poutres, ni de particules (SPH) dans le mailleur : uniquement des solides.
- Pas d'annulation (`Ctrl+Z`) dans la page **Modèle**. Enregistrez souvent, et dupliquez une ligne avant de la modifier.
- Pas de reprise d'un calcul arrêté, ni d'enchaînement de plusieurs calculs moteur.
- Pas de contacts entre fluides et structures, ni de contacts sur des arêtes.
- Pas de modélisation axisymétrique en 2D.
- Pas de contrôle de la physique. SimulHub vérifie que les données sont complètes et cohérentes, pas que le modèle représente
  la réalité.

## Demander de l'aide

Ouvrez une [demande sur GitHub](https://github.com/Louisu127/simulhub/issues) et indiquez :

1. la version de SimulHub, affichée en bas des **Réglages** ;
2. ce que vous avez fait et le message exact ;
3. si le problème vient du calcul, les listings `_0000.out` et `_0001.out`.

Le dépôt est **public** : ne joignez ni CAO ni données confidentielles.
