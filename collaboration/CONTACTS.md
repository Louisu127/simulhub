# Contacts et liaisons (M6)

Version 2.0, 2026-12-22. Ce document dit ce que SimulHub écrit dans le Starter,
ce qu’il contrôle, et ce qui n’a pas été vérifié. La finalisation de M6 se fait
en deux PR : les contacts (ce lot), puis les liaisons articulées et élastiques
et les contrôles de cumul et de jeu.

## Principe

L’utilisateur choisit un **type de contact** dans la bibliothèque. Un type est
modélisé par une ou plusieurs interfaces /INTER ; SimulHub affiche lesquelles.
Il remplit ensuite les rôles (projectile, cible…) et, s’il le veut, les
paramètres de l’étude.

Six types courants sont proposés par **Types courants…** dans l’éditeur de
la bibliothèque. Ils sont composés à partir du catalogue installé, puis
modifiables comme les autres. Rien n’est ajouté sans demande.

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
Contournement : RadEdit Legacy sur le .rad généré. **À décider par Louis** :
accepter ces exclusions pour déclarer M6 terminé, en particulier TYPE11.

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
| Articulations, ressorts, /LINK, /CYL_JOINT, /MPC, soudures | Non couvert | Lot suivant. À éditer dans RadEdit Legacy. |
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

Changer les faces de la paire ne change pas les sélections déjà créées. La mise
à jour explicite du contact reste à faire dans le lot suivant.

## Contrôles

Refusés avant l’écriture, la paire .rad existante reste intacte :

- rôle vide, sélection absente, à réparer ou prise sur un ancien maillage ;
- même sélection dans deux rôles, ou pièces et sélection dans un même rôle ;
- contenu incompatible avec le groupe attendu, surface maillée des deux côtés ;
- recette qui ne se compose pas avec le catalogue (carte, ligne, paramètre,
  ligne remplie sans son option, groupe dans une colonne d’une autre famille) ;
- surface de pièces BRIC20 (erreur 651 du Starter) ;
- nœud lié par deux /RBODY ou /RBE2 sur un même degré de liberté.

Signalés sans bloquer, dans le bilan et le rapport :

- blocage posé sur des nœuds liés par un /RBODY ou un /RBE2 ;
- nœuds secondaires d’un /INTER/TYPE2 aussi bloqués ou liés, sauf Spotflag 25, 27 ou 28 ;
- nœuds communs aux deux côtés d’un /INTER/TYPE2 ;
- valeur d’option absente des choix documentés par le catalogue ;
- type avec érosion posé sur une sélection de faces : seule la peau choisie est suivie ;
- surface sur des éléments du second ordre : segments sur les nœuds de coin seulement.

Non contrôlés : pénétrations initiales, jeux, chaînes de /INTER/TYPE2, mouvements
imposés sur des nœuds secondaires, pertinence physique des options et des valeurs.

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
7. Générer les deux .rad, lancer le Starter et lire ses messages sur les interfaces.

Pour contrôler une installation, donner à `SIMULHUB_CFG_RADIOSS` le dossier
`hm_cfg_files/config/CFG` et lancer `tests/test_hub_types_contact.py`.
