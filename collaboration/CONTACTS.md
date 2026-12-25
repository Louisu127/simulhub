# Contacts et liaisons (M6)

Version 3.1, 2026-12-25. Ce document dit ce que SimulHub écrit dans le Starter,
ce qu’il contrôle, et ce qui n’a pas été vérifié. La finalisation de M6 s’est
faite en deux PR : les contacts (PR 70, intégrée), puis les articulations, les
ressorts et les contrôles de cumul et de jeu.

## Principe

L’utilisateur choisit un **type de contact** dans la bibliothèque. Un type est
modélisé par une ou plusieurs interfaces /INTER ; SimulHub affiche lesquelles.
Il remplit ensuite les rôles (projectile, cible…) et, s’il le veut, les
paramètres de l’étude.

Six types courants sont proposés par **Types courants…** dans l’éditeur de
la bibliothèque. Ils sont composés à partir du catalogue installé, puis
modifiables comme les autres. Rien n’est ajouté sans demande. Les six sont aussi
livrés dans un fichier à importer en une fois :
[bibliotheques/contacts_courants.json](../bibliotheques/README.md).

| Type courant | Interfaces | Rôles |
| --- | --- | --- |
| Contact entre deux corps | 1 × TYPE25 | corps A, corps B |
| Auto-contact d’un corps | 1 × TYPE25 (un seul côté rempli) | corps |
| Impact avec auto-contact des deux corps | 3 × TYPE25 | projectile, cible |
| Perforation avec érosion | 3 × TYPE19, surfaces /SURF/PART/ALL, Idel = 1 | projectile, cible |
| Nœuds contre une surface | 1 × TYPE7 | nœuds, surface |
| Collage de deux maillages | 1 × TYPE2 | nœuds, surface |

Frottement, traitement des pénétrations, suppression d’éléments et raideur
restent vides : RADIOSS applique ses défauts. Seule exception, Idel = 1 dans
« Perforation avec érosion », annoncée dans sa description.

## Niveaux de vérification

- **Composable** : cartes écrites et relues par les tests avec un catalogue fait à la main.
- **CFG réel** : recette composée avec les CFG `radioss2026` d’OpenCourant,
  commit `b86362f3e70a24fd6bc0d7b0cfdfaf8dd810d592`, lus sur place et non recopiés.
- **Starter réel** : aucune carte de ce lot n’a été lancée. La disposition TYPE25
  composée est identique à celle d’un modèle SIR-X déjà lu par un Starter réel.
- **Essayé par Louis** : rien pour l’instant.

## Les 29 cartes /INTER du catalogue

Côtés : ce que propose **Depuis le catalogue…**. Les unités sont celles
déclarées par le catalogue, converties vers le système du Starter.

| Carte | Côté secondaire | Côté principal | Niveau et remarques |
| --- | --- | --- | --- |
| TYPE25 | surface | surface | CFG réel. Priorité. /SURF/PART/ALL non documenté : ne convient pas aux faces mises à nu par l’érosion. |
| TYPE7 | nœuds | surface | CFG réel. Priorité. |
| TYPE19 | surface | surface | CFG réel. Accepte /SURF/PART/ALL. |
| TYPE24 | surface | surface | CFG réel. |
| TYPE2 | nœuds | surface | CFG réel. Liaison, pas un contact. |
| LAGMUL/TYPE16 | nœuds | solides | CFG réel. |
| LAGMUL/TYPE2 | nœuds | surface | CFG réel. |
| LAGMUL/TYPE7, LAGDT/TYPE7 | nœuds | surface | CFG réel. |
| HERTZ/TYPE17 | solides | solides | CFG réel. |
| TYPE3 | surface | surface | CFG réel. La documentation conseille TYPE7. |
| TYPE5 | nœuds | surface | CFG réel. La documentation conseille TYPE7. |
| TYPE6 | surface | surface | CFG réel. Entre deux corps rigides. |
| TYPE10 | nœuds | surface | CFG réel. Nœuds collés après contact. |
| TYPE20 | surface | surface | CFG réel. |
| TYPE21 | surface | surface | CFG réel. Surface principale rigide. |
| TYPE11 | | | Refusée : aucune sélection de lignes. |
| TYPE1, TYPE9, TYPE12, TYPE18, TYPE22 | | | Refusées : fluide ou maillage ALE. |
| TYPE8 | | | Refusée : réservée aux coques. |
| TYPE14, TYPE15 | | | Refusées : surface principale en ellipsoïde. |
| TYPE23 | | | Refusée : airbags. |
| LAGMUL/TYPE17 | | | Refusée : coques épaisses à 16 nœuds. |
| SUB | | | Refusée : sous-partie d’un contact, pour ses sorties. |
| GUIDED_CABLE | | | Refusée : éléments 1D. |

« Refusée » concerne la proposition automatique : l’éditeur donne la raison.
Contournement : RadEdit Legacy sur le .rad généré. **Décision de Louis
(22/12)** : ces 13 exclusions sont acceptées pour l’instant. À terme, il veut
simuler des matières explosives : les contacts fluides (TYPE1, 9, 12, 18, 22)
seront alors à reprendre, avec les maillages ALE dont ils dépendent.

## Lignes facultatives d’une carte

Une carte /INTER a des lignes qui n’existent que si une option est active. Par
exemple, TYPE7 n’a de ligne `node_ID1 node_ID2` que si Icurv vaut 1 ou 2.
Jusqu’ici les recettes créées avec un catalogue réel écrivaient toutes ces
lignes, ce qui décalait la suite de la carte (raideur, frottement, jeu).

- La condition est lue dans le catalogue et appliquée au moment d’écrire.
- Une ligne inactive est retirée. Si elle est remplie, la recette est refusée avec la condition manquante.
- Une ligne attendue mais absente de la recette est écrite vide.
- Une surface placée dans une colonne qui attend un nœud ou un groupe de nœuds est refusée, de même qu’une interface qui ne cite aucune surface.

Les bibliothèques existantes n’ont rien à convertir. Une recette mal remplie
est maintenant refusée avec une explication. Le contact du cas de référence
(TYPE19) était écrit de la même façon : avec un catalogue réel, ses anciens
fichiers avaient probablement une carte décalée. À vérifier dans le .rad avant
d’utiliser ces résultats.

## Autres cartes

| Carte | État | Précisions |
| --- | --- | --- |
| /RBODY, /RBE2, /RBE3 | Composable | Formats d’après la documentation Radioss, non lus dans les CFG. |
| /PROP/TYPE45, /PROP/TYPE4, /SPRING | Composable | Articulations et ressorts, voir plus bas. Formats d’après la documentation Radioss, non lus dans les CFG. |
| /CYL_JOINT | Non couvert | Relie un groupe de nœuds sans corps rigide. La documentation demande des nœuds alignés. Pour deux corps rigides, l’articulation Cylindrique convient. |
| /RLINK | Non couvert | Vitesses communes à un groupe de nœuds, sans équilibre global des quantités de mouvement selon la documentation. |
| /MPC | Non couvert | Relation linéaire entre vitesses, terme par terme. Aucun besoin exprimé. |
| Soudures par points, boulons, colle | Partiel | Le collage direct passe par /INTER/TYPE2. Les ressorts poutres (/PROP/TYPE13) et les hexaèdres de connexion (/PROP/TYPE43 avec LAW59) ne sont pas proposés : dépendance M8. |
| Ressorts non linéaires, précharge, rupture, capteurs | Non couvert | Les fonctions et critères de /PROP/TYPE4 et TYPE45 restent vides. |
| Contact sur arêtes ou lignes (/LINE) | Non couvert | Aucune sélection de lignes. |
| Coques et poutres | Non couvert | Le mailleur intégré ne produit que des solides (M8). |

## Ce qu’un rôle peut recevoir

| Groupe de la recette | Pièces | Sélection nommée | Carte citée pour une sélection |
| --- | --- | --- | --- |
| Surface (/SURF) | oui, sauf pièces BRIC20 | faces de CAO uniquement | /SURF/SEG |
| Nœuds (/GRNOD) | oui | faces, points, pièces, nœuds ou éléments | /GRNOD/NODE |
| Solides (/GRBRIC) | oui | éléments du maillage | /GRBRIC/BRIC |

L’interface cite la carte déjà écrite pour la sélection. Rien n’est dupliqué.

## Collage du maillage et liaison du Starter

- **Collée** (Maillage) : les deux pièces ont des nœuds communs. Aucune carte.
- **Contact** (Maillage) : les nœuds restent séparés, deux surfaces sont écrites.
  Sans interface, les pièces ne se voient pas.
- **Définir le contact dans Modèle** nomme les deux faces et crée le contact.
  Le type de contact est demandé d’abord : contact ou collage (/INTER/TYPE2).

Si les faces de la paire changent, SimulHub cherche les contacts qui emploient
ses anciennes faces et demande s’il faut les remplacer aussi. Un refus laisse le
contact tel quel. Les autres réglages du contact sont toujours conservés.

## Articulations et ressorts

Une articulation relie **deux points de référence**, chacun porté par un corps
rigide /RBODY actif différent. L’axe est X, Y ou Z d’un repère fixe existant ou
du repère global. Il devient l’axe local X de /PROP/TYPE45.

| Genre | TYPE45 | Degrés libres (repère local) |
| --- | --- | --- |
| Rotule | 1 | Rx, Ry, Rz |
| Pivot | 2 | Rx |
| Cylindrique | 3 | Tx, Rx |
| Appui plan | 4 | Ty, Tz, Rx |
| Cardan | 5 | Ry, Rz |
| Glissière | 6 | Tx |
| Oldham | 7 | Ty, Tz |
| Fixe | 8 | aucun |
| Élastique | 9 | les six, avec leurs raideurs |
| Ressort-amortisseur | /PROP/TYPE4 | allongement le long de A–B |

- Chaque degré libre accepte une raideur, un amortissement, deux butées, une
  raideur de butée et un frottement. Vide veut dire zéro.
- Unités : N/mm et N·s/mm, N·mm/rad et N·mm·s/rad. Butées en mm ou en degrés,
  converties en radians à l’écriture.
- Raideur de blocage vide : RADIOSS la calcule. Elle est exigée dès qu’un point
  entraîné est employé, car ce point n’a pas de masse propre.
- Pour articuler sur le bâti, bloquer les degrés voulus du point maître d’un
  corps rigide. Un ressort accepte aussi directement un point bloqué.

**Nœuds employés** : le Starter refuse une articulation TYPE45 sur le nœud maître d’un
/RBODY (erreur 1768, essai du 25/12). On peut citer le point maître : SimulHub ajoute au
corps un nœud secondaire au même endroit et y attache l’articulation.

**Point entraîné** : un corps rigide peut porter d’autres points de référence
que son point maître. SimulHub pose le centre de gravité au point maître
(ICOG = 3). Un pivot situé ailleurs doit donc passer par un point entraîné,
sinon l’inertie du corps serait fausse.

**Format .shm 8** : utilisé seulement si l’étude contient une articulation ou un
point entraîné. Une version plus ancienne de SimulHub refuse alors le fichier au
lieu de perdre ces données. Les autres études gardent leur format.

## Jeux et pénétrations initiales

**Contrôler les jeux**, dans la fiche d’un contact, mesure la distance des nœuds
de coin d’un côté à la peau maillée de l’autre. Les nœuds qui pénètrent sont
montrés en 3D. La génération des deux .rad fait la même mesure et met les
anomalies dans le rapport, sans bloquer.

Trois réponses possibles : une anomalie, aucune pénétration détectée, ou
contrôle non applicable avec sa raison (collage, auto-contact, côté sans surface).

Limites : des arêtes qui se croisent sans qu’un nœud entre dans la matière ne
sont pas vues. Les faces du second ordre sont ramenées à leurs coins. Sur une
sélection de faces, la recherche s’arrête à deux tailles d’élément. Seul un
Gapmin donné en paramètre est comparé au jeu. Les jeux calculés par RADIOSS ne
sont pas reproduits : le Starter reste juge.

## Contrôles

Refusés avant l’écriture, la paire .rad existante reste intacte :

- rôle vide, sélection absente, à réparer ou prise sur un ancien maillage ;
- même sélection dans deux rôles, ou pièces et sélection dans un même rôle ;
- contenu incompatible avec le groupe attendu, surface maillée des deux côtés ;
- recette qui ne se compose pas avec le catalogue (carte, ligne, paramètre,
  ligne remplie sans son option, groupe dans une colonne d’une autre famille) ;
- surface de pièces BRIC20 (erreur 651 du Starter) ;
- nœud lié par deux /RBODY ou /RBE2 sur un même degré de liberté ;
- articulation sans ses deux corps rigides, ou entre deux points du même corps ;
- butée ou frottement sans raideur de butée, raideur ou amortissement négatif ;
- ressort sans direction (points confondus), sans masse ou sans raideur ni amortissement ;
- point entraîné porté par deux corps.

Signalés sans bloquer, dans le bilan et le rapport :

- blocage posé sur des nœuds liés par un /RBODY ou un /RBE2 ;
- nœuds secondaires d’un /INTER/TYPE2 aussi bloqués ou liés, sauf Spotflag 25, 27 ou 28 ;
- nœuds communs aux deux côtés d’un /INTER/TYPE2 ;
- nœuds secondaires communs à deux /INTER/TYPE2, chaîne ou boucle entre deux /INTER/TYPE2 ;
- mouvement imposé sur des nœuds liés ;
- points d’une articulation décalés hors de l’axe ;
- pénétration initiale, ou jeu inférieur au Gapmin donné en paramètre ;
- valeur d’option absente des choix documentés par le catalogue ;
- type avec érosion posé sur une sélection de faces : seule la peau choisie est suivie ;
- surface sur des éléments du second ordre : segments sur les nœuds de coin seulement.

Non contrôlés : auto-contacts déjà pénétrés, boucles passant par plus de deux
/INTER/TYPE2, mécanismes hyperstatiques ou sous-contraints, pertinence physique
des options et des valeurs.

La restriction sur les pièces BRIC20 est conservée : aucune preuve de
compatibilité avec le Starter n’est disponible.

Dans l’éditeur, supprimer ou renommer un type employé par l’étude ouverte est
protégé. Les autres études ne sont pas consultées.

## Parcours à essayer sous Windows

1. Bibliothèques → Contacts → **Types courants…**, ajouter
   « Impact avec auto-contact des deux corps ». Lire l’onglet Aperçu. Enregistrer.
2. Dans Modèle, ajouter un contact et choisir ce type. Vérifier que la fiche
   annonce trois interfaces, puis affecter une pièce au projectile et une à la cible.
3. Ouvrir **Paramètres de l’étude…**, donner un frottement et choisir Inacti
   dans la liste.
4. Changer un rôle : choisir des faces dans la vue, puis
   **Affecter les faces ou nœuds choisis**. Vérifier les couleurs.
5. Sur une paire « Contact » de l’onglet Maillage, utiliser
   **Définir le contact dans Modèle** : le type est demandé en premier.
6. Enregistrer, fermer, rouvrir : le contact, son type et ses sélections doivent revenir.
7. Dans la fiche du contact, cliquer sur **Contrôler les jeux**, une fois sur des
   pièces séparées, une fois sur des pièces qui se chevauchent un peu.
8. Créer deux corps rigides /RBODY, chacun avec son point au centre du corps.
   Créer deux points au même endroit, sur la charnière. Cocher chacun dans les
   **Points entraînés** de son corps.
9. **Ajouter → Articulation ou ressort** : genre Pivot, axe voulu, raideur de
   blocage. Vérifier l’axe en 3D. Essayer aussi des butées.
10. Changer une face d’une paire « Contact » du maillage : la mise à jour du
    contact doit être proposée.
11. Enregistrer, rouvrir, générer les deux .rad, lancer le Starter et lire ses
    messages sur les interfaces, /PROP/TYPE45 et /SPRING.

Pour contrôler une installation, donner à `SIMULHUB_CFG_RADIOSS` le dossier
`hm_cfg_files/config/CFG` et lancer `tests/test_hub_types_contact.py`.
