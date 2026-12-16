---
document: rad_contacts_format.en.md
version: "1.0"
format_fichier: 1
module: rad_contacts.py 0.2
date: 2026-12-16
---
<!-- File version: 1.0 (2026-12-16). Translated from rad_contacts_format.md version 1.0. When the French document changes, update this file and the version above (tests/test_hub_traductions.py at the SimulHub root checks it). -->

# Format of RadEdit contact recipes (format 1)

*[Version française](rad_contacts_format.md)*

> **Language note.** JSON keys and source prefixes are in French (for example
> `nom` = name, `libelle` = label, `roles`, `parametres` = parameters,
> `groupes` = groups, `lignes` = lines, `champs` = fields). They are part of
> the format: keep them exactly as written.

This document describes the `rad_contacts.json` file and RadEdit's exchange
files (import, export). Both have **exactly the same format**. It is used to
write a recipe by hand, or to have it written by another application (an AI, a
script) from an existing RADIOSS deck, then to import it with
**"Bibliothèque de contacts…" (Contact library) > "Importer…" (Import)**.

Code reference: `rad_contacts.py` (invariants K1 to K10). If this document and
the code differ, the code is authoritative.

---

## 1. File envelope

```json
{
  "format": 1,
  "contacts": [ { …recipe… }, { …recipe… } ]
}
```

- `format`: 1. A file with a higher format is still read, with a warning;
  what is not understood is ignored.
- `contacts`: a list. An unreadable entry does not prevent reading the others;
  it is reported ("n recette(s) illisible(s)", n unreadable recipe(s)) and is
  not imported.
- UTF-8 encoding. Texts that end up in the deck (recipe name, role labels,
  interface names) must stay encodable in **latin-1**, like `.rad` files.

## 2. A recipe

| Key | Type | Mandatory | Role |
|---|---|---|---|
| `nom` | text | yes | Name, unique in the library. Goes into card titles. |
| `categorie` | text | no | Free grouping ("balistique"). |
| `description` | text | no | Free. |
| `version_radioss` | text | no | Version of the source catalogue ("radioss2026"). Information only. |
| `avec_commentaires` | boolean | no (true) | Writes the `#` header lines of the `.cfg` files above the lines. |
| `roles` | list | yes | See 2.1. |
| `parametres` | list | no | See 2.2. |
| `groupes` | list | no | See 2.3. |
| `interfaces` | list | yes (at least one) | See 2.4. |

A recipe contains **no part and no real identifier**. Parts are chosen on
insertion, by role; identifiers are assigned on insertion, from the bases in
`rad_config.ini` (K5).

### 2.1 Roles

```json
{"nom": "projectile", "libelle": "Projectile", "description": ""}
```

- `nom`: internal name, letters/digits/`_`, starts with a letter. It never
  changes after creation: groups refer to it.
- `libelle`: label, displayed and used in generated titles.

### 2.2 Parameters

```json
{"nom": "gap_mini", "libelle": "Gap minimal", "unite": "mm",
 "type": "reel", "defaut": 0.1, "description": ""}
```

- `type`: `"reel"` (real) or `"entier"` (integer).
- `unite` (unit): a symbol from the unit table (below). The value is
  **converted into the units of the deck** (read from its `/BEGIN`) on
  insertion. An integer parameter is always dimensionless (`"-"`): an integer
  is never converted.
- `defaut` (default): expressed in `unite`; `null` = no default, the value
  will be asked on insertion (otherwise the field stays blank).

Available unit symbols (table of the shipped material schema,
`rad_materiaux_lois.toml` 0.5, sections `[dimensions]` and `[unites]`):

| Dimension | Symbols |
|---|---|
| dimensionless | `-` |
| length | `mm`, `m` |
| time | `s`, `ms`, `us` |
| velocity | `m/s` |
| force | `N`, `kN` |
| stiffness | `N/mm`, `N/m` |
| pressure | `GPa`, `MPa`, `Pa` |
| density | `kg/m3`, `g/cm3` |
| frequency | `Hz` |
| strain rate | `1/s` |
| temperature | `K` |
| dynamic viscosity | `MPa.s`, `Pa.s` |
| inverse of a pressure | `1/MPa`, `1/Pa` |
| volumetric heat capacity | `MJ/(m3.K)` |

For a missing unit, add it to the material schema (it serves both libraries),
not to the recipe.

### 2.3 Groups (surfaces, node groups)

```json
{"role": "projectile", "mot_cle": "/SURF/PART/EXT"}
```

- One group per (role, keyword) pair (K6). Its **key** is
  `"<role>:<mot_cle>"`, for example `projectile:/SURF/PART/EXT`: this is what
  `@groupe:` sources refer to.
- `mot_cle` (keyword) **without identifier** (K7): `/SURF/PART/EXT`, not
  `/SURF/PART/EXT/101`.
- Possible keywords: those of `rad_config.ini`, section `[contacts]`,
  `mots_cles_groupes` (by default `/SURF/PART/EXT`, `/SURF/PART/ALL`,
  `/GRNOD/PART`). On insertion, the card is filled with the list of the role's
  parts, ten per line.

### 2.4 Interfaces

```json
{"nom": "Projectile / cible", "mot_cle": "/INTER/TYPE19", "lignes": [ … ]}
```

- `nom`: unique in the recipe, goes into the card title.
- `mot_cle`: without identifier (K7).
- `lignes`: the lines of the card, **in the order of the card**. Each line:

```json
{"format": "%20lg%20lg%20lg%20lg%20lg",
 "champs": ["TYPE7_SCALE", "FRIC", "GAP", "TSTART", "TSTOP"],
 "sources": ["", "@parametre:frottement", "@parametre:gap_mini", "", ""]}
```

- `format` and `champs` must be **copied exactly** from the `.cfg` of the card
  (`FORMAT` line and field names of the `FORMAT` section). A line is
  recognised by its format **and** its field names (K2): in TYPE19, the
  Stfac…Tstop line and the C1…C5 line have the same format, only the names
  tell them apart. A line that matches no template of the catalogue makes the
  recipe non-insertable (it is still imported, and reported).
- `sources`: one per field, in the same order.

## 3. Field sources

| Source | Meaning | Allowed fields |
|---|---|---|
| `""` | empty: RADIOSS applies its default value | all |
| `"=2"` | fixed value written as is | **integers only** (K3) |
| `"@parametre:<nom>"` | value of the parameter, converted into the units of the deck | reals; integers if the parameter is an integer |
| `"@groupe:<role>:<mot_cle>"` | identifier assigned to the group | integers |
| `"@titre"` | generated title | text |

- **No real as a fixed value (K3).** A gap, a friction, a stiffness always go
  through a parameter, even if they never change: this is what guarantees unit
  conversion.
- Reserved columns (`_BLANK_` field of the `.cfg`) stay `""`.
- Generated titles: `"<recipe name> - <interface name>"` for an interface,
  `"<recipe name> - <role label> (SURF/PART/EXT)"` for a group.

## 4. Which lines to keep

A line missing from `lignes` **is not written at all**: it is not replaced by
a blank line. Yet RADIOSS reads an `/INTER` card line by line, by position.
Removing a **mandatory** line (even an entirely blank one) shifts all the
following ones: the starter would for example read the Stfac line as the
Fscale_gap line, without necessarily reporting it.

Rule to follow:

- keep **all the lines RADIOSS expects** for this card, including those left
  entirely empty (all sources `""`);
- only remove the **conditional** lines that do not apply (for example C1…C5
  of TYPE19 when Ifric is 0).

The editor offers all the variants of the `.cfg` without knowing which ones are
conditional. It is up to the recipe author to decide, with the OpenRADIOSS
reference of the card at hand. **A deck that runs is the best reference**: it
contains exactly the lines the starter accepted.

## 5. Writing a recipe from a deck

Method for a person or an AI given an extract of a deck:

1. **Find the cards**: each `/INTER/…/<id>` becomes an interface, and each
   `/SURF/…/<id>` or `/GRNOD/…/<id>` it refers to becomes a group. Choose a
   role per set of parts ("projectile", "cible" (target)).
2. **Copy the lines in the order of the deck**, one `lignes` entry per data
   line (`#` lines do not count), including blank lines.
3. **Format and field names: take the `.cfg`, not the deck's comment.** The
   `#` comments of a deck give the columns and readable labels, but **not the
   internal names** that K2 requires: `Stfac` is called `TYPE7_SCALE`,
   `Gapmin` is called `GAP`, `surf_IDs` is called `secondaryentityids`. You
   need the `.cfg` of the card for the OpenRADIOSS version used
   (`CFG/radioss2026/INTER/…`). Without it, the recipe imports but stays
   "non insérable" (non-insertable) until corrected in the editor: the
   "Aperçu" (Preview) tab lists the unrecognised lines.
4. **Replace each value** with a source:
   - surface or group identifier → `@groupe:<role>:<mot_cle>`;
   - real (gap, friction, stiffness scale, time) → a parameter, with the unit
     **in which the value is written in this deck** (read from its `/BEGIN`)
     and that value as `defaut`;
   - option integer (Istf, Igap, Idel, Ifric…) → `=value`, or an integer
     parameter if it must vary from one use to the next;
   - empty field in the deck → `""`;
   - title line → `@titre`.
5. **Share parameters**: the same friction used by three interfaces is **one**
   parameter referred to three times.
6. **Import**, then open the recipe in the editor: the "Aperçu" (Preview) tab
   composes the recipe with fictitious parts and identifiers and lists the
   problems. Compare it with the original deck.

## 6. Import and export

- **Export**: writes the checked recipes, as they are in the editor (unsaved
  changes included). Refused onto `rad_contacts.json` itself (K1). An
  incomplete recipe is exported too.
- **Import**: the source file is only read (K10). For each recipe:
  - free name → added;
  - name already in the library → added as `nom (importé)` (name (imported))
    by default; "Remplacer l'existante" (Replace the existing one) must be
    chosen explicitly, line by line;
  - name duplicated in the file → the second becomes `nom (importé)`,
    `nom (importé 2)`…;
  - incomplete recipe → imported anyway, and reported.

  Imports go into the editor's list: **you must save** for them to be written
  to `rad_contacts.json`. Closing without saving cancels them.

## 7. Complete example

"Balistique" (ballistic) recipe: three TYPE19 (projectile/target and two
self-contacts) on two surfaces. **Fictitious values**, and lines reduced for
illustration: following section 4, a real recipe also keeps the mandatory lines
left empty (Fscale_gap, Stmin…). Formats and field names come from the
`INTER/inter_type19.cfg` file of radioss2026; they must be checked again on the
installation used.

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

In a deck in Mg/mm/s, the first interface gives (surfaces 101 and 102,
interface 201):

```
/INTER/TYPE19/201
Balistique - Projectile / cible
# surf_IDs  surf_IDm      Istf      Ithe      Igap     Iedge      Ibag      Idel     Icurv
       101       102         4                                                 2
#              Stfac                Fric              Gapmin              Tstart               Tstop
                                    0.15                 0.1
```

In a deck in kg/m/s, `Gapmin` becomes `0.0001`: this is the conversion that K3
guarantees.
