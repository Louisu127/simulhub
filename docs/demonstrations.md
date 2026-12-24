# Études de démonstration (lot M10)

**Version de ce fichier : 1.2 (2026-12-24 : loi des matériaux ; 1.1 : bille sur plaque ; 1.0 : poutre en flexion)**

Études complètes à ouvrir, modifier et calculer dans SimulHub, du `.step` aux
courbes. Elles sont dans `exemples/Demonstrations/`, visibles d'office dans la
liste des études. Elles montrent le parcours ; elles ne qualifient pas le solveur.

| Étude | État |
| --- | --- |
| Poutre en flexion | Livrée, acceptée par Louis (24/12). Résultats du calcul non consignés |
| Bille sur plaque | Livrée. Génération vérifiée, **calcul OpenRADIOSS pas encore fait** |
| Compression d'un élastomère | À faire |
| Assemblage mécanique | À faire, avec des contacts seulement tant que les liaisons sont reportées |

Aucun `.rad` n'est livré : les générer fait partie de la démonstration.

## Poutre en flexion

Poutre console en acier S235 élastique, 200 × 20 × 10 mm (X, Y, Z). La face
x = 0 est encastrée. Une force de 200 N vers −Z est répartie sur la face x = 200 mm.
Unités Mg, mm, s, N, MPa.

La force monte en 9,6 ms, puis reste constante jusqu'à 20 ms. Cette montée dure deux
périodes propres de la poutre : l'oscillation qui resterait sur le premier mode
s'annule presque. On lit donc la flèche statique sans ajouter d'amortissement.

### Marche à suivre

1. **Études** : projet `Demonstrations`, étude `Poutre en flexion`. Ouvrir
   `geometrie/poutre.step` dans la page Modèle. Le modèle `poutre.shm` est repris.
2. Si la bibliothèque n'a pas de matériau « S235 » : **Bibliothèques → Matériaux… →
   Importer…**, choisir `bibliotheques/materiaux_demonstration.json`, puis
   **Enregistrer**. Si un S235 existe déjà, vérifier qu'il a E = 210 GPa, ν = 0,3 et
   7850 kg/m³ : les valeurs ci-dessous en dépendent.
3. **Mailler** : environ 3 500 hexaèdres linéaires, en 80 couches le long de X.
4. Onglet **Calcul → Vérifier et générer → Générer les deux .rad**.
5. Lancer le Starter, lire le listing, puis l'Engine et les deux conversions.

Le calcul demande de l'ordre de 110 000 cycles (estimation sur la plus petite maille).

### Résultats attendus

| Grandeur | Théorie des poutres | Où la lire |
| --- | --- | --- |
| Flèche en bout, sur le palier | 1,524 mm vers −Z | Courbes, DZ de « Point de mesure » |
| Période propre | 4,79 ms (208,9 Hz) | Petite ondulation de DZ sur le palier |
| Énergie interne sur le palier | 152 mJ | Courbes, bilan de la pièce |
| Contrainte de flexion en peau, à l'encastrement | 120 MPa | Vue 3D, voir ci-dessous |
| Masse de la pièce | 3,14 × 10⁻⁴ Mg (314 g) | Listing du Starter |

**La vue 3D doit montrer environ 90 à 95 MPa, pas 120.** L'élément donne la contrainte en son
centre, à plus d'un millimètre sous la peau. Ce n'est pas une erreur de calcul. L'angle
encastré est aussi un point singulier : affiner le maillage y fait monter la valeur sans fin.

Le `.rad` généré a été relu par un programme indépendant, avec un calcul par éléments
finis séparé (hexaèdres à modes incompatibles, pas la formulation HEPH de RADIOSS) :
flèche 1,514 mm, énergie 151 mJ, première fréquence 209,6 Hz, DZ entre 1,504 et
1,523 mm sur le palier. Les charges, le blocage, le matériau et les unités écrits sont
donc cohérents. Cela ne dit rien du comportement du solveur lui-même.

Un écart de quelques pour cent sur la flèche peut venir de la formulation de l'élément.
Au-delà de 5 %, conserver les deux `.rad` et les listings.

### Essayer les réglages Engine (M7)

Aucun calcul n'a encore tourné avec ces réglages. Faire d'abord le calcul de base, puis changer
**un** réglage à la fois et comparer la flèche et la période.

1. **Calcul → Durée et sorties**, donner un autre nom de calcul, par exemple `poutre_ams`,
   pour garder les premiers résultats.
2. **Réglages Engine → Advanced Mass Scaling (AMS)**, pas cible `2e-6` s. Ce pas est environ dix fois
   le pas naturel et reste très petit devant la période de 4,79 ms : flèche et période
   doivent être presque inchangées. Noter la durée du calcul et l'erreur d'énergie.
3. **Historiques** : après le maillage, sélectionner quelques éléments près de l'encastrement,
   nommer la sélection et ajouter un historique « Éléments solides », « Contraintes ».

### À modifier pour voir

- Force doublée : la flèche double. Attention, à 400 N la peau atteint 240 MPa, au-dessus de la limite
  d'élasticité du S235 (235 MPa), que ce modèle élastique ignore.
- Hauteur de 10 à 20 mm dans la CAO : flèche divisée par 8. La période est divisée par 2, le palier reste valable.
  Les sélections sont à vérifier, car les faces ont changé.
- Montée ramenée à 0,1 ms : la poutre oscille autour de 1,52 mm et monte à environ 3 mm.

### Limite connue

La section est maillée en quadrangles irréguliers, bien qu'elle soit rectangulaire : le mailleur
ne propose pas encore de grille réglée. La plus petite maille impose alors un pas de temps
plus petit qu'une grille régulière.

## Bille sur plaque

Bille d'acier de 20 mm de diamètre qui tombe à 5 m/s sur une plaque ronde de 40 mm de
diamètre et 10 mm d'épaisseur, posée sur un appui rigide. Tout est élastique dans l'étude
livrée. Une variante plastique est prête à activer.

Seul un **quart** est modélisé : deux plans de symétrie bloquent X et Y. Les efforts, masses
et énergies lus dans le calcul sont donc le quart de ceux de la bille entière. La face de
contact est découpée au rayon 3 mm sur chaque pièce, pour n'y raffiner que là (0,15 mm).

### Marche à suivre

1. Ouvrir `geometrie/bille_plaque.step` du projet `Demonstrations` dans la page Modèle.
2. Importer ce qui manque : `materiaux_demonstration.json` dans **Bibliothèques → Matériaux…**
   (S235 et « S235 plastique (demonstration) ») et, dans **Bibliothèques → Contacts…**, la recette
   « Contact entre deux corps » de `contacts_courants.json`. Enregistrer.
   La **Loi du profil** doit être LAW1 pour S235 et Johnson-Cook (LAW2) pour « S235 plastique (demonstration) ».
   Si elle affiche « Sans préférence » (fichier importé avant sa correction), la choisir puis enregistrer.
3. **Mailler** : environ 14 000 tétraèdres linéaires.
4. **Calcul → Vérifier et générer → Générer les deux .rad**, puis Starter, Engine et conversions.
   Compter 10 000 à 20 000 cycles (estimation).

### Résultats attendus

La théorie de Hertz décrit deux corps élastiques dont l'un est un massif infini, sans ondes.

| Grandeur | Hertz | Calcul indépendant | Où la lire |
| --- | --- | --- | --- |
| Force de contact maximale, **quart** | 3 019 N | 3 181 N | Courbes, force normale du contact |
| Durée du contact | 50,1 µs | 47,8 µs | Même courbe, début vers 10 µs |
| Vitesse de rebond | 5 m/s | 5,0 m/s | Quantité de mouvement Z de la bille / sa masse |
| Énergie cinétique au départ, **quart** | 102,8 mJ | 102,1 mJ | Bilan de la pièce Bille |
| Rayon de contact | 0,92 mm | | Vue 3D, pression de contact |

La colonne « Calcul indépendant » vient d'un petit programme explicite séparé, qui relit le `.rad`
généré : tétraèdres linéaires, contact par pénalité sans frottement. Raffiner la zone à 0,10 mm ne change presque pas
sa force (moins de 1 %). Il confirme les données écrites, pas le TYPE25 ni la formulation des
tétraèdres d'OpenRADIOSS.

- Un écart de 5 à 10 % avec Hertz est normal ici : la plaque n'est pas infinie et la raideur du contact
  est numérique. Au-delà, conserver les deux `.rad` et les listings.
- « Haut de bille » donne la vitesse d'un seul point : elle oscille à cause des ondes. Pour le
  rebond, préférer la quantité de mouvement de la pièce.
- La pression théorique au centre est d'environ 6 800 MPa. Aucun acier de construction n'y reste élastique :
  ce premier calcul sert à vérifier le contact, pas à décrire un vrai choc.

### Variante plastique

1. Onglet **Modèle**, matériaux : décocher « Active » sur « Plaque elastique », la cocher sur
   « Plaque plastique ».
2. **Calcul → Durée et sorties** : autre nom, par exemple `bille_plastique`. Générer et calculer.

On attend une empreinte permanente (déformation plastique sous le contact), une force plus faible, un
contact plus long et un rebond nettement sous 5 m/s. Il n'y a pas de valeur théorique simple.
Les paramètres d'écrouissage sont des ordres de grandeur pour la démonstration, **pas des données matière**.
Augmenter la durée du calcul si le contact n'est pas terminé à 80 µs.

## Refaire les études

```
python outils/demonstrations/creer_etudes.py --etude "Bille sur plaque" --remplacer
```

Sans `--etude`, toutes les études sont traitées. Sans `--remplacer`, une étude présente n'est jamais touchée. `tests/test_hub_demonstrations.py`
ouvre, maille et génère les études livrées.

**Postes déjà installés** : la mise à jour intégrée ne touche jamais `exemples/`. Copier le dossier
`exemples/Demonstrations` à la main, ou relancer le setup.exe, qui n'ajoute que les fichiers absents.
