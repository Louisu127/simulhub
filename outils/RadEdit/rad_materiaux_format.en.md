<!--
Document : rad_materiaux_format.en.md
File version: 1.4 (2026-12-26). Translated from rad_materiaux_format.md version 1.4.
Describes: the format of RadEdit material files, formats 4 and 5
           (rad_materiaux.py 0.11, hub_bib_materiaux.py 1.1)
When the French document changes, update this file and the version above
(tests/test_hub_traductions.py at the SimulHub root checks it).
-->

# Format of RadEdit material files

*[Version française](rad_materiaux_format.md)*

> **Language note.** JSON keys, parameter names and unit symbols are in French
> (for example `masse_volumique` = density, `valeur` = value, `unite` = unit).
> They are part of the format: keep them exactly as written.

This document describes the `rad_materiaux.json` file and the exchange files
produced by **"Exporter…"** (Export) in the library editor. Both have
**exactly the same format**: an export, a whole library or a file written by
hand (or by a spreadsheet, a script) are imported the same way.

It serves three purposes:

- writing a material by hand, or generating it from another application;
- understanding what an import will do with a file;
- repairing a damaged library by hand.

The format is deliberately simple: it holds the **data** of the materials. The
**rules** (which parameters exist, in which unit, in which law they go) are in
`rad_materiaux_lois.toml`, which RadEdit never rewrites.

Since M16.1 the schema can also declare law capabilities and compatibility
with a formulation. This metadata is not part of the JSON library format
and does not change generated cards. See the [M16 contract](../../collaboration/M16_MATERIAUX.md) (in French).
The `law34` profile (type `elastomere`) uses `masse_volumique`,
`l34_bulk`, `l34_g0`, `l34_gi` and `l34_beta`. These parameters
use the existing format; no new format number is needed.
The `law95` and `law100_yeoh` (equilibrium only) profiles use
`poly_cXX` coefficients in MPa and `poly_dN` coefficients in 1/MPa.
LAW95 adds the `l95_*` parameters defined in the schema. Same JSON format.

## 1. Overall structure

```json
{
  "format": 4,
  "materiaux": [ { ... }, { ... } ]
}
```

| Key         | Mandatory | Role |
|-------------|-----------|------|
| `format`    | no (default 4) | Format version. Formats 1 to 5 are supported. A newer format is read as well as possible, with a warning. |
| `materiaux` | **yes**   | List of materials. A file without this list is refused, with a message: this is the case of a contact recipe file (`"contacts"`) imported by mistake. |

Encoding: UTF-8. In addition, the **name** of a material must be writable in
latin-1, because it becomes the title of the `/MAT` card (see § 2).

## 2. A material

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

| Key           | Mandatory | Role |
|---------------|-----------|------|
| `nom`         | **yes**   | Name. Identifies the material in the library, and becomes the title of the `/MAT` card. One line, latin-1. |
| `type`        | no        | Key of a type of the schema (`[types]`: `elasto_plastique`, `elastomere`, `mousse`…). It decides which tabs are shown and which laws are offered. A type unknown to the schema is brought back to "no type" (everything is shown). |
| `description` | no        | Free text. |
| `profil`      | no        | Preferred models for new assignments (§ 2.1). |
| `source`      | no        | Origin of the values. Not written into the deck. |
| `valeurs`     | no        | Scalar parameters (§ 3). |
| `courbes`     | no        | Single curves (§ 4). |
| `faisceaux`   | no        | Families of curves identified by an index (§ 5). |
| `series`      | no        | Tables of terms: Ogden, Prony (§ 6). |

A missing key means "not filled in": the matching card field stays blank, so at
the RADIOSS default value.

### 2.1. Material profile (format 5)

In the material library, choose a type and a **Profile law**. The law
determines which failure and viscosity models are available. Guided mode
shows relevant fields and lists missing required data. Clear the checkbox
to see all parameters for this type. Changing profiles preserves values
for other laws. You can save an incomplete record and finish it later.

This field selects tensile-test LAW2 with BIQUAD for an elastoplastic material.

```json
"profil": {"loi": "johnson_cook_traction", "rupture": "biquad"}
```

Use the `[modeles.*]` names in `rad_materiaux_lois.toml`. A nonempty profile
requires `loi`. The keys `rupture` and `viscosite` are optional. Importing
an incompatible profile discards that preference with a warning and keeps
usable material data.

SimulHub copies model choices when creating an assignment or changing
its material. Editing the profile later leaves existing law selections
intact. Parameters and curves still reference the library except for
study-specific overrides. For Mooney-Rivlin LAW42 enter C10 and C01 in
the displayed units. The generator applies the schema factors once.

**No preference** keeps the original automatic selection available.
Files without profiles retain format 4. A profile enables format 5.
Older editors may discard profiles when saving. The study format is unchanged.

Known curve axes and bundle indices are converted to schema units on read.
An incompatible unit excludes the affected curve or entire bundle with a
warning. Correct the source file and import again to restore excluded data.

## 3. Scalar values: always with their unit

```json
"valeurs": {
  "masse_volumique":     { "valeur": 7850, "unite": "kg/m3" },
  "module_young":        { "valeur": 210,  "unite": "GPa" },
  "coefficient_poisson": { "valeur": 0.3,  "unite": "-" },
  "jc_a":                { "valeur": 355,  "unite": "MPa" }
}
```

- The key is the **internal name** of the parameter in
  `rad_materiaux_lois.toml` (section `[parametres.<name>]`).
- `unite` is a symbol from the `[unites]` table of the schema. It does not need
  to be the input unit of the parameter: a value in `MPa` for a parameter
  entered in `GPa` is **converted** on reading.
- `"-"` for a dimensionless quantity (coefficient, flag).

**What happens to a unit that does not fit (M3).** A unit missing from the
schema, or of a different dimension from the parameter's (a density in `MPa`),
is **never reinterpreted**: the value is removed from the material in memory
and reported (when the library is loaded, or in the import dialog). The
material stays usable without it.

**Parameter unknown to the schema (M6).** A value whose key does not exist in
the local schema is kept as is, without unit check, and written back on save.
It is simply not displayed. This is what allows a material to be exchanged
between two workstations whose schemas are not the same version.

Units of the shipped schema (extract): `-`, `kg/m3`, `g/cm3`, `GPa`, `MPa`,
`Pa`, `mm`, `m`, `1/s`, `Hz`, `K`, `s`, `ms`, `us`, `m/s`, `N`, `kN`, `N/mm`,
`N/m`, `1/MPa`, `1/Pa`, `MPa.s`, `Pa.s`, `MJ/(m3.K)`. The authoritative list
is the `[unites]` section of `rad_materiaux_lois.toml`.

## 4. Single curves

```json
"courbes": {
  "bq_echelle": {
    "unite_x": "-",
    "unite_y": "-",
    "points": [[0.5, 1.2], [1.0, 1.0], [4.0, 0.7]]
  }
}
```

- Key: name of a curve of the schema (`[courbes.<name>]`).
- `points`: list of `[x, y]` pairs. Abscissas must be strictly increasing;
  RadEdit does **not sort** them and refuses to insert a curve that is not
  (M7).
- Axis units are checked at insertion time, not on reading: a wrong unit on an
  axis is a refusal, by name, on insertion.

## 5. Curve bundles

A bundle is a family of curves identified by an **index** (`indice`): for
LAW36, LAW70 and LAW88, the strain rate.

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

- One entry per curve, in **strictly increasing** order of index. As for
  curves, nothing is sorted on insertion (M7).
- Each curve becomes a `/FUNCT` in the deck.

## 6. Series of terms

A series is a variable-length table: one **row** (an object) per term, one
**key** per column. Examples: the (mu_i, alpha_i, nu_i) pairs of LAW62, the
Prony terms of `/VISC/PRONY`.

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

- Key of the series: name in `[series.<name>]` of the schema. Column keys:
  names of the columns of this series (`g`, `tau`, `k`, `tau_k` for
  `vp_termes`…).
- An **optional** column may be left out of a term (above, `nu` of the second
  Ogden term): its field stays blank in the card. A missing **mandatory**
  column is refused, by name, on insertion (M9).
- The order of the terms is kept as is. Nothing is sorted or completed.
- Units follow the rule of § 3 (M3, since 0.6 of `rad_materiaux`): a cell with
  an unknown unit or a wrong dimension is removed and reported, but **its term
  stays in place**. Removing the term would shift the following ones.
- Series or column unknown to the local schema: kept as is (M6).

For `/VISC/PRONY`, you enter `tau` (the relaxation time). RadEdit itself
writes `beta = 1/tau` in the card.

## 7. Import: what happens

**"Importer…"** (Import) button of the library editor ("Bibliothèque de
matériaux", Material library).

1. The file is **read, never written** (M11).
2. A dialog shows each material read, its state and the proposed action:

   | State | Default action | Other actions |
   |-------|----------------|---------------|
   | New (free name) | Add | Do not import |
   | Name already used in the library | Add as "nom (importé)" (name (imported)) | Replace the existing one, Do not import |
   | Name duplicated in the file | Add as "nom (importé)" | Do not import |

   Replacing an existing material is **never** the default: it is chosen line
   by line. Several renamings of the same name give "(importé)",
   "(importé 2)"…
3. The materials kept are added to the **editor's list**.
   `rad_materiaux.json` is only written when **Save** is clicked; closing
   without saving abandons the import.
4. Values removed for an unknown unit (§ 3) are listed in the import dialog,
   and counted in the editor's status line.

Importing the library in use into itself is refused: every material would come
back twice.

## 8. Export: what happens

**"Exporter…"** (Export) button of the library editor.

1. The displayed sheet is read again: what is exported is what you see,
   including changes not yet saved.
2. A dialog offers the materials, with the current material checked.
3. The chosen file is written atomically (temporary file then replacement). A
   name without extension gets `.json`.
4. Exporting onto `rad_materiaux.json` itself is **refused** (M1): it would
   replace the library with an extract.

Values are exported in the unit they have in memory, that is the input unit of
the schema. No conversion to the units of a deck is made: the file depends on
no `/BEGIN`.

## 9. Complete example

A minimal file, importable as is: a LAW62 foam with two Ogden terms and two
Maxwell terms.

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

## 10. Format history

| Format | RadEdit (`rad_materiaux`) | Added |
|--------|---------------------------|-------|
| 1 | 0.1 | values, curves |
| 2 | 0.2 | bundles |
| 3 | 0.3 | material type |
| 4 | 0.5 | series; in 0.6, same format for import and export |
