# M9 — Ergonomie du préprocesseur

Version 1.0 (2026-12-22, Claude). Mission : [M9_M8.md](../docs/historique/M9_M8.md). Les règles détaillées sont dans l'en-tête des modules (GG23–GG28, GD15–GD18, EC3–EC4, VG11–VG14, BL1–BL3, RG1–RG4, AB1–AB4).

## Ce qui change

| Constat avant M9 | Après |
| --- | --- |
| Une nouvelle condition pouvait reprendre une ancienne sélection restée courante | Elle porte sur le choix affiché. Un choix de faces, points, nœuds ou éléments sans nom est d'abord nommé, jamais remplacé par la pièce entière |
| Une pièce cachée restait dans le choix, ses symboles restaient affichés | Masquer ou isoler retire du choix ce qui n'est plus montré ; la caméra ne bouge pas ; les cibles enregistrées non plus |
| Sur une pyramide C3D5, le clic pouvait désigner un mauvais élément | Piquage indexé et exact |
| Bilan en texte, avec des numéros de volumes | Refus et points à vérifier séparés ; un clic ouvre la fiche ; les pièces sont nommées |
| Pièces sans matériau et conditions fautives peu visibles | Alerte sur la ligne, la branche et l'onglet ; bandeau au-dessus de la fiche |
| Cliquer une branche ou une pièce ouvrait la fiche « STARTER » | Fiche avec les ajouts possibles, ou ce qui est affecté à la pièce |
| Suppression sans question, sauf dans Calcul | Confirmation partout, avec la liste de ce qui utilise la ligne |
| Mode de choix caché dans une liste | Boutons côte à côte, Nœuds et Éléments grisés sans maillage à jour |
| Fiches de droite rognées (Tz, textes de boutons) | Le panneau prend la largeur de la fiche |
| Arbres redépliés à chaque changement | Repli et position gardés |
| Un nom pouvait servir deux fois dans une famille | Saisie refusée, avec le motif |
| Touches de VTK actives par erreur dans la vue (w, s, e…) | Retirées |

Touches : `F` cadrer le choix, `Maj+F` cadrer le modèle, `Échap` ou un clic dans le vide de la vue pour vider le choix (Ctrl le garde), `F2` renommer (dans Calcul : modifier), `Suppr` supprimer. Le clic droit propose les mêmes gestes dans les arbres et dans la vue.

## Mesures

Conteneur Linux, Xeon 2,10 GHz, 4 cœurs, 15 Go, **rendu logiciel sans carte graphique**. Python 3.13, PySide6 6.12.1, VTK 9.7.3, Gmsh 5.0.0, fenêtre 1600 × 950. Assemblage synthétique : 40 plaques percées, 600 faces, 440 968 tétraèdres linéaires. Médianes en ms ; deux passages de chaque version, alternés, sur le même maillage.

| Geste | Avant | Après |
| --- | --- | --- |
| Modifier une fiche | 688 et 766 | 305 et 338 |
| Trouver l'élément sous la souris | 238 et 240 | 0,8 et 1,2 |
| Clic sur un élément | 420 et 365 | 128 et 136 |
| Choisir une face | 254 et 268 | 252 et 239 |
| Survol | 225 et 233 | 213 et 216 |
| Masquer ou afficher une pièce | 217 et 230 | 231 et 263 |
| Masquer, mode Éléments | 101 et 106 | 107 et 142 |
| Rendu seul | 198 et 210 | 210 et 224 |

- Le gain vient de deux corrections : un seul rendu et un seul contrôle par geste (avant : trois rendus et six contrôles pour une case cochée), et un index pour le piquage.
- Le survol d'une face déjà survolée ne redessine plus rien (pièce simple : 40 à 50 ms avant, 0,4 ms après).
- Masquer et le rendu seul n'ont pas gagné ; les écarts sont du même ordre que la dispersion des mesures. Une légère perte n'est pas exclue.
- Le reste du temps est du rendu. Ces durées ne prédisent pas celles d'un PC avec carte graphique.

## Vérifications

- **Qt et VTK hors écran** : `tests/test_hub_ergonomie.py`, 18 tests, dont un maillage C3D4, C3D5, C3D6 et C3D8.
- **Affichage Linux (Xvfb)** : captures relues en thème clair et sombre.
- **Gmsh réel** : pièce simple et assemblage maillés.
- **.rad** : une même étude et un même maillage donnent deux fichiers identiques à l'octet avant et après M9. Naviguer, masquer, isoler, enregistrer et rouvrir ne les change pas.
- **Windows, Starter, Engine : non essayés.**

## Limites

- Pas d'annuler / rétablir. C'est le manque le plus sensible face à un préprocesseur industriel ; il demande un historique du modèle entier, donc un lot à part.
- Pas de choix par rectangle dans la vue.
- L'état masqué ou isolé n'est pas enregistré : tout est montré à la réouverture.
- Un motif sans objet reconnu est affiché, mais sans lien.
- Les anciens fichiers avec des noms en double restent lisibles ; l'alerte marque alors les deux lignes.

## Essais manuels pour Louis (Windows, environ 15 minutes)

1. Ouvrir une CAO réelle. Tourner, zoomer, `F` sur une face, `Maj+F`. Le trièdre reste en bas à droite.
2. Choisir une face, clic droit, Blocage : un nom est demandé, puis la fiche montre cette sélection.
3. Choisir une autre face et ajouter un blocage : il ne doit pas reprendre la première.
4. Isoler une pièce, choisir dessus, puis Tout afficher : la vue ne bouge pas, le choix est gardé.
5. Mailler, passer en Éléments, cliquer près du bord d'une pièce et sur de petits éléments.
6. Changer une taille de maille : le maillage est dit périmé, Nœuds et Éléments sont grisés.
7. Laisser une pièce sans matériau, ouvrir Calcul puis « Vérifier et générer », cliquer sur chaque ligne du bilan.
8. `F2`, `Suppr`, clic droit dans les quatre arbres. Répondre Non à une suppression.
9. Fenêtre réduite et mise à l'échelle Windows à 125 ou 150 % : les fiches et les quatre onglets restent lisibles.
10. Thèmes clair et sombre, puis interface en anglais.
11. Enregistrer, fermer, rouvrir, générer les deux .rad et lancer le Starter.
