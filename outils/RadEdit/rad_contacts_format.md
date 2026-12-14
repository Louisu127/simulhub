---
document: rad_contacts_format.md
version: "1.0"
format_fichier: 1
module: rad_contacts.py 0.2
date: 2026-10-26
---

# Format des recettes de contacts RadEdit (format 1)

Ce document décrit le fichier `rad_contacts.json` et les fichiers d'échange
(import, export) de RadEdit. Les deux ont **exactement le même format**. Il
sert à écrire une recette à la main, ou à la faire écrire par une autre
application (une IA, un script) à partir d'un deck RADIOSS existant, puis à
l'importer avec **Bibliothèque de contacts… > Importer…**.

Référence du code : `rad_contacts.py` (invariants K1 à K10). En cas d'écart
entre ce document et le code, c'est le code qui fait foi.

---

## 1. Enveloppe du fichier

```json
{
  "format": 1,
  "contacts": [ { …recette… }, { …recette… } ]
}
```

- `format` : 1. Un fichier de format supérieur est lu quand même, avec un
  avertissement ; ce qui n'est pas compris est ignoré.
- `contacts` : une liste. Une entrée illisible n'empêche pas de lire les
  autres ; elle est signalée (« n recette(s) illisible(s) ») et n'est pas
  importée.
- Encodage UTF-8. Les textes qui finissent dans le deck (nom de la recette,
  libellés des rôles, noms des interfaces) doivent rester encodables en
  **latin-1**, comme les fichiers `.rad`.

## 2. Une recette

| Clé | Type | Obligatoire | Rôle |
|---|---|---|---|
| `nom` | texte | oui | Nom unique dans la bibliothèque. Entre dans les titres des cartes. |
| `categorie` | texte | non | Regroupement libre (« balistique »). |
| `description` | texte | non | Libre. |
| `version_radioss` | texte | non | Version du catalogue d'origine (« radioss2026 »). Information seulement. |
| `avec_commentaires` | booléen | non (vrai) | Écrit les lignes d'en-tête `#` des `.cfg` au-dessus des lignes. |
| `roles` | liste | oui | Voir 2.1. |
| `parametres` | liste | non | Voir 2.2. |
| `groupes` | liste | non | Voir 2.3. |
| `interfaces` | liste | oui (au moins une) | Voir 2.4. |

Une recette ne contient **aucune pièce et aucun identifiant réel**. Les
pièces sont choisies à l'insertion, par rôle ; les identifiants sont attribués
à l'insertion, à partir des bases de `rad_config.ini` (K5).

### 2.1 Rôles

```json
{"nom": "projectile", "libelle": "Projectile", "description": ""}
```

- `nom` : nom interne, lettres/chiffres/`_`, commence par une lettre. Il ne
  change plus après création : les groupes le citent.
- `libelle` : affiché, et utilisé dans les titres générés.

### 2.2 Paramètres

```json
{"nom": "gap_mini", "libelle": "Gap minimal", "unite": "mm",
 "type": "reel", "defaut": 0.1, "description": ""}
```

- `type` : `"reel"` ou `"entier"`.
- `unite` : un symbole de la table des unités (ci-dessous). La valeur est
  **convertie dans les unités du deck** (lues dans son `/BEGIN`) à l'insertion.
  Un paramètre entier est toujours sans dimension (`"-"`) : un entier n'est
  jamais converti.
- `defaut` : exprimé dans `unite` ; `null` = pas de défaut, la valeur sera
  demandée à l'insertion (sinon le champ reste blanc).

Symboles d'unités disponibles (table du schéma des matériaux livré,
`rad_materiaux_lois.toml` 0.5, sections `[dimensions]` et `[unites]`) :

| Dimension | Symboles |
|---|---|
| sans dimension | `-` |
| longueur | `mm`, `m` |
| temps | `s`, `ms`, `us` |
| vitesse | `m/s` |
| force | `N`, `kN` |
| raideur | `N/mm`, `N/m` |
| pression | `GPa`, `MPa`, `Pa` |
| masse volumique | `kg/m3`, `g/cm3` |
| fréquence | `Hz` |
| vitesse de déformation | `1/s` |
| température | `K` |
| viscosité dynamique | `MPa.s`, `Pa.s` |
| inverse d'une pression | `1/MPa`, `1/Pa` |
| capacité thermique volumique | `MJ/(m3.K)` |

Pour une unité absente, l'ajouter au schéma des matériaux (elle sert aux deux
bibliothèques), pas à la recette.

### 2.3 Groupes (surfaces, groupes de nœuds)

```json
{"role": "projectile", "mot_cle": "/SURF/PART/EXT"}
```

- Un groupe par couple (rôle, mot-clé) (K6). Sa **clé** est
  `"<role>:<mot_cle>"`, par exemple `projectile:/SURF/PART/EXT` : c'est elle
  que citent les sources `@groupe:`.
- `mot_cle` **sans identifiant** (K7) : `/SURF/PART/EXT`, pas
  `/SURF/PART/EXT/101`.
- Mots-clés possibles : ceux de `rad_config.ini`, section `[contacts]`,
  `mots_cles_groupes` (par défaut `/SURF/PART/EXT`, `/SURF/PART/ALL`,
  `/GRNOD/PART`). À l'insertion, la carte est remplie avec la liste des pièces
  du rôle, dix par ligne.

### 2.4 Interfaces

```json
{"nom": "Projectile / cible", "mot_cle": "/INTER/TYPE19", "lignes": [ … ]}
```

- `nom` : unique dans la recette, entre dans le titre de la carte.
- `mot_cle` : sans identifiant (K7).
- `lignes` : les lignes de la carte, **dans l'ordre de la carte**. Chaque ligne :

```json
{"format": "%20lg%20lg%20lg%20lg%20lg",
 "champs": ["TYPE7_SCALE", "FRIC", "GAP", "TSTART", "TSTOP"],
 "sources": ["", "@parametre:frottement", "@parametre:gap_mini", "", ""]}
```

- `format` et `champs` doivent être **recopiés exactement** du `.cfg` de la
  carte (ligne `FORMAT` et noms des champs de la section `FORMAT`). Une ligne
  est reconnue par son format **et** ses noms de champs (K2) : dans TYPE19,
  la ligne Stfac…Tstop et la ligne C1…C5 ont le même format, seuls les noms
  les distinguent. Une ligne qui ne correspond à aucun gabarit du catalogue
  rend la recette non insérable (elle est quand même importée, signalée).
- `sources` : une par champ, dans le même ordre.

## 3. Sources d'un champ

| Source | Sens | Champs admis |
|---|---|---|
| `""` | vide : RADIOSS applique sa valeur par défaut | tous |
| `"=2"` | valeur fixe écrite telle quelle | **entiers seulement** (K3) |
| `"@parametre:<nom>"` | valeur du paramètre, convertie dans les unités du deck | réels ; entiers si le paramètre est entier |
| `"@groupe:<role>:<mot_cle>"` | identifiant attribué au groupe | entiers |
| `"@titre"` | titre généré | texte |

- **Aucun réel en valeur fixe (K3).** Un gap, un frottement, une raideur
  passent toujours par un paramètre, même s'ils ne changent jamais : c'est ce
  qui garantit la conversion d'unités.
- Les colonnes réservées (champ `_BLANK_` du `.cfg`) restent `""`.
- Titres générés : `"<nom recette> - <nom interface>"` pour une interface,
  `"<nom recette> - <libellé rôle> (SURF/PART/EXT)"` pour un groupe.

## 4. Quelles lignes retenir

Une ligne absente de `lignes` **n'est pas écrite du tout** : elle n'est pas
remplacée par une ligne blanche. Or RADIOSS lit une carte `/INTER` ligne par
ligne, par position. Retirer une ligne **obligatoire** (même entièrement
blanche) décale toutes les suivantes : le starter lirait par exemple la ligne
Stfac comme la ligne Fscale_gap, sans forcément le signaler.

Règle à suivre :

- garder **toutes les lignes que RADIOSS attend** pour cette carte, y compris
  celles qu'on laisse entièrement vides (toutes les sources à `""`) ;
- ne retirer que les lignes **conditionnelles** qui ne s'appliquent pas (par
  exemple C1…C5 de TYPE19 quand Ifric vaut 0).

L'éditeur propose toutes les variantes du `.cfg` sans savoir lesquelles sont
conditionnelles. C'est à l'auteur de la recette de décider, la référence
OpenRADIOSS de la carte à la main. **Un deck qui tourne est la meilleure
référence** : il contient exactement les lignes que le starter a acceptées.

## 5. Écrire une recette à partir d'un deck

Méthode pour une personne ou une IA à qui l'on donne un extrait de deck :

1. **Repérer les cartes** : chaque `/INTER/…/<id>` devient une interface, et
   chaque `/SURF/…/<id>` ou `/GRNOD/…/<id>` qu'elle cite devient un groupe.
   Choisir un rôle par ensemble de pièces (« projectile », « cible »).
2. **Recopier les lignes dans l'ordre du deck**, une entrée `lignes` par ligne
   de données (les lignes `#` ne comptent pas), y compris les lignes blanches.
3. **Format et noms de champs : prendre le `.cfg`, pas le commentaire du
   deck.** Les commentaires `#` d'un deck donnent les colonnes et des
   étiquettes lisibles, mais **pas les noms internes** que K2 exige :
   `Stfac` s'appelle `TYPE7_SCALE`, `Gapmin` s'appelle `GAP`,
   `surf_IDs` s'appelle `secondaryentityids`. Il faut le `.cfg` de la carte
   pour la version d'OpenRADIOSS utilisée (`CFG/radioss2026/INTER/…`). Sans
   lui, la recette s'importe mais reste « non insérable » jusqu'à correction
   dans l'éditeur : l'onglet Aperçu liste les lignes non reconnues.
4. **Remplacer chaque valeur** par une source :
   - identifiant de surface ou de groupe → `@groupe:<role>:<mot_cle>` ;
   - réel (gap, frottement, échelle de raideur, temps) → un paramètre, avec
     l'unité **dans laquelle la valeur est écrite dans ce deck** (lue dans
     son `/BEGIN`) et cette valeur comme `defaut` ;
   - entier d'option (Istf, Igap, Idel, Ifric…) → `=valeur`, ou un paramètre
     entier s'il doit varier d'une utilisation à l'autre ;
   - champ vide dans le deck → `""` ;
   - ligne de titre → `@titre`.
5. **Partager les paramètres** : un même frottement utilisé par trois
   interfaces est **un** paramètre cité trois fois.
6. **Importer**, puis ouvrir la recette dans l'éditeur : l'onglet Aperçu
   compose la recette avec des pièces et identifiants fictifs et liste les
   problèmes. Le comparer au deck d'origine.

## 6. Import et export

- **Export** : écrit les recettes cochées, telles qu'elles sont dans l'éditeur
  (modifications non enregistrées comprises). Refusé sur `rad_contacts.json`
  lui-même (K1). Une recette incomplète s'exporte aussi.
- **Import** : le fichier source est seulement lu (K10). Pour chaque recette :
  - nom libre → ajoutée ;
  - nom déjà dans la bibliothèque → ajoutée sous `nom (importé)` par défaut ;
    « Remplacer l'existante » doit être choisi explicitement, ligne par ligne ;
  - nom en double dans le fichier → la seconde devient `nom (importé)`,
    `nom (importé 2)`… ;
  - recette incomplète → importée quand même, signalée.

  L'import va dans la liste de l'éditeur : **il faut enregistrer** pour qu'il
  soit écrit dans `rad_contacts.json`. Fermer sans enregistrer l'annule.

## 7. Exemple complet

Recette « Balistique » : trois TYPE19 (projectile/cible et deux auto-contacts)
sur deux surfaces. **Valeurs fictives**, et lignes réduites à titre
d'illustration : selon la section 4, une recette réelle garde aussi les lignes
obligatoires laissées vides (Fscale_gap, Stmin…). Les formats et noms de
champs proviennent du `.cfg` `INTER/inter_type19.cfg` de radioss2026 ; ils
doivent être revérifiés sur l'installation utilisée.

```json
{
  "format": 1,
  "contacts": [
    {
      "nom": "Balistique",
      "categorie": "balistique",
      "description": "",
      "version_radioss": "radioss2026",
      "avec_commentaires": true,
      "roles": [
        {"nom": "projectile", "libelle": "Projectile", "description": ""},
        {"nom": "cible", "libelle": "Cible", "description": ""}
      ],
      "parametres": [
        {"nom": "frottement", "libelle": "Frottement", "unite": "-",
         "type": "reel", "defaut": 0.15, "description": ""},
        {"nom": "gap_mini", "libelle": "Gap minimal", "unite": "mm",
         "type": "reel", "defaut": 0.1, "description": ""},
        {"nom": "istf", "libelle": "Istf", "unite": "-",
         "type": "entier", "defaut": 4, "description": ""}
      ],
      "groupes": [
        {"role": "projectile", "mot_cle": "/SURF/PART/EXT"},
        {"role": "cible", "mot_cle": "/SURF/PART/ALL"}
      ],
      "interfaces": [
        {
          "nom": "Projectile / cible",
          "mot_cle": "/INTER/TYPE19",
          "lignes": [
            {"format": "%-100s", "champs": ["TITLE"], "sources": ["@titre"]},
            {"format": "%10d%10d%10d%10d%10d%10d%10d%10d%10d",
             "champs": ["secondaryentityids", "mainentityids", "type7_Istf", "Ithe",
                        "Igap", "Iedge_Type19", "Ibag", "Idel7", "Icurv"],
             "sources": ["@groupe:projectile:/SURF/PART/EXT",
                         "@groupe:cible:/SURF/PART/ALL",
                         "@parametre:istf", "", "", "", "", "=2", ""]},
            {"format": "%20lg%20lg%20lg%20lg%20lg",
             "champs": ["TYPE7_SCALE", "FRIC", "GAP", "TSTART", "TSTOP"],
             "sources": ["", "@parametre:frottement", "@parametre:gap_mini", "", ""]}
          ]
        },
        {
          "nom": "Auto-contact projectile",
          "mot_cle": "/INTER/TYPE19",
          "lignes": [
            {"format": "%-100s", "champs": ["TITLE"], "sources": ["@titre"]},
            {"format": "%10d%10d%10d%10d%10d%10d%10d%10d%10d",
             "champs": ["secondaryentityids", "mainentityids", "type7_Istf", "Ithe",
                        "Igap", "Iedge_Type19", "Ibag", "Idel7", "Icurv"],
             "sources": ["@groupe:projectile:/SURF/PART/EXT", "",
                         "@parametre:istf", "", "", "", "", "=2", ""]},
            {"format": "%20lg%20lg%20lg%20lg%20lg",
             "champs": ["TYPE7_SCALE", "FRIC", "GAP", "TSTART", "TSTOP"],
             "sources": ["", "@parametre:frottement", "@parametre:gap_mini", "", ""]}
          ]
        },
        {
          "nom": "Auto-contact cible",
          "mot_cle": "/INTER/TYPE19",
          "lignes": [
            {"format": "%-100s", "champs": ["TITLE"], "sources": ["@titre"]},
            {"format": "%10d%10d%10d%10d%10d%10d%10d%10d%10d",
             "champs": ["secondaryentityids", "mainentityids", "type7_Istf", "Ithe",
                        "Igap", "Iedge_Type19", "Ibag", "Idel7", "Icurv"],
             "sources": ["@groupe:cible:/SURF/PART/ALL", "",
                         "@parametre:istf", "", "", "", "", "=2", ""]},
            {"format": "%20lg%20lg%20lg%20lg%20lg",
             "champs": ["TYPE7_SCALE", "FRIC", "GAP", "TSTART", "TSTOP"],
             "sources": ["", "@parametre:frottement", "@parametre:gap_mini", "", ""]}
          ]
        }
      ]
    }
  ]
}
```

Dans un deck en Mg/mm/s, la première interface donne (surfaces 101 et 102,
interface 201) :

```
/INTER/TYPE19/201
Balistique - Projectile / cible
# surf_IDs  surf_IDm      Istf      Ithe      Igap     Iedge      Ibag      Idel     Icurv
       101       102         4                                                 2
#              Stfac                Fric              Gapmin              Tstart               Tstop
                                    0.15                 0.1
```

Dans un deck en kg/m/s, `Gapmin` devient `0.0001` : c'est la conversion que
K3 garantit.
