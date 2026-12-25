# Bibliothèques prêtes à importer

Version 1.3, 2026-12-25.

L’installeur copie ces deux fichiers comme bibliothèques de départ de SimulHub, si
le poste n’en a pas encore (IS5 de `installeur/SimulHub.iss`). L’import décrit
ici ne sert donc qu’à compléter une bibliothèque existante.

`contacts_courants.json` contient les six types de contact courants, prêts à
l’emploi : contact entre deux corps, auto-contact, impact avec auto-contact,
perforation avec érosion, nœuds contre une surface, collage. Il contient aussi
« Contact entre deux corps (demonstration) » : le même contact avec Istf = 4, pour un
corps souple contre un corps raide.

**Bibliothèques → Contacts… → Importer…**, choisir ce fichier, garder les
recettes voulues, puis **Enregistrer**. Un nom déjà pris est renommé, rien n’est
écrasé sans choix. La bibliothèque personnelle reste
`outils/RadEdit/rad_contacts.json`, hors du dépôt.

Les recettes sont composées avec les CFG `radioss2026`. Frottement, pénétrations
initiales et raideur sont vides : RADIOSS applique ses défauts. Exception :
Idel = 1 pour la perforation avec érosion. Aucun de ces types n’a encore été lu
par un Starter réel.

Source : `radcoeur/rad_contacts_types.toml`. Après une modification de ce
fichier, refaire le JSON : ajouter les six types par **Types courants…** dans une
bibliothèque vide, puis **Exporter…**. Y remettre ensuite le contact de démonstration. `tests/test_hub_types_contact.py` compare
les deux.

`materiaux_demonstration.json` contient les matériaux cités par les
[études de démonstration](../docs/demonstrations.md). **Bibliothèques → Matériaux… →
Importer…**, puis **Enregistrer**. Écrit par `outils/demonstrations/creer_etudes.py`.
