# M4 — Repères cartésiens fixes

## Essai dans le bureau

1. Dans la vue 3D, choisir le filtre des points CAO et sélectionner trois sommets distincts dans l’ordre O, X, Y. Nommer la sélection, par exemple « Orientation bride ». Elle est indépendante de la cible du chargement. On peut aussi saisir les neuf coordonnées à la main.
2. Choisir la cible de l’effort, créer un chargement ou ouvrir une condition. Cliquer sur **Repère global…**, cocher **Utiliser un repère local**, choisir la sélection ou remplir le tableau en mm. Les lignes sont des points, pas des composantes de vecteurs.
3. Confirmer, puis vérifier le trièdre dans la vue 3D : X′ rouge, Y′ vert, Z′ bleu. L’onglet **Géométrie** le liste sous **Repères locaux** : la case le montre ou le cache, un clic l’agrandit et affiche son nom, un double-clic ouvre la ligne qui l’utilise. X′ suit OX, Z′ est normal au plan OXY et Y′ complète le trièdre direct. Pour O = (1, 2, 3), X = (1, 5, 3), Y = (−1, 9, 3), une force positive suivant X′ pointe vers +Y global. Inverser le signe de la courbe inverse la flèche.
4. Enregistrer une copie de l’étude, rouvrir puis générer les deux fichiers. Contrôler dans RadEdit Legacy la carte /SKEW/FIX et les identifiants des conditions et charges du Starter. Pour revenir au repère global, décocher la case.

## Limites à transmettre

- Depuis le 24/12/2026, les points se donnent dans l’ordre O, X, Y (avant : O, Y, Z). Une étude enregistrée avant garde ses axes ; à l’ouverture de la fenêtre, son repère est montré en O, X, Y équivalents. En revanche, une sélection nommée de trois points se lit maintenant O, X, Y : la refaire si elle avait été choisie dans l’ancien ordre. Un repère O, X, Y fait passer le .shm au format 9.

- Chaque définition conserve une copie des coordonnées. Les modifications d’une autre ligne, le remaillage et une modification de CAO ne déplacent pas cette copie. L’option de copie ne crée pas de lien dynamique.
- Le .shm contenant un ancien repère O, Y, Z est au format 4 pour éviter qu’un ancien lecteur applique un effort local dans le repère global. Conserver une copie avant migration. Les modèles sans repère gardent les formats précédents.
- Le Starter mutualise les repères identiques. Les axes concernent les blocages, vitesses initiales, forces nodales et distribuées, accélérations volumiques, déplacements et vitesses imposés. Les pressions suivent la normale. Les historiques restent globaux.
- Le contrôle refuse par prudence un mouvement imposé non orthogonal à une direction bloquée ou déjà imposée sur un nœud commun. Les repères mobiles et cylindriques ne sont pas inclus.
- Référence de composition [Altair, /SKEW/FIX](https://2022.help.altair.com/2022.2/hwsolvers/rad/topics/solvers/rad/skew_fix_starter_r.htm).
