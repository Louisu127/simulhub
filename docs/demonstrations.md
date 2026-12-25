# Études de démonstration (lot M10)

**Version de ce fichier : 1.17 (2026-12-25 : résultats du tube, avertissement sur les éléments à un point ; 1.16 : tube accepté par Louis ; 1.15 : tube en éléments à intégration complète ; 1.14 : tube écrasé de 75 mm ; 1.13 : écrasement de tube ; 1.12 : traction calculée jusqu'à la rupture ; 1.11 : traction, striction raffinée et course plus longue ; 1.10 : résultats du levier, forces à dériver ; 1.9 : traction jusqu'à rupture ; 1.8 : levier sur pivot ; 1.7 : contact de démonstration ; 1.6 : élastomère accepté ; 1.5 : élastomère entre deux plateaux, raideur du contact ; 1.4 : compression d'un élastomère ; 1.3 : études prêtes à lancer, plaque plastique seule ; 1.2 : loi des matériaux ; 1.1 : bille sur plaque ; 1.0 : poutre en flexion)**

Études complètes à ouvrir, modifier et calculer dans SimulHub, du `.step` aux
courbes. Elles sont dans `exemples/Demonstrations/`, visibles d'office dans la
liste des études. Elles montrent le parcours ; elles ne qualifient pas le solveur.

| Étude | État |
| --- | --- |
| Poutre en flexion | Livrée, acceptée par Louis (24/12). Résultats du calcul non consignés |
| Bille sur plaque | Livrée, calculée et acceptée par Louis (24/12) |
| Compression d'un élastomère | Livrée, calculée et acceptée par Louis (25/12). Force relevée non consignée |
| Assemblage mécanique (levier sur pivot) | Livré et calculé par Louis (25/12) : 1 500 N sur la butée, pivot conforme |
| Traction jusqu'à rupture | Livrée et calculée par Louis (25/12) : 36,5 kN au maximum, rupture entre 5,5 et 5,7 mm |
| Écrasement de tube | Livré, calculé et accepté par Louis (25/12). Effort moyen 17,2 kN, conforme |

Aucun `.rad` n'est livré : les générer fait partie de la démonstration.

**Lire une force dans Courbes.** Le fichier T01 ne contient pas la force d'un contact (FNX, FNY, FNZ) ni d'une réaction
(REACX, REACY, REACZ), mais son **impulsion**, c'est-à-dire la force cumulée dans le temps, en N·s.
Choisir l'opération « dérivée par rapport à X » dans le traitement de la courbe pour obtenir des newtons.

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
2. Rien à importer ni à activer après une installation neuve (voir [Bibliothèques](#bibliothèques)).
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
diamètre et 10 mm d'épaisseur, posée sur un appui rigide. La bille est élastique (S235, LAW1), la plaque
élasto-plastique (« S235 plastique (demonstration) », Johnson-Cook, LAW2).

Seul un **quart** est modélisé : deux plans de symétrie bloquent X et Y. Les efforts, masses
et énergies lus dans le calcul sont donc le quart de ceux de la bille entière. La face de
contact est découpée au rayon 3 mm sur chaque pièce, pour n'y raffiner que là (0,15 mm).

### Marche à suivre

1. Ouvrir `geometrie/bille_plaque.step` du projet `Demonstrations` dans la page Modèle.
2. Rien à importer ni à activer après une installation neuve (voir [Bibliothèques](#bibliothèques)).
3. **Mailler** : environ 14 000 tétraèdres linéaires.
4. **Calcul → Vérifier et générer → Générer les deux .rad**, puis Starter, Engine et conversions.
   Compter 10 000 à 20 000 cycles (estimation).

### Résultats attendus

Il n'y a pas de formule simple pour ce choc plastique. La théorie de Hertz, purement élastique, sert de
repère : la force doit rester nettement en dessous.

| Grandeur | Calcul indépendant | Hertz (élastique) | Où la lire |
| --- | --- | --- | --- |
| Force de contact maximale, **quart** | 1 950 N | 3 019 N | Courbes, **dérivée** de FNZ du contact |
| Durée du contact | 53 µs | 50 µs | Même courbe, début vers 10 µs |
| Vitesse de rebond | 2,3 m/s | 5 m/s | Quantité de mouvement Z de la bille / sa masse |
| Énergie cinétique au départ, **quart** | 102,1 mJ | 102,8 mJ | Bilan de la pièce Bille |
| Empreinte restante au centre | environ 0,09 mm | 0 | Vue 3D, déplacement Z du dessus de plaque |
| Déformation plastique maximale | environ 0,12 | 0 | Vue 3D, EPSP |

La colonne « Calcul indépendant » vient d'un petit programme explicite séparé, qui relit le `.rad`
généré : tétraèdres linéaires, petites déformations, écrouissage isotrope a + b·εp^n, contact par pénalité
sans frottement. Avec une plaque élastique, il donne 3 181 N, à 5 % de Hertz. Il confirme les données
écrites, pas le TYPE25 ni la formulation des tétraèdres d'OpenRADIOSS.

- Des écarts de l'ordre de 10 % sur la force ne seraient pas anormaux, davantage sur l'empreinte et la
  déformation plastique, qui dépendent de la maille. Ce sont des ordres de grandeur, pas des références.
- « Haut de bille » donne la vitesse d'un seul point : elle oscille à cause des ondes. Pour le
  rebond, préférer la quantité de mouvement de la pièce.
- Les paramètres d'écrouissage b et n sont des ordres de grandeur pour la démonstration, **pas des données matière**.

## Compression d'un élastomère

Cylindre de caoutchouc de 29 mm de diamètre et 12,5 mm de haut, écrasé de 25 % (3,125 mm) entre deux
plateaux d'acier **sans frottement**. Loi de Mooney-Rivlin écrite en LAW42 : C10 = 0,5 MPa, C01 = 0,2 MPa, ν = 0,495.
Seul un **quart** est modélisé, sur toute la hauteur. Le plateau bas est fixe, le plateau haut descend.
Chaque plateau a son contact, donc sa courbe d'effort total.

La course dure 20 ms, avec un départ et une arrivée à vitesse nulle, soit une cinquantaine d'allers-retours
d'onde dans la hauteur. Un essai réel est bien plus lent, mais ce modèle n'a pas de viscosité : seule l'inertie
compte, et elle reste faible.

### Marche à suivre

1. Étude `Compression elastomere` du projet `Demonstrations`. Ouvrir `geometrie/cylindre.step` dans la page Modèle.
2. Rien à importer ni à activer après une installation neuve (voir [Bibliothèques](#bibliothèques)).
3. **Mailler** : environ 1 700 hexaèdres linéaires en trois pièces, 10 couches dans la hauteur du cylindre.
4. **Calcul → Vérifier et générer → Générer les deux .rad**, puis Starter, Engine et conversions.
   Compter environ 75 000 cycles (estimation).

### Résultats attendus

Sans frottement, la déformation est uniforme et la solution est exacte. Pour un matériau incompressible,
avec λ = hauteur / hauteur initiale et A₀ la section initiale :

`F = 2 A₀ (1/λ² − λ) (C10 + C01/λ)`

| Écrasement | λ | Force, **quart** |
| --- | --- | --- |
| 5 % | 0,95 | 37,1 N |
| 10 % | 0,90 | 79,8 N |
| 15 % | 0,85 | 129,7 N |
| 20 % | 0,80 | 188,9 N |
| 25 % | 0,75 | **260,2 N** |

- **Où lire la force** : Courbes, **dérivée** de FNZ de « Contact plateau haut ». « Contact plateau bas » doit donner la même
  valeur ; un écart durable montrerait un effet d'inertie. L'écrasement est le déplacement Z de « Course du plateau »,
  moins 0,02 mm de jeu initial (0,01 mm de chaque côté).
- **Bilan d'énergie** : la colonne ERROR du listing n'a pas de sens avant le contact (0,5 ms), car les énergies y sont
  presque nulles. Ensuite l'énergie interne doit suivre le travail extérieur.
- **Forme** : le cylindre reste un cylindre. Son rayon passe de 14,5 à 16,74 mm (« Bord du cylindre », déplacement X
  de 2,24 mm). Un tonneau signalerait un frottement ou un appui de trop.
- **Contrainte de von Mises** : uniforme, 1,18 MPa à la fin.
- Avec ν = 0,495 au lieu d'un matériau incompressible, la force baisse de 0,3 % seulement.
- Un petit programme explicite séparé, qui relit le `.rad` généré, suit cette courbe à moins de 2 % de la force finale,
  et les deux plateaux y donnent la même force à 4 N près. Il confirme les données écrites, pas LAW42 ni le TYPE25 d'OpenRADIOSS.
  Au-delà de 5 % d'écart moyen sur le palier, conserver les deux `.rad` et les listings.
- C10 et C01 sont des ordres de grandeur pour la démonstration, **pas des données matière**.

Si les faces étaient collées, le cylindre gonflerait en tonneau et serait plus raide. Il n'existe alors que
des formules approchées (Gent-Lindley), et cette démonstration ne couvre pas ce cas.

### Raideur du contact

Les deux contacts utilisent « Contact entre deux corps (demonstration) », livré avec **Istf = 4**. La raideur est alors la plus
petite des deux côtés, celle du caoutchouc. Avec la valeur par défaut, TYPE25 prend la raideur du seul côté principal,
celle de l'acier : le contact crée de l'énergie dès qu'il se ferme et le calcul s'arrête. C'est arrivé avec la première
version de cette étude. À retenir pour tout contact entre un matériau souple et un matériau raide.

## Levier sur pivot

Levier d'acier de 20 × 16 mm, articulé sur deux paliers et posé sur une butée arrondie. On pousse son bout vers
le bas avec 500 N. C'est la première étude livrée avec une **articulation** : un pivot /PROP/TYPE45, d'axe Y.

- Le pivot relie deux points confondus, au centre de l'alésage. Chacun est le maître d'un corps rigide /RBODY : l'un lie
  l'alésage du levier, l'autre les alésages des deux paliers. L'axe lui-même n'est pas dessiné.
  SimulHub attache le pivot à un nœud secondaire de chaque corps, posé au même endroit : le Starter refuse le nœud maître.
- La butée est à 60 mm du pivot, avec un contact TYPE25. La force est à 180 mm, soit trois fois plus loin.
- Les pieds des paliers et de la butée sont bloqués. Modèle entier, sans symétrie.

### Marche à suivre

1. Étude `Levier sur pivot` du projet `Demonstrations`. Ouvrir `geometrie/levier.step` dans la page Modèle.
2. Rien à importer ni à activer après une installation neuve (voir [Bibliothèques](#bibliothèques)).
3. Dans l'arbre du modèle, regarder « Pivot du levier » : genre Pivot, axe Y, entre les deux points de référence.
4. **Mailler** : environ 10 000 hexaèdres linéaires en quatre pièces.
5. **Calcul → Vérifier et générer → Générer les deux .rad**, puis Starter, Engine et conversions.
   Compter environ 75 000 cycles (estimation).

### Résultats attendus

Un pivot parfait ne transmet aucun moment autour de son axe. L'équilibre donne donc les forces, sans hypothèse
sur les raideurs : butée = 500 × 180 / 60, paliers = butée − 500. Lire les valeurs sur le palier de force, après 5 ms.

| Grandeur | Théorie | Calcul indépendant | Où la lire |
| --- | --- | --- | --- |
| Force sur la butée | **1 500 N** | 1 478 à 1 522 N | Courbes, **dérivée** de FNZ de « Levier contre butee » |
| Force sur les paliers | **1 000 N** vers le haut | 1 000 N (statique) | Équilibre : force sur la butée − 500 N |
| Déplacement Z du bout | −0,301 mm (poutre) | −0,308 mm | Courbes, DZ de « Point de mesure » |
| Rotation du levier au pivot | 0,024° (appuis rigides) | 0,019° | Courbes, DRY de « Pivot cote levier », en radians : −3,3 × 10⁻⁴ |
| Rotation des paliers | 0 | 0 | Courbes, DRY de « Pivot cote paliers » |
| Contrainte de flexion en peau, au droit de la butée | 70 MPa | 61 MPa au centre des mailles | Vue 3D, von Mises sur le dessus du levier |

**Vérifier le pivot.** Si la rotation était bloquée, les deux points de référence tourneraient ensemble et la butée porterait
environ 1 770 N d'après le calcul indépendant (2 000 N avec des appuis parfaitement rigides). Les deux signes d'un pivot
correct sont donc : 1 500 N sur la butée, et des paliers qui ne tournent pas.

- La force oscille un peu sur le palier (±1,5 % sans amortissement dans le calcul indépendant).
- La formule de poutre néglige le cisaillement et la souplesse des appuis, d'où les petits écarts sur le déplacement et la rotation.
- Le calcul indépendant est un petit programme d'éléments finis séparé, qui relit le `.rad` généré. Il impose un pivot
  parfait : il confirme la géométrie, les corps rigides, l'axe et la charge, **pas l'élément TYPE45 d'OpenRADIOSS**.
- **Calcul de Louis avec OpenRADIOSS (25/12)**, moyennes après 5 ms : 1 500 N sur la butée, bout à −0,305 mm, levier
  tourné de −3,3 × 10⁻⁴ rad, paliers immobiles (moins de 10⁻⁷ rad). Énergie totale à 0,03 % du travail extérieur,
  aucune masse ajoutée. La force oscille de ±5 % environ. La contrainte n'est pas dans ces courbes.
- La raideur de blocage du pivot est vide : RADIOSS la calcule ([documentation](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/prop_type45_kjoint2_starter_r.htm)).

## Traction jusqu'à rupture

Éprouvette ronde de Louis, en 42CrMo4 trempé et revenu, tirée jusqu'à la casse. Longueur 100 mm, têtes de Ø20,
partie utile de Ø10. Une légère amorce (Ø9,84) fixe l'endroit de la striction, au milieu. Première étude livrée
avec une loi tabulée (LAW36) et un **critère de rupture** (/FAIL/BIQUAD).

- Quart de modèle : les plans x = 0 et y = 0 sont des symétries. **Multiplier les forces lues par 4** pour l'éprouvette entière.
- Chaque face d'extrémité suit, en Z seulement, un point placé sur l'axe (/RBE2). Un point est fixe, l'autre
  s'éloigne. La force est la réaction du point fixe : une seule courbe à lire.
- La pièce est coupée en trois tronçons collés (nœuds communs, même matériau), car un balayage donne la même hauteur
  à toutes ses couches. Au centre, sur 15 mm, les couches font 0,3 mm ; ailleurs, 1 mm environ. La forme est inchangée.
- Le point mobile vise 12 mm en 4 ms, en partant du repos. Le calcul s'arrête à 3,2 ms, soit 10,9 mm de course. La loi ne
  dépend pas de la vitesse, et l'essai reste assez lent pour que l'inertie compte peu.
- **Mass scaling** (/DT/NODA/CST) : l'essai est quasi statique, donc le pas de temps est tenu à 6 × 10⁻⁸ s en alourdissant
  les nœuds des plus petites mailles. La masse ajoutée atteint 36 % dans le calcul de Louis : c'est voulu ici.
  À contrôler dans le listing : l'énergie cinétique doit rester petite devant l'énergie interne.

### Marche à suivre

1. Étude `Traction jusqu a rupture` du projet `Demonstrations`. Ouvrir `geometrie/eprouvette.step` dans la page Modèle.
2. Rien à importer ni à activer après une installation neuve (voir [Bibliothèques](#bibliothèques)).
3. **Mailler** : environ 23 000 hexaèdres linéaires, balayés d'une tête à l'autre.
4. **Calcul → Vérifier et générer → Générer les deux .rad**, puis Starter, Engine et conversions.
   Compter environ 53 000 cycles (estimation). L'avertissement sur le mass scaling est normal.
   Celui sur les éléments à un point d'intégration aussi : l'éprouvette est tirée sans fléchir, et le calcul de Louis est conforme.

### Résultats attendus

Tant que la section reste uniforme, F = S₀ σ(ε) exp(−ε). La force culmine quand dσ/dε = σ (critère de Considère) :
la striction commence là. Forces lues sur le **quart** de modèle.

| Grandeur | Théorie | Calculs indépendants | Où la lire |
| --- | --- | --- | --- |
| Force maximale | **35,7 kN** (143 kN entière) | 36,5 à 36,6 kN | Courbes, **dérivée** de REACZ de « Point fixe », en valeur absolue |
| Contrainte conventionnelle maximale | 1 877 MPa (1 860 dans la source) | 1 925 MPa | Force maximale / 19,0 mm² (quart de la section à l'amorce) |
| Allongement à la force maximale | — | 2,4 à 2,7 mm | Courbes, DZ de « Point mobile » |
| Allongement à la rupture | — | 5,2 à 5,5 mm, ou plus (voir ci-dessous) | Chute brutale de la force |
| Lieu de la rupture | Section de l'amorce | Au milieu, en partant de l'intérieur | Vue 3D, éléments supprimés |

- **Calcul de Louis avec OpenRADIOSS (25/12)** : 36,5 kN à 2,6 mm. Première maille supprimée à 5,48 mm, force retombée à zéro
  vers 5,7 mm, 528 mailles supprimées. Avant la rupture, l'énergie cinétique reste sous 0,3 % de l'énergie interne.
  Après, la force oscille autour de zéro : les deux moitiés vibrent, il n'y a plus de liaison entre elles.
- **L'allongement à la rupture est la valeur la moins sûre.** Si le métal tolérait 25 % de déformation de plus que dans ces
  calculs, la rupture passerait vers 6,0 à 6,3 mm ; avec 50 % de plus, entre 6,4 et 7,6 mm. Le premier modèle, plus
  grossier, s'arrêtait à 6,3 mm, et Louis n'y a pas vu de rupture. La cause n'est pas établie ; la taille des mailles est une piste.
- BIQUAD devient très tolérant quand la triaxialité dépasse 0,6, ce qui arrive sur l'axe d'une striction avancée. La
  rupture part donc un peu à côté de l'axe, et non sur l'axe comme dans un essai réel.
- L'amorce gêne un peu la contraction du métal, d'où environ 2 % de force en plus que la formule.
- **Après la force maximale, rien n'est exact.** La striction et la rupture dépendent de la taille des mailles. Changer le
  maillage peut déplacer l'allongement à la rupture : c'est un bon essai à faire.
- Les calculs indépendants sont deux petits programmes séparés : l'un axisymétrique, l'autre en 3D, qui relit le `.rad`
  généré. Ils prennent les rapports BIQUAD publiés par Altair pour M_FLAG = 3
  ([documentation](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/fail_biquad_starter_r.htm)). Ils ne disent rien du solveur lui-même.

**Limite du matériau.** La courbe est reconstituée à partir de valeurs de manuel (AISI 4140 pris comme analogue) et
BIQUAD n'est pas calibré sur un essai : c3 = 0,58 vient de la striction à rupture. À ne pas utiliser pour une étude.

## Écrasement de tube

Tube en acier S235 plastique (diamètre moyen 40 mm, épaisseur 2 mm, hauteur 100 mm), écrasé suivant son axe entre
deux plateaux. Il se plisse en accordéon. L'étude montre l'**auto-contact**, les plis et l'**énergie absorbée**.

- Quart de modèle : les plans x = 0 et y = 0 sont des symétries. **Multiplier efforts et énergies par 4** pour le tube entier.
- La base du tube est encastrée. Le plateau haut descend de 75 mm en 5 ms, en partant du repos. Le plateau bas,
  fixe, retient le premier pli, qui descend sous la base.
- Trois contacts : « Plis du tube » (le tube sur lui-même) et un contact par plateau.
- Tube en éléments à **intégration complète** (Isolid 17, 8 points), réglés dans la propriété « Tube integration complete ».
  Le calcul est plus long qu'avec un point par élément. Les plateaux gardent le choix automatique.
- Éléments solides : 3 à 4 mailles dans l'épaisseur. Un tube plus mince demanderait des coques, que SimulHub ne traite pas encore.
- **Mass scaling** (/DT/NODA/CST) : pas de temps tenu à 6 × 10⁻⁸ s. Masse ajoutée attendue : 30 à 37 %.
- La loi ne dépend pas de la vitesse. Un écrasement deux fois plus lent baisse l'effort moyen de 3 % seulement (calcul axisymétrique).

### Marche à suivre

1. Étude `Ecrasement de tube` du projet `Demonstrations`. Ouvrir `geometrie/tube.step` dans la page Modèle.
2. Rien à importer ni à activer après une installation neuve (voir [Bibliothèques](#bibliothèques)).
3. **Mailler** : environ 24 000 hexaèdres linéaires, balayés suivant la hauteur.
4. **Calcul → Vérifier et générer → Générer les deux .rad**, puis Starter, Engine et conversions.
   Compter environ 83 000 cycles (estimation). Le message sur le mass scaling est normal.

### Résultats attendus

Valeurs sur le **quart** de modèle, à 75 mm de course.

| Grandeur | Théorie | Calcul axisymétrique séparé | Où la lire |
| --- | --- | --- | --- |
| Effort moyen | **12,1 à 19,1 kN** (48 à 76 kN entier) | 17,1 kN (68 kN entier) | Énergie interne du tube / course |
| Énergie absorbée | 910 à 1 430 J | 1 280 J | Courbes, énergie interne du tube (en mJ : diviser par 1 000) |
| Premier pic d'effort | — | environ 25 kN, vers 6 mm | Courbes, **dérivée** de FNZ de « Contact plateau haut » |
| Premier contact du tube sur lui-même | — | vers 21 mm | Vue 3D, vecteurs de force de contact (CONT) |
| Rayon extérieur des plis | — | environ 29 mm | Vue 3D |

- **Calcul de Louis avec OpenRADIOSS (25/12)**, sur le quart à 75 mm : effort moyen 17,2 kN, énergie absorbée 1 288 J, premier pic de 25,0 kN
  à 4,1 mm. L'énergie de contact monte vers 25 mm : les plis commencent à se toucher un peu avant. L'énergie cinétique est négligeable à la fin.
- **La théorie donne une fourchette, pas une valeur.** Borne basse : Alexander, `P = 6 σ₀ t √(D t)`. Borne haute :
  Abramowicz et Jones, `P = M₀ (20,79 √(D/t) + 11,90) / k`, avec `M₀ = σ₀ t² / (2√3)` et `k = 0,86 − 0,568 √(t/D)`
  ([source](https://journals.utm.my/aej/article/download/15458/6967/47239)). Elles supposent un métal sans écrouissage. σ₀ est ici
  la contrainte moyenne de la loi jusqu'à la déformation moyenne des plis, soit 452 à 461 MPa : c'est un choix, qui pèse sur le résultat.
- **Pourquoi l'intégration complète.** Avec Isolid 24 (un point, choix automatique de SimulHub), Louis a obtenu un tube qui se tasse et
  s'élargit, avec un seul grand pli à 60 mm. Un calcul séparé retrouve cette forme quand la raideur de flexion interne des éléments
  reste élastique pendant que le métal plastifie. Passé en Isolid 17, avec une course de 75 mm, le modèle fonctionne chez Louis. SimulHub avertit désormais avant la génération. Comparer les deux formulations est un bon essai.
- **Course de 75 mm** : ne pas dépasser 80 mm environ. Tous les plis sont alors tassés et l'effort monte très vite.
- L'effort oscille à chaque pli. Comparer l'effort **moyen**, pas une valeur instantanée.
- Un petit calcul 3D à un point, qui relit le `.rad`, garde des plis en accordéon sur tout le tour. Son effort varie de 51 à 85 kN (tube entier)
  selon la raideur anti-sablier : même sensibilité. Le calcul axisymétrique, à intégration complète, n'a pas ce réglage.
- À contrôler dans le listing : énergie cinétique petite devant l'énergie interne.
- Ces calculs ne disent rien du solveur lui-même. La vérification du solveur vient du calcul de Louis, ci-dessus.

## Bibliothèques

Les études citent des matériaux et un contact par leur nom. L'installeur pose les bibliothèques de départ
qui les contiennent, avec leur loi : S235 (LAW1), « S235 plastique (demonstration) » (LAW2),
« Elastomere (demonstration) » (LAW42), « 42CrMo4 - trempé et revenu 260 °C (estimation) » (LAW36 et BIQUAD), les six types de contact courants et « Contact entre deux corps (demonstration) »
(Istf = 4). Il ne le fait que si le poste n'a pas encore de bibliothèque : la vôtre n'est jamais remplacée.

Poste qui a déjà une bibliothèque, ou SimulHub copié sans l'installeur : importer une fois ce qui manque depuis
`bibliotheques/`, `materiaux_demonstration.json` par **Bibliothèques → Matériaux…** et `contacts_courants.json`
par **Bibliothèques → Contacts…**, puis **Enregistrer**. Un S235 déjà présent doit avoir E = 210 GPa, ν = 0,3 et 7850 kg/m³.

## Refaire les études

```
python outils/demonstrations/creer_etudes.py --etude "Bille sur plaque" --remplacer
```

Sans `--etude`, toutes les études sont traitées. Sans `--remplacer`, une étude présente n'est jamais touchée. `tests/test_hub_demonstrations.py`
ouvre, maille et génère les études livrées.

**Postes déjà installés** : la mise à jour intégrée ne touche jamais `exemples/`. Copier le dossier
`exemples/Demonstrations` à la main, ou relancer le setup.exe, qui n'ajoute que les fichiers absents.
