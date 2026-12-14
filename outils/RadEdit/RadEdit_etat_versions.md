# RadEdit — État des versions

**Version de ce fichier : v1.1 (mis à jour le 2026-09-25)**
Source : synchronisé depuis la mémoire Claude (`radedit.md`), à jour au 2026-09-17.
Ce fichier n'est pas mis à jour en temps réel : il reflète un instantané pris à la date ci-dessus. La mémoire Claude reste la référence courante entre deux instantanés.

## État courant

Version globale : **v0.17** (bibliothèque de contacts, première livraison : éditeur de recettes + cœur, 2026-09-25)

## Versions par fichier

- `rad_gui.py` : v0.15
- `rad_gui_contacts.py` : v0.1 (nouveau)
- `rad_contacts.py` : v0.1 (nouveau)
- `rad_contacts.json` : format 1 (nouveau, créé au premier enregistrement)
- `rad_insertion.py` : v0.3
- `rad_config.py` : v0.12
- `rad_config.ini` : v0.12
- `rad_cartes.py` : v0.5
- `rad_materiaux.py` : v0.4
- `rad_materiaux_lois.toml` : v0.5
- `rad_materiaux.json` : format 3
- `rad_unites.py` : v0.1
- `rad_deck.py` : v0.1 (inchangé depuis l'origine)
- `rad_fichier.py` : v0.3 (inchangé depuis l'origine)
- `rad_favoris.py` : v0.1 (inchangé depuis l'origine)
- `rad_reglages.py` : v0.1 (inchangé depuis l'origine)
- `rad_rapport.py` : v0.2 (inchangé depuis l'origine)
- `README.md` : v0.17
- `test_rad_materiaux.py` : v0.5
- `test_rad_gui.py` : v0.14
- `test_rad_gui_contacts.py` : v0.1 (nouveau)
- `test_rad_contacts.py` : v0.1 (nouveau)
- `test_rad_insertion.py` : v0.3
- `test_rad_config.py` : v0.12
- `test_rad_cartes.py` : v0.5
- `test_rad_unites.py` : v0.1
- `.bat` : v0.6
- `pytest.ini` : v0.1

531 tests passent + 2 ignorés (composition des lois et de la recette balistique sur le vrai catalogue, sans installation OpenRADIOSS). Le test de la recette balistique a été exécuté à part sur les .cfg radioss2026 du dépôt OpenRADIOSS : il passe.

## Attention

Le journal d'avancement du projet (`claude/journal_avancement.md`) s'arrêtait, avant la mise à jour du 2026-09-25, à l'entrée du 2026-09-14 (RadEdit v0.14). Les versions 0.15 et 0.16 n'y avaient pas été journalisées — voir l'entrée du 2026-09-25 pour le détail.
