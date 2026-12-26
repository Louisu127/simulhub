<!--
Document : rad_materiaux_format.md
Version  : 1.4 (2026-12-26 : LAW95 et LAW100) ; 1.3 (2026-12-26 : LAW34) ; 1.2 (2026-12-26 : distinction données / capacités du schéma) ; 1.1 (2026-12-21)
Décrit   : le format des fichiers de matériaux de RadEdit, formats 4 et 5
           (rad_materiaux.py 0.11, hub_bib_materiaux.py 1.1)
-->

# Format des fichiers de matériaux de RadEdit

Ce document décrit le fichier `rad_materiaux.json` et les fichiers d'échange
produits par **Exporter…** dans l'éditeur de bibliothèque. Les deux ont
**exactement le même format** : un export, une bibliothèque entière ou un
fichier écrit à la main (ou par un tableur, un script) s'importent de la même
façon.

Il sert à trois choses :

- écrire un matériau à la main, ou le générer depuis une autre application ;
- comprendre ce qu'un import va faire d'un fichier ;
- réparer à la main une bibliothèque abîmée.

Le format est volontairement simple : ce sont les **données** des matériaux.
Les **règles** (quels paramètres existent, dans quelle unité, dans quelle loi
ils vont) sont dans `rad_materiaux_lois.toml`, qui n'est jamais réécrit par
RadEdit.

Depuis M16.1, le schéma peut aussi déclarer les capacités des lois et leur
compatibilité avec une formulation. Ces métadonnées ne sont pas des champs
JSON de la bibliothèque et ne changent pas les cartes générées. Voir le
[contrat M16](../../collaboration/M16_MATERIAUX.md).
Le profil `law34` (type `elastomere`) utilise `masse_volumique`,
`l34_bulk`, `l34_g0`, `l34_gi` et `l34_beta`. Ces paramètres
sont gérés par le format existant, sans nouveau numéro de format.
Les profils `law95` et `law100_yeoh` (équilibre seul) utilisent les
coefficients `poly_cXX` en MPa et `poly_dN` en 1/MPa. LAW95 ajoute
les paramètres `l95_*` définis dans le schéma. Même format JSON.

## 1. Structure générale

```json
{
  "format": 4,
  "materiaux": [ { ... }, { ... } ]
}
```

| Clé         | Obligatoire | Rôle |
|-------------|-------------|------|
| `format`    | non (défaut 4) | Version du format. Les formats 1 à 5 sont lus. Un format plus récent est lu au mieux, avec un avertissement. |
| `materiaux` | **oui**     | Liste des matériaux. Un fichier sans cette liste est refusé, avec un message : c'est le cas d'un fichier de recettes de contact (`"contacts"`) importé par erreur. |

Encodage : UTF-8. Le **nom** d'un matériau doit en plus s'écrire en latin-1,
parce qu'il devient le titre de la carte `/MAT` (voir § 2).

## 2. Un matériau

```json
{
  "nom": "S355 essai",
  "type": "elasto_plastique",
  "description": "Acier de construction, valeurs fictives",
  "source": "Fiche fournisseur, 2024",
  "valeurs":   { ... },
  "courbes":   { ... },
  "faisceaux": { ... },
  "series":    { ... }
}
```

| Clé           | Obligatoire | Rôle |
|---------------|-------------|------|
| `nom`         | **oui**     | Identifie le matériau dans la bibliothèque, et devient le titre de la carte `/MAT`. Une ligne, latin-1. |
| `type`        | non         | Clé d'un type du schéma (`[types]` : `elasto_plastique`, `elastomere`, `mousse`…). Il décide des onglets affichés et des lois proposées. Un type inconnu du schéma est ramené à « sans type » (tout est affiché). |
| `description` | non         | Texte libre. |
| `profil`      | non         | Choix de modèles pour les nouvelles affectations (§ 2.1). |
| `source`      | non         | Origine des valeurs. N'est pas écrit dans le deck. |
| `valeurs`     | non         | Paramètres scalaires (§ 3). |
| `courbes`     | non         | Courbes isolées (§ 4). |
| `faisceaux`   | non         | Familles de courbes repérées par un indice (§ 5). |
| `series`      | non         | Tableaux de termes : Ogden, Prony (§ 6). |

Une clé absente veut dire « non renseigné » : le champ de carte correspondant
reste blanc, donc à la valeur par défaut de RADIOSS.

### 2.1. Profil de matériau (format 5)

Dans **Bibliothèque de matériaux**, choisir un type puis une **Loi du profil**.
Les listes de rupture et de viscosité dépendent de la loi. Le mode guidé
montre les champs utilisés et indique les données obligatoires à renseigner.
Décocher la case pour retrouver tous les paramètres du type. La modification
du profil conserve les valeurs des autres lois. Une fiche incomplète peut
être enregistrée pour être complétée plus tard.

Exemple de champ à ajouter à un matériau élasto-plastique pour utiliser LAW2
à partir d'un essai de traction avec BIQUAD.

```json
"profil": {"loi": "johnson_cook_traction", "rupture": "biquad"}
```

Utiliser les noms des sections `[modeles.*]` de `rad_materiaux_lois.toml`.
La clé `loi` est nécessaire dans un profil non vide. Les clés `rupture`
et `viscosite` sont facultatives. Un profil incompatible est ignoré avec
un avertissement à l'import. Les données exploitables restent disponibles.

SimulHub copie les choix à la création d'une affectation ou au changement
de matériau. Les modifier dans la bibliothèque ne change pas les lois d'une
étude existante. Les valeurs et courbes restent liées à la bibliothèque,
sauf les paramètres remplacés dans l'étude. Pour LAW42 Mooney-Rivlin, saisir
C10 et C01 dans les unités affichées. Le générateur applique les facteurs du
schéma une seule fois.

Avec **Sans préférence**, le choix automatique historique reste disponible.
Un fichier sans profil reste en format 4. La présence d'un profil active le
format 5. Un ancien éditeur peut perdre le profil lors du réenregistrement.
Le format du fichier `.shm` reste inchangé.

Les axes des courbes et les indices des faisceaux connus sont convertis
dans les unités du schéma dès la lecture. Une unité incompatible exclut
la courbe ou le faisceau entier avec un avertissement. Corriger le fichier
source avant de réimporter pour retrouver les données exclues.

## 3. Valeurs scalaires : toujours avec leur unité

```json
"valeurs": {
  "masse_volumique":     { "valeur": 7850, "unite": "kg/m3" },
  "module_young":        { "valeur": 210,  "unite": "GPa" },
  "coefficient_poisson": { "valeur": 0.3,  "unite": "-" },
  "jc_a":                { "valeur": 355,  "unite": "MPa" }
}
```

- La clé est le **nom interne** du paramètre dans `rad_materiaux_lois.toml`
  (section `[parametres.<nom>]`).
- `unite` est un symbole de la table `[unites]` du schéma. Il n'a pas besoin
  d'être l'unité de saisie du paramètre : une valeur en `MPa` pour un paramètre
  saisi en `GPa` est **convertie** à la lecture.
- `"-"` pour une grandeur sans dimension (coefficient, indicateur).

**Ce qui arrive à une unité qui ne convient pas (M3).** Une unité absente du
schéma, ou d'une autre dimension que celle du paramètre (une masse volumique
en `MPa`), n'est **jamais réinterprétée** : la valeur est retirée du matériau
en mémoire et signalée (au chargement de la bibliothèque, ou dans la boîte
d'import). Le matériau reste utilisable sans elle.

**Paramètre inconnu du schéma (M6).** Une valeur dont la clé n'existe pas
dans le schéma local est conservée telle quelle, sans contrôle d'unité, et
réécrite à l'enregistrement. Elle n'est simplement pas affichée. C'est ce qui
permet d'échanger un matériau entre deux postes dont les schémas n'ont pas la
même version.

Unités du schéma livré (extrait) : `-`, `kg/m3`, `g/cm3`, `GPa`, `MPa`, `Pa`,
`mm`, `m`, `1/s`, `Hz`, `K`, `s`, `ms`, `us`, `m/s`, `N`, `kN`, `N/mm`, `N/m`,
`1/MPa`, `1/Pa`, `MPa.s`, `Pa.s`, `MJ/(m3.K)`. La liste qui fait foi est la
section `[unites]` de `rad_materiaux_lois.toml`.

## 4. Courbes isolées

```json
"courbes": {
  "bq_echelle": {
    "unite_x": "-",
    "unite_y": "-",
    "points": [[0.5, 1.2], [1.0, 1.0], [4.0, 0.7]]
  }
}
```

- Clé : nom d'une courbe du schéma (`[courbes.<nom>]`).
- `points` : liste de couples `[x, y]`. Les abscisses doivent être strictement
  croissantes ; RadEdit ne les **trie pas** et refuse d'insérer une courbe qui
  ne l'est pas (M7).
- Les unités des axes sont contrôlées au moment d'insérer, pas à la lecture :
  une unité fausse sur un axe est un refus nommé à l'insertion.

## 5. Faisceaux de courbes

Un faisceau est une famille de courbes repérées par un **indice** : pour
LAW36, LAW70 et LAW88, la vitesse de déformation.

```json
"faisceaux": {
  "l70_charge": [
    {
      "indice":  { "valeur": 0.04, "unite": "1/s" },
      "unite_x": "-",
      "unite_y": "MPa",
      "points":  [[0.0, 0.0], [0.05, 0.2], [0.6, 0.4], [0.9, 5.0]]
    },
    {
      "indice":  { "valeur": 1000, "unite": "1/s" },
      "unite_x": "-",
      "unite_y": "MPa",
      "points":  [[0.0, 0.0], [0.05, 0.3], [0.6, 0.6], [0.9, 7.0]]
    }
  ]
}
```

- Une entrée par courbe, dans l'ordre des indices **strictement croissants**.
  Comme pour les courbes, rien n'est trié à l'insertion (M7).
- Chaque courbe devient une `/FUNCT` dans le deck.

## 6. Séries de termes

Une série est un tableau de longueur variable : une **ligne** (un objet) par
terme, une **clé** par colonne. Exemples : les couples (mu_i, alpha_i, nu_i) de
LAW62, les termes de Prony de `/VISC/PRONY`.

```json
"series": {
  "vp_termes": [
    { "g": { "valeur": 2.0, "unite": "MPa" }, "tau": { "valeur": 1e-5, "unite": "s" } },
    { "g": { "valeur": 0.5, "unite": "MPa" }, "tau": { "valeur": 1e-3, "unite": "s" } }
  ],
  "l62_ogden": [
    { "mu": { "valeur": 2, "unite": "MPa" }, "alpha": { "valeur": 2,  "unite": "-" },
      "nu": { "valeur": 0.495, "unite": "-" } },
    { "mu": { "valeur": 1, "unite": "MPa" }, "alpha": { "valeur": -2, "unite": "-" } }
  ]
}
```

- Clé de la série : nom dans `[series.<nom>]` du schéma. Clés des colonnes :
  noms des colonnes de cette série (`g`, `tau`, `k`, `tau_k` pour
  `vp_termes`…).
- Une colonne **facultative** peut être omise dans un terme (ci-dessus, `nu`
  du second terme d'Ogden) : son champ reste blanc dans la carte. Une colonne
  **obligatoire** omise est refusée, nommée, à l'insertion (M9).
- L'ordre des termes est conservé tel quel. Rien n'est trié ni complété.
- Les unités suivent la règle du § 3 (M3, depuis la 0.6 de `rad_materiaux`) :
  une cellule d'unité inconnue ou de dimension fausse est retirée et
  signalée, mais **son terme reste à sa place**. Retirer le terme décalerait
  les suivants.
- Série ou colonne inconnue du schéma local : conservée telle quelle (M6).

Pour `/VISC/PRONY`, on saisit `tau` (le temps de relaxation). RadEdit écrit
lui-même `beta = 1/tau` dans la carte.

## 7. Import : ce qui se passe

Bouton **Importer…** de l'éditeur de bibliothèque (Bibliothèque de matériaux).

1. Le fichier est **lu, jamais écrit** (M11).
2. Une boîte affiche chaque matériau lu, son état et l'action proposée :

   | État | Action par défaut | Autres actions |
   |------|-------------------|----------------|
   | Nouveau (nom libre) | Ajouter | Ne pas importer |
   | Nom déjà pris dans la bibliothèque | Ajouter sous « nom (importé) » | Remplacer l'existant, Ne pas importer |
   | Nom en double dans le fichier | Ajouter sous « nom (importé) » | Ne pas importer |

   Le remplacement d'un matériau existant n'est **jamais** choisi par défaut :
   il se choisit ligne par ligne. Plusieurs renommages du même nom donnent
   « (importé) », « (importé 2) »…
3. Les matériaux retenus s'ajoutent à la **liste de l'éditeur**.
   `rad_materiaux.json` n'est écrit qu'au clic sur **Enregistrer** ; fermer
   sans enregistrer abandonne l'import.
4. Les valeurs retirées pour unité inconnue (§ 3) sont listées dans la boîte
   d'import, et comptées dans la ligne d'état de l'éditeur.

Importer la bibliothèque en service dans elle-même est refusé : chaque
matériau reviendrait en double.

## 8. Export : ce qui se passe

Bouton **Exporter…** de l'éditeur de bibliothèque.

1. La fiche affichée est relue : ce qui est exporté est ce qu'on voit, y
   compris les modifications pas encore enregistrées.
2. Une boîte propose les matériaux, le matériau courant coché.
3. Le fichier choisi est écrit de façon atomique (fichier temporaire puis
   remplacement). Un nom sans extension reçoit `.json`.
4. L'export sur `rad_materiaux.json` lui-même est **refusé** (M1) : il
   remplacerait la bibliothèque par un extrait.

Les valeurs sont exportées dans l'unité où elles sont en mémoire, c'est-à-dire
l'unité de saisie du schéma. Aucune conversion vers les unités d'un deck n'est
faite : le fichier ne dépend d'aucun `/BEGIN`.

## 9. Exemple complet

Un fichier minimal, importable tel quel : une mousse LAW62 à deux termes
d'Ogden et deux termes de Maxwell.

```json
{
  "format": 4,
  "materiaux": [
    {
      "nom": "Mousse LAW62 essai",
      "type": "mousse",
      "description": "Exemple de la documentation RADIOSS",
      "source": "",
      "valeurs": {
        "masse_volumique":     { "valeur": 1000,  "unite": "kg/m3" },
        "coefficient_poisson": { "valeur": 0.495, "unite": "-" }
      },
      "series": {
        "l62_ogden": [
          { "mu": { "valeur": 2, "unite": "MPa" }, "alpha": { "valeur": 2,  "unite": "-" },
            "nu": { "valeur": 0.495, "unite": "-" } },
          { "mu": { "valeur": 1, "unite": "MPa" }, "alpha": { "valeur": -2, "unite": "-" },
            "nu": { "valeur": 0.4, "unite": "-" } }
        ],
        "l62_prony": [
          { "gamma": { "valeur": 0.2, "unite": "-" }, "tau": { "valeur": 0.007, "unite": "s" } },
          { "gamma": { "valeur": 0.3, "unite": "-" }, "tau": { "valeur": 0.07,  "unite": "s" } }
        ]
      }
    }
  ]
}
```

## 10. Historique du format

| Format | RadEdit (`rad_materiaux`) | Ajout |
|--------|---------------------------|-------|
| 1 | 0.1 | valeurs, courbes |
| 2 | 0.2 | faisceaux |
| 3 | 0.3 | type de matériau |
| 4 | 0.5 | séries ; en 0.6, même format pour l'import et l'export |
