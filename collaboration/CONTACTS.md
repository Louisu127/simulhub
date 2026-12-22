# Contacts et liaisons (M6)

Version 1.0, 2026-12-22. Ce document dit ce que SimulHub écrit dans le Starter,
ce qu’il contrôle, et ce qui n’a pas été vérifié.

« Utilisable » veut dire : cartes composées et relues par les tests, avec un
catalogue écrit à la main. Aucun calcul n’a été lancé et le catalogue CFG réel
n’était pas disponible pendant ce lot.

## Couverture

| Carte | État | Précisions |
| --- | --- | --- |
| /INTER/TYPE19 | Utilisable | Surfaces de pièces ou sélections de faces. Trois interfaces par recette testées. |
| /INTER/TYPE24 | Utilisable | Deux surfaces, testé sur sélections de faces et sur un mélange pièces et sélection. |
| /INTER/TYPE2 (liaison) | Utilisable | Nœuds secondaires, surface principale. Remarques sur les cumuls cinématiques. |
| /INTER/LAGMUL/TYPE16 | Utilisable | Nœuds et groupe de solides (pièces ou éléments choisis). |
| Autres /INTER du catalogue | Partiel | Recette possible si le catalogue décrit les deux premières colonnes comme groupes. Sinon, recette à écrire dans l’éditeur. Non testées une par une. |
| /RBODY, /RBE2, /RBE3 | Utilisable | Formats d’après la documentation Radioss, non lus dans les CFG. |
| Soudures, ressorts, /LINK, /CYL_JOINT, /MPC | Non couvert | À éditer dans RadEdit Legacy. |
| Contact sur arêtes ou lignes (/LINE) | Non couvert | Aucune sélection de lignes. |
| Coques et poutres | Non couvert | Le mailleur intégré ne produit que des solides. |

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
  Choisir ensuite la recette : contact ou liaison (/INTER/TYPE2).

Changer les faces de la paire ne change pas les sélections déjà créées.

## Contrôles

Refusés avant l’écriture, la paire .rad existante reste intacte :

- rôle vide, sélection absente, à réparer ou prise sur un ancien maillage ;
- même sélection dans deux rôles, ou pièces et sélection dans un même rôle ;
- contenu incompatible avec le groupe attendu, surface maillée des deux côtés ;
- recette qui ne se compose pas avec le catalogue (carte, ligne, paramètre) ;
- surface de pièces BRIC20 (erreur 651 du Starter) ;
- nœud lié par deux /RBODY ou /RBE2 sur un même degré de liberté.

Signalés sans bloquer, dans le bilan et le rapport :

- blocage posé sur des nœuds liés par un /RBODY ou un /RBE2 ;
- nœuds secondaires d’un /INTER/TYPE2 aussi bloqués ou liés, sauf Spotflag 25, 27 ou 28 ;
- nœuds communs aux deux côtés d’un /INTER/TYPE2 ;
- surface sur des éléments du second ordre : segments sur les nœuds de coin seulement.

Non contrôlés : pénétrations initiales, jeux, chaînes de /INTER/TYPE2, mouvements
imposés sur des nœuds secondaires, pertinence des options et des valeurs.

## Parcours à essayer sous Windows

1. Bibliothèques → Contacts → **Depuis le catalogue…**, choisir TYPE2 puis TYPE24
   ou TYPE19. Vérifier les colonnes proposées et l’aperçu. Enregistrer.
2. Sur un assemblage de deux pièces, poser une paire « Contact », puis
   **Définir le contact dans Modèle**.
3. Changer un rôle : choisir des faces dans la vue, puis
   **Affecter les faces ou nœuds choisis**. Vérifier les couleurs.
4. Enregistrer, fermer, rouvrir : le contact et ses sélections doivent revenir.
5. Générer les deux .rad, puis lancer le Starter et lire ses messages.
