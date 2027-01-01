<!-- File version: 1.6 (2027-01-01). Translated from README.md version 0.25.4. When the French README changes, update this file and the version above (tests/test_hub_traductions.py at the SimulHub root checks it). -->
# RadEdit 0.25 (Legacy)

*[Version française](README.md)*

> **Language note.** RadEdit is developed in French: its code, comments and
> configuration keys are in French. Since 0.24 its menus, buttons and messages
> are written in English. This README still quotes the former French names,
> followed by an English translation in parentheses; the on-screen wording
> may differ slightly.

A dedicated editor for OpenRADIOSS `.rad` files.

It is called by SimulHub like any other external tool, or started on its own
with `Lancer_RadEdit.bat`. **Since 0.25 it no longer works outside SimulHub**
(see "Project R" below).

It opens, highlights, analyses, navigates, **folds**, **edits**, **saves**,
**inserts parameterised cards** and **inserts materials** from a library,
converted into the units of the deck. Since 0.17 it keeps a **contact library**
(recipes of /INTER and /SURF cards); since 0.18 these recipes can be
**imported** and **exported** (see `rad_contacts_format.en.md`); since 0.19
they are **inserted** into the open deck (`Ctrl+Shift+K`). Version 0.21 adds to
the material library **LAW70** (tabulated foam), **LAW62**
(visco-hyperelastic) and the additional viscosities **/VISC/PRONY** and
**/VISC/LPRONY**. Version 0.22 can **import** and **export** materials, like
contact recipes (see `rad_materiaux_format.en.md`). Schema 0.9 (2027-01-01)
adds **LAW97** (JWLB), a reactive explosive, with the **Explosive** material
type.

**Project R (0.25, 2026-12-18).** RadEdit's Qt-free core (`rad_cartes`,
`rad_deck`, `rad_fichier`, `rad_unites`, `rad_insertion`, `rad_materiaux`,
`rad_contacts`, and `rad_materiaux_lois.toml`) moved to the shared package
`SimulHub\radcoeur\`, imported by both RadEdit and SimulHub (pre-processing,
lots 6 and 7). RadEdit is "Legacy": it still starts and its tests stay green,
but no new features are added. It runs on **SimulHub's Python** (Louis's
choice); its former `python\` folder is no longer used and can be deleted.
The `rad_materiaux.json` and `rad_contacts.json` libraries stay in this
folder: SimulHub reads the same ones.

**Shared library editors (2026-12-19).** The material library and contact
library editors (Card menu) are now SimulHub's
(`SimulHub\bureau\hub_bib_materiaux.py` and `hub_bib_contacts.py`), also
opened from the Model page. They are written in French and follow the
language chosen in SimulHub; the rest of RadEdit stays in English. Opening a
library reads it again from disk, and saving is refused if the other program
changed it in the meantime: nothing is overwritten.

**English interface (0.24).** RadEdit becomes a "Legacy" tool: its core will
be shared with SimulHub. Until then, its menus, buttons and messages are
written directly in English, without a translation catalogue. This README
still quotes the former French labels. Messages coming from the core modules
(analysis, materials, contacts) and the labels of `rad_materiaux_lois.toml`
stay in French for now.

---

## 1. Installation

Intended location: `SimulHub\outils\RadEdit\`

RadEdit runs on **SimulHub's Python** (0.25). PySide6, pyside6-scintilla and
pytest are listed in `requirements.txt` at the SimulHub root and are
installed with the rest (setup.exe, or SimulHub's `Installer_dependances.bat`;
the one in this folder only calls it).

> **Pinned versions.** pyside6-scintilla is built for ONE minor version of
> PySide6: 5.6.9.0 requires PySide6 6.12. `requirements.txt` therefore
> pins `PySide6>=6.12,<6.13` and `pyside6-scintilla==5.6.9.0`. To upgrade,
> change both **together**, then run `Lancer_tests.bat` again.

Both `.bat` files (`Lancer_RadEdit.bat`, `Lancer_tests.bat`) find the
interpreter through `_trouver_python.bat`, which calls SimulHub's own
(`python\`, then `WPy64-*\python\`) and checks that pyside6-scintilla is
installed: without it, `pythonw.exe` would fail without any message. The
`radcoeur` package is found through the `..` line of SimulHub's `._pth`, or,
with an ordinary Python, through `rad_racine.py` (imported first by `rad_gui`,
`rad_web`, `rad_rapport` and `conftest.py`).

**Only one setting is required before the first start**: the `cfg_radioss`
key of `rad_config.ini`, which must point to the `config\CFG` folder of the
OpenRADIOSS installation. This is where RadEdit reads everything it knows about
the language. Without it, it refuses to start with an explicit message.

```
Lancer_RadEdit.bat                     opens the window
Lancer_RadEdit.bat my_run_0000.rad     opens this file directly
```

No absolute path appears in the delivered files. The `.bat` files derive the
folders from their own location.

---

## 2. Where RadEdit's knowledge comes from

From nowhere but the OpenRADIOSS `.cfg` files. No keyword and no column width
is hard-coded.

These files are **read in place**, never copied: RadEdit therefore follows
OpenRADIOSS updates automatically, and the Siemens licence that covers them is
not affected.

Two mechanisms, both essential and both invisible unless you know them:

**Version folders are increments, not copies.** `radioss2026` only contains
what changed that year (61 files); the description of `/NODE`, unchanged
forever, only lives in `radioss41` (34 files). Each version, however, has a
complete index, `data_hierarchy.cfg`. RadEdit reads the index of the target
version, then walks the folders from the newest to the oldest to find each
file.

> **The version order must never be computed.** A numeric or alphabetical sort
> would put `radioss2612` before `radioss2017` and break the whole chain,
> without any error message. This order is an explicit list in `[versions]` of
> `rad_config.ini`.

**The engine file is not described.** The `.cfg` files only cover the starter.
The cards of `_0001.rad` (`/RUN`, `/PRINT`, `/ANIM`, `/MON`) are declared by
hand in `[cartes_moteur]` of the `.ini`: recognised and highlighted, but
without column layout. Adding a line to the `.ini` is enough to declare a new
one, without touching the code.

---

## 3. What RadEdit does

- **Highlighting.** A keyword missing from the catalogue is shown in red. This
  is probably the most useful feedback of the tool: a typo in a card name is
  seen at once, instead of waiting for the starter to run.
- **Column ruler.** Above the editor, the field limits of the current line and
  their names. The field under the cursor is highlighted, and the status bar
  gives its name, type and columns. The ruler stops at `colonnes_max` (100 by
  default), marked with a line.
- **Column grid.** A light vertical line every `grille_colonnes` columns (10 by
  default) in the text background, plus a marked line at `colonnes_max`.
  RADIOSS fields being 10 or 20 characters wide, each falls exactly on one or
  two intervals: you place a value without counting.
- **Faithful display.** What the editor shows matches the file, character by
  character. The `afficher_fins_de_ligne` and `afficher_espaces` options show
  invisible characters — useful when the starter rejects a deck for no visible
  reason.
- **Favourite cards.** `Ctrl+I`: a card saved with all its values is recalled
  in one click. In practice, a personal library of materials and properties. A
  favourite whose layout has changed since it was saved loads the keyword but
  **not** the values, and says why.
- **Contact library (0.17, first delivery).** Menu "Carte" (Card) →
  "Bibliothèque de contacts…" (Contact library). A RECIPE describes a group of
  cards that you insert often — for example three `/INTER/TYPE19`
  (projectile-target, projectile self-contact, target self-contact) and their
  surfaces. It declares roles ("projectile", "target"), parameters with unit
  and default value, one surface or node group per (role, keyword) pair, and
  for each field of each interface its source: empty, fixed value (integers
  only), parameter, identifier of a group, or title. The "Aperçu" (Preview) tab
  composes the recipe with FICTITIOUS parts and identifiers. Identifiers start
  from the bases in `rad_config.ini` ([contacts]): first free one strictly
  above.
- **Insert a contact (0.19).** Menu "Carte" → "Insérer un contact…" (Insert a
  contact, `Ctrl+Shift+K`). Choice of the recipe (an incomplete recipe is
  greyed out, with the reason in a tooltip), of the parts for each role among
  the deck's `/PART`, of the parameter values (pre-filled, converted into the
  units of `/BEGIN`) and of the identifiers (proposed free, editable).
  Everything that prevents insertion is shown at once above the preview: role
  without a part, **same part in two roles** (refused), identifier already used
  in the deck or duplicated, unreadable value, missing units. The block is
  placed at the cursor line, and `Ctrl+Z` removes it whole. Values typed never
  change the recipe. Two deliberate choices: insertion always creates its own
  surfaces (it does not reuse those of the deck), and it assumes the recipe is
  well designed (it does not look for a missing line). Scanning the deck takes
  0.06 s on a 110 MB file (2.6 s in 0.18).
- **Import and export of recipes (0.18).** "Importer…" (Import) and
  "Exporter…" (Export) buttons under the recipe list. The exchange file has
  exactly the format of `rad_contacts.json`, described in
  **`rad_contacts_format.en.md`**: a recipe can therefore be written by hand,
  or by another application from a deck, then imported. Export writes the
  checked recipes (unsaved edits included) and refuses to write over
  `rad_contacts.json`. On import, a name already taken becomes
  "nom (importé)" (name (imported)); replacing an existing recipe must be
  chosen explicitly, line by line. Imports go into the editor's list: you must
  **Save** to keep them. The imported file is never modified.
- **Preferences.** Menu "Affichage" (View). Written to `rad_config.ini` without
  destroying its comments; effective after restart.
- **Continuous analysis.** Analysis runs in a separate thread; typing stays
  smooth while it works and the result is applied as soon as it is ready.
  There is no longer a size beyond which RadEdit stops analysing.
- **Length check.** A line longer than `colonnes_max` is highlighted in pink
  beyond the limit. Measured on the OpenRADIOSS test decks: only one template
  out of 4010 exceeds 100 columns, and 3 lines out of 111,046. A longer line is
  almost always an error, and the starter reads it truncated without a word.
- **File outline.** Tree family → cards, filterable, with the number of lines
  of each card.
- **Folding.** A triangle in the margin folds a card; blocks longer than
  `repli_auto` lines (12 by default) are folded on opening. A fifty-thousand
  line `/NODE` then fits on one line and the structure of the model shows at a
  glance. `Ctrl+M` toggles the current card, and so does a double-click in the
  outline.
- **Editing and saving.** `Ctrl+S`. Writing is atomic and the previous state is
  kept in `<name>.rad.sauvegarde`.
- **Insertion of parameterised cards.** `Ctrl+I`: choice of the keyword, one
  input field per column labelled with the name read in the `.cfg`, preview of
  the exact text at its final columns, and header lines written the way
  HyperCrash does. **The card is placed at the cursor line** (0.14): with the
  cursor at column 0, it goes before the current line; elsewhere in the line,
  just after it. An existing line is never cut in two, which would shift the
  columns of both pieces.
- **Material library (0.10).** See the next section.

### Material library

Menu **"Carte"** (Card):

- **"Bibliothèque de matériaux…"** (Material library): create, duplicate,
  edit, delete materials. One tab per group of parameters; each field has a
  clear name, its unit, and its description in a tooltip. Curves are entered
  in a table of points, term series (0.21) in a table with one row per term.
  Nothing is written before **Save**.
- **"Insérer un matériau…"** (Insert a material, `Ctrl+Shift+I`): choice of
  the material, of the law (incomplete laws are greyed out, with what they
  lack), of a compatible additional viscosity (0.21), of a compatible failure
  criterion, and of its options. Preview of the exact text before insertion.

**Material type (0.13).** The type is chosen when a material is **created**.
It decides what is shown and what is offered:

| Type | Tabs shown | Laws offered on insertion |
|---|---|---|
| Elasto-plastic (metal) | General, Elasticity, Thermal, Filtering, Johnson-Cook, J-C test, Cowper-Symonds, LAW36, BIQUAD | LAW1, LAW2 (two forms), LAW44, LAW36 |
| Elastomer | General, LAW62, Elastomer, Viscosity (Prony) | LAW42 (Mooney-Rivlin, Neo-Hookean, Ogden), LAW92, LAW69, **LAW62** |
| Foam | General, LAW33, LAW35, LAW88, **LAW70**, LAW62, Viscosity (Prony) | LAW33 (two variants), LAW35, LAW88, **LAW70**, **LAW62** |
| Explosive (reactive material) | General, LAW97 | LAW97 (JWLB) |

Since 0.21, a law can belong to **several types** (`types` key of the rules
file): LAW62 is offered to foams and elastomers, and its tab is shown for both.

The **General** group (density, Poisson's ratio) is shared by all types: these
values are entered only once. Young's modulus, on the other hand, is read by no
hyperelastic law: it sits in a tab specific to elasto-plastic materials.

Changing the type of an existing material is possible, and **deletes
nothing**: values of the other types are hidden but kept in the file, and
going back to the previous type shows them again. RadEdit tells how many values
are affected before doing it. A material from a library older than 0.13 has no
type: everything is shown to it, and all laws are offered, until it is given a
type.

Adding a type needs no code change: declare it in `[types]` of the rules file,
then add it to the relevant groups and laws.

**Available laws (0.21):**

| Law | Card | Expected data |
|---|---|---|
| Elastic | LAW1 (ELAST) | E, nu |
| Johnson-Cook a/b/n | LAW2 (PLAS_JOHNS) | a, b, n, and strain-rate and temperature effects |
| Johnson-Cook from a test | LAW2, Iflag = 1 | yield stress, UTS, strain at UTS |
| Cowper-Symonds | LAW44 (COWPER) | A, B, n, C, P |
| Tabulated by strain rate | LAW36 (PLAS_TAB) | a bundle of curves, one per strain rate |
| Mooney-Rivlin | LAW42 (OGDEN) | C10, C01 |
| Neo-Hookean | LAW42 (OGDEN) | C10 |
| Ogden (3 pairs) | LAW42 (OGDEN) | mu_i, alpha_i |
| Arruda-Boyce | LAW92 | mu, D, lambda_m |
| Fitted to a test | LAW69 | a uniaxial test curve |
| Elasto-plastic foam | LAW33 (FOAM_PLAS) | E, A/B/C or a flow curve, P0, Phi |
| Foam, viscous skeleton | LAW33, Ka = 1 | same, plus E1, E2 and both viscosities (required), Et |
| Visco-elastic foam | LAW35 (FOAM_VISC) | E, nu, E1, E2, n, C1 to C3 or a pressure curve |
| Tabulated hyperelastic foam | LAW88 | a bundle of loading curves, optional unloading |
| **Tabulated foam (0.21)** | **LAW70 (FOAM_TAB)** | **E0, Emax, a bundle of loading curves, an optional bundle of unloading curves** |
| **Visco-hyperelastic (0.21)** | **LAW62 (VISC_HYP)** | **a series (mu_i, alpha_i, nu_i), an optional Maxwell series (gamma_i, tau_i)** |
| **Reactive explosive (schema 0.9)** | **LAW97 (JWLB)** | **density alone mandatory; P0, PSH, IBFRAC, D, PCJ, E0, Omega, C, A1 to A5, R1 to R5, AL1 to AL5, BL1 to BL5, RL1 to RL5 optional** |

Failure criterion: `/FAIL/BIQUAD`, as a general card or with **scaling by
element size** — the factor curve is then written as a `/FUNCT`, with a free
identifier, and referenced by `FCT_IDEL`. It also applies to LAW36.

**Additional viscosities (0.21).** A `/VISC` complements a law that has no
viscosity of its own. It carries the identifier of the `/MAT` and is written
right after it (order: `/MAT`, `/VISC`, `/FAIL`, then the `/FUNCT`). Terms are
entered **once per material**, in the "Viscosité (Prony)" tab; the choice none
/ PRONY / LPRONY is made on insertion.

| Viscosity | Card | Terms entered |
|---|---|---|
| Prony | `/VISC/PRONY` | G_i and tau_i; optional K_i and tau_ki; K_v |
| Prony as stiffness ratio, Form = 1 | `/VISC/LPRONY` | gamma_i, tau_i; the law's stiffness is the long-term stiffness |
| Prony as stiffness ratio, Form = 2 | `/VISC/LPRONY` | gamma_i, tau_i; the law's stiffness is the instantaneous stiffness |

- Compatible laws: LAW69, LAW70, LAW88, LAW92. **LAW42 and LAW62 never get
  one**: they have their own Prony terms, and an extra `/VISC` would double the
  viscosity.
- `/VISC/PRONY` expects beta_i = 1/tau_i. You enter **tau_i** (as for LAW62
  and LPRONY), and RadEdit writes the inverse, after conversion into the units
  of the deck. A zero tau is refused.
- `/VISC/PRONY` is only supported by terms (Itab = 0). Relaxation or DMA
  curves (Itab = 1 or 2) are not.
- `/VISC/LPRONY` can only be used with a total strain formulation
  (`Ismstr = 10` or `12` in `/PROP/SOLID`). Automatic Ismstr does not
  suit LAW70. RadEdit cannot check this from the
  library. The `.cfg` does not say which laws accept Form = 1: check the law's
  documentation before the first run.

**Series (0.21).** A series is a variable-length table: one row per term, one
column per quantity (the mu/alpha pairs of LAW62, the Prony terms). Its number
of terms (N, M) is computed, never entered. A column marked "(facultatif)"
(optional) may stay empty: its field is written blank, not zero. An empty
mandatory column is refused, by name. Pasting from a spreadsheet accepts a
block that only has the mandatory columns.

**Three ways to write a bundle or a series.** LAW36 and LAW62 store their
values in **lists of cells** (five per line); LAW70, LAW88 and the `/VISC`
write **a whole line per curve or per term**. The rules file covers both, and
the form comes from the `.cfg`.

**LAW70 (0.21).** Format taken from the `.cfg` (FORMAT radioss2019, the most
recent). Loading curves, then unloading curves, are numbered in sequence: for
the SIR-X nose, 7001 to 7005 then 7006. Scale factors (Fscale) are left
**blank**, as for LAW88: ordinates are already converted into the stress unit
of the deck. E0 is mandatory (it is not derived from the curves). The tension
curve (Itens = 1) is not supported. RadEdit writes the points as entered: the
sign convention expected by LAW70 should be checked in its documentation.

**LAW97 (schema 0.9).** Reactive explosive, "Explosif" type. Only the density
is mandatory (the starter requires `MAT_RHO > 0`); every other field is
optional. An empty `RHO_O` lets the starter use the initial density. The
`/MAT/LAW97` card has nine data lines: title, density, then
`P0`/`PSH`/`IBFRAC`, `D`/`PCJ`/`E0`/`Omega`/`C` and the five families `A`, `R`,
`AL`, `BL`, `RL`. `IBFRAC` is 0, 1 or 2. The `.cfg` sub-objects (`/HEAT`,
`/THERM_STRESS`, `/ALE_MAT`, `/EULER`, `/EOS`) are not written. No viscosity
or failure criterion is offered to LAW97. Verified by composition on the real
2025 and 2026 `.cfg` files; not yet tried in the starter.

**Foams (0.15).** LAW33 is offered as two models: without viscosity, and with
a viscous skeleton (Ka = 1). The line of viscous coefficients is only read by
the starter in the second case; two models avoid a conditional line that a
forgotten value would shift. LAW88 curves are **engineering** quantities,
unlike those of LAW36 which are true quantities; in compression, they are
negative.

**LAW36 and curve bundles (0.11).** A bundle is a family of curves, each
identified by a strain rate. Each curve becomes a `/FUNCT` with a free
identifier; RadEdit fills `NFUNC`, the list of identifiers and the list of
strain rates itself, converted into the units of the deck. Scale factors are
deliberately left **blank**: the starter then reads "one stress unit of the
deck", and since the ordinates have already been converted into that same
unit, the right factor is exactly 1.

**Numbering of `/FUNCT` (0.21).** The first function is proposed at **7001**
(`premier_id` of `[fonction]` in the rules file), or above the largest function
identifier of the deck if that is already larger. It stays editable on
insertion.

Curves are **true stress versus plastic strain**. RadEdit transforms nothing:
going from an engineering test to true quantities is a modelling choice, wrong
beyond necking.

**Elastomers.** Mooney-Rivlin and Neo-Hookean are written as Ogden, the only
form LAW42 knows: RadEdit applies mu_1 = 2.C10 with alpha_1 = 2, and
mu_2 = -2.C01 with alpha_2 = -2. Poisson's ratio sets the compressibility: the
closer it gets to 0.5, the smaller the explicit time step.

**Pasting from a spreadsheet (0.11).** Point tables accept a direct paste:
tab, semicolon or spaces as separators, and the **comma is always a decimal
separator**. A non-numeric first line is treated as a header. For a bundle,
three columns: strain rate, x, y; points with the same strain rate form one
curve, and curves are sorted by strain rate on save. The order of points
within a curve is kept as is, so that a wrong entry shows.

**Units.** Values are entered in readable units (GPa, kg/m3, 1/s…) and
**converted on insertion into the input units of the deck**, read from its
`/BEGIN` card following the exact rule of the starter (`unit_code.F`).

If `/BEGIN` is missing (included file) or declares no units, RadEdit proposes
the units declared by `unites_par_defaut` in `rad_config.ini` (shipped with
**Mg mm s**, the usual system for decks in millimetres, where the stress unit
is the MPa). The insertion dialog then says in red that these units are a
default to be checked. A readable `/BEGIN` **always** wins: opening a deck in
g-mm-ms writes it in g-mm-ms. Key left empty: no units proposed, and insertion
impossible until they are entered. Temperature is never converted (RADIOSS has
no temperature unit): it is given in kelvins.

**Two files**, for the same reason as `rad_config.ini` / `rad_favoris.json`:

| File | Content | Written by |
|---|---|---|
| `rad_materiaux_lois.toml` | rules: parameters, units, placement in card fields | by hand only |
| `rad_materiaux.json` | data: the values of each material, each with its unit | the library editor |

`rad_materiaux.json` moves to **format 4** (series) on the first save.
Formats 1 to 3 are still read as they are: a foam created before 0.21 opens
without error, its LAW70 and LAW62 tabs simply empty.

**Import and export of materials (0.22).** "Importer…" (Import) and
"Exporter…" (Export) buttons under the list of the library editor. The
exchange file has exactly the format of `rad_materiaux.json`, described with a
complete example in **`rad_materiaux_format.en.md`**: a material can be written
by hand or by a spreadsheet, then imported. Same rules as for contacts:

- export writes the checked materials (current sheet included, even unsaved)
  and refuses to write over `rad_materiaux.json`;
- on import, a name already taken becomes "nom (importé)" (name (imported));
  replacing an existing material is chosen explicitly, line by line;
- imports go into the editor's list: you must **Save** to keep them. The
  imported file is never modified;
- a value whose unit is unknown, or of another dimension, is removed and
  reported, never reinterpreted. Since 0.22, this rule also applies to series
  cells, on load as on import;
- a parameter or series unknown to the local schema is kept as is, and exported
  again.

Adding a scalar law is done in the `.toml`, **without touching the code**: its
parameters, a tab group, a `[modeles.x]` that says which parameter goes into
which field of the `.cfg`. RadEdit checks the consistency of the file at start
and says precisely what is wrong; an invalid schema disables the library
without preventing RadEdit from starting.

Widths and positions are **never** written in the schema: they come from the
`.cfg` files of the declared version. If a field to fill does not exist in that
version (IREG before radioss2026, for example), insertion is refused, naming
it.

**Shipped values**: density, Young's modulus and Poisson's ratio of eight
common materials (steels S235, S355, 42CrMo4, 304L; aluminium 6061-T6 and
7075-T6; Ti-6Al-4V; copper). These are **usual handbook values**, to be
confirmed against the material data sheet; no law or failure parameter is
provided, nor any elastomer: they depend on grade, condition and calibration.

When a card is not described, RadEdit **says so** and falls back to fixed-step
markers. It never invents field names: a wrong column marker would be worse
than no marker.

### Two deliberate refusals

**RadEdit never truncates a value.** An entry too long for its field makes the
insertion fail with a message naming the field. A Young's modulus of 1250000
truncated to 125000 in a six-character field would be accepted by the starter
without error and would give a wrong computation that runs to the end.

**RadEdit never reformats a value.** "1E30" stays "1E30" and ".29" stays
".29". Going through a floating-point number would turn them into "1e+30" and
"0.29": two changes nobody asked for.

---

## 4. Measured coverage

On the 166 test decks shipped with OpenRADIOSS (`qa-tests/miniqa`), targeting
`radioss2026`:

| | Keywords recognised | Data lines described |
|---|---|---|
| Starter (`_0000.rad`) | 99.6 % | 97.2 % |
| Engine (`_0001.rad`) | 100 % | 2 % (see §2) |

This corpus is the reference measure. It is varied and independent of the
habits of a particular user: measuring on one's own files would give a
flattering and unrepresentative figure. These decks are under the CC BY-NC 4.0
licence (non-commercial use).

```
python rad_rapport.py <folder> --detail
```

Run it again after any change to `rad_cartes.py` or `rad_deck.py`: this is
what detects a regression that unit tests would not see.

---

## 5. Tests

```
Lancer_tests.bat
```

**740 tests expected** (738 run, 2 skipped for lack of installation), of which
117 on the interface itself. Each test builds its own temporary tree; none
depends on an OpenRADIOSS installation or on the machine — except one, which
composes every law of the library (with BIQUAD and with each compatible
viscosity) with the REAL catalogue pointed to by `rad_config.ini` (and a second
one, 0.17, which composes the ballistic contact recipe on the same catalogue),
and which is skipped if the installation is missing. **Run it at least once on
the real machine**: it is the one that checks the names (`VISC_PRONY`,
`VISC_LPRONY`) under which the index files the two viscosities.

Interface tests also fail if an exception is raised in a Qt signal: PySide6
only prints it, and the test would pass otherwise.

**Only one test reads the library in the folder**, and it assumes nothing
about its content: the file belongs to the user, who puts their materials in
it, of any type and sometimes half entered. It only checks what would break
RadEdit — unreadable file, a name a card title cannot carry, a type or unit
the schema no longer knows. In 0.15, two tests demanded on the contrary that
every material have a Young's modulus and be elasto-plastic: adding a rubber
made the suite fail.

`pytest.ini` limits collection to the `test_rad_*.py` files of this folder;
without it, pytest would walk into the `python\` folder and the neighbouring
tools. **A new test file must be named `test_rad_<subject>.py`.**

The most important ones protect:

- that a file read then rewritten comes out **identical byte for byte**,
  including in CRLF, without a final newline, or containing bytes that cannot
  be decoded as UTF-8. The coverage report repeats this check on every file of
  a corpus, which no unit test can cover;
- that a value too long for its field is refused, never truncated;
- that a card composed by RadEdit is read back correctly by its own parser —
  this guarantees that both modules talk about the same columns;
- that `/PROP/TYPE1` is never described by `/INTER/TYPE1` — the alias `TYPE1`
  exists in both families, and a naive search silently returns one for the
  other;
- that the title template `%-100s` does not swallow a line of numbers;
- that the version chain is never sorted;
- that literal spaces in a template ("%20lg          %10d") are counted as
  empty columns — ignored before 0.10, they silently shifted 264 templates out
  of 4010, including `/INTER/TYPE2`;
- that the unit codes of `/BEGIN` are read as the starter reads them, and that
  the `/BEGIN` of a file always wins over default units;
- that changing the type of a material hides the values of other types without
  ever deleting them from the file;
- that the library picks the Johnson-Cook line and not the Zerilli one, both
  present in the same card;
- that LAW88 writes one line per loading curve, and its comment only once;
- that Mooney-Rivlin is indeed written as Ogden, and that the Arruda-Boyce
  compressibility parameter, the inverse of a pressure, is converted the right
  way;
- that the mu_6 to mu_10 lines of LAW42, absent before radioss2026, are written
  blank when they exist — leaving them out would shift the alpha line, which
  the starter reads by position;
- (0.21) that the LAW70 card of the SIR-X nose comes out exactly like the
  workbook, in Mg-mm-s and in kg-mm-ms, without a scale factor that would
  convert twice;
- (0.21) that the LAW62 lists are written in the order of the `.cfg` (mu,
  alpha, gamma, tau, nu), and that an empty nu_i stays blank;
- (0.21) that beta_i of `/VISC/PRONY` is indeed 1/tau_i in the units of the
  deck, and that no `/VISC` is offered to LAW42 or LAW62;
- (schema 0.9) that LAW97 comes out on nine lines, with density alone when
  nothing else is entered, that `RHO_O` stays blank when empty, that a zero or
  negative density is refused, and that neither viscosity nor failure is
  offered to it;
- that an incomplete configuration makes start-up fail with a message, rather
  than working halfway.

---

## 6. What RadEdit does not do yet

- No search, no replace. Undo is Qt's.
- A card inserted in the middle of a block (inside a `/NODE`, for example) cuts
  the block in two: the following lines become the data lines of the inserted
  card. RadEdit does not prevent it — the insertion point belongs to the user —
  but `Ctrl+Z` removes the whole block at once.
- A `/FUNCT` card of a deck is described by the wrong catalogue entry
  (`/DAMP/FUNCT`, which has the same alias): the column ruler is wrong there.
  The material library is not affected (it searches by family). Fix to be
  decided: it touches the search in `rad_deck`.
- Same family of defect, found in 0.17: `/SURF/PART/EXT/101` and
  `/SURF/PART/ALL/101` are described by `/SURF/PART` (`SETS/surf.cfg`) instead
  of their own description. On part-list lines, the ruler probably shows wrong
  labels. The contact library is not affected (it searches the full alias
  `SURF_PART_EXT` first).
- Contact library: insertion does not reuse a surface already in the deck, even
  if it holds exactly the same parts (planned later); parts are detected by
  their identifier and title only (`/PART` is not described by the radioss2026
  catalogue); ten part identifiers per surface line, from the default width of
  the `.cfg` files, to be confirmed on a deck.
- Contact library: an unchecked interface line is **not written at all**, it
  is not replaced by a blank line. Since RADIOSS reads an `/INTER` by position,
  unchecking a mandatory line shifts the following ones. The editor does not
  know which lines are conditional (the variants of the `.cfg` files are not
  interpreted): it is up to the recipe author to remove only conditional
  lines. See `rad_contacts_format.en.md`, section 4.
- Library, import: units of curve and bundle axes are only checked on
  insertion (refusal with a name), not when the imported file is read.
- Library: no tension curve for LAW70 (Itens = 1); no `/VISC/PRONY` by
  relaxation or DMA curves (Itab = 1 or 2); no `M_FLAG = 99` for BIQUAD; no
  optional LAW36 curves (`fct_IDp`, `Fct_IDE`); for LAW88, neither damping
  (SGL, SW, ST, G, SIGF) nor damage (KFAIL, GAM1, GAM2), whose lines are
  written blank; no capture of a deck `/MAT` card into the library. The Ogden
  terms of LAW42 stay as three fixed pairs (they were not moved to a series).
  LAW97 does not write its sub-objects (`/HEAT`, `/THERM_STRESS`, `/ALE_MAT`,
  `/EULER`, `/EOS`).
- Physical bounds are not checked (nu < 0.5, Emax ≥ E0, gamma ≥ 0…): the usual
  ranges are in the tooltips, and the starter checks them itself.
- `mu_max` of LAW62: the `.cfg` declares it with dimension "eddyviscosity";
  RadEdit treats it as a viscosity (stress × time), like the documentation.
  Check before filling it (empty, it is 1e30).
- The `.cfg` files only describe `/FUNCT` for recent target versions: targeting
  radioss2017 or radioss2018 in `rad_config.ini` makes any curve insertion
  impossible, with an explicit refusal. No effect here, since the target
  version is radioss2026.
- The "Élastomère" (Elastomer) tab is long: sixteen fields and a curve, to
  scroll. The three models it covers (Mooney-Rivlin and Ogden, Arruda-Boyce,
  LAW69 fitting) follow each other without separation. The schema is
  validated against the radioss2026 `.cfg` files; for an older version, a final
  line not written by the library (e.g. `fct_IDp` of LAW44 in 2020) is left to
  the starter's judgement.
- No consistency check between cards: a `/PART` pointing to a missing `/PROP`
  is not reported, an `/INCLUDE` is not followed. This is the next piece of
  work, and it needs a model of the whole deck, not just a line-by-line
  analysis.
- Analysis is synchronous: on a mesh of several hundred thousand lines,
  opening freezes the window. The `seuil_analyse` threshold of the `.ini`
  limits the damage by disabling analysis — and therefore folding — beyond it.
- After a text change, current folds are dropped: cards may have moved, and
  keeping a shifted fold would hide the wrong lines.
- OPENING stays synchronous: about one second for 145,000 lines, plus one
  second to load the catalogue at start. This is deliberate — automatic folding
  depends on the analysis and must be in place before display. Later
  re-analyses run in the background.
- The pyside6-scintilla binding is young. One defect is already known: its
  methods taking bytes fail, which forces the use of strings (see §7).

---

## 7. Editing component and encoding

RadEdit uses **Scintilla**, the engine of Notepad++, through
`pyside6-scintilla`. Versions 0.1 to 0.4 used `QPlainTextEdit` and could never
hold a real deck: `QTextDocument` creates one object per line, and folding a
block invalidated the layout of sixty-five thousand of them. Measurements on
the same 145,299-line file:

| | QPlainTextEdit | Scintilla |
|---|---|---|
| Full opening | 15 s | **1.2 s** |
| Fold a 90,000-line block | 30 s freeze | **0.03 s** |
| Fold everything | unusable | 0.004 s |

**Delicate point, read before touching the editor.** The binding only accepts
Python strings, which it encodes as UTF-8: all its methods taking bytes fail
because of a shiboken defect. The string stays correct thanks to
`setCodePage(65001)`, which makes columns count in characters — one character
of our latin-1 text being one byte of the file, hence one column for RADIOSS.

`setCodePage(0)` would be wrong and would shift every column after an accented
character. A test checks it (`test_colonne_compte_les_caracteres_pas_les_octets`).

---

## 8. Picking up development

Each module starts with a "CONTEXTE POUR REPRISE DU CODE" header (context for
picking up the code) giving its role, its place and its numbered invariants:

| Module | Role | Invariants |
|---|---|---|
| `rad_config.py` (in `SimulHub\radcoeur\` since SimulHub's lot 6b) | reads `rad_config.ini`, resolves paths | N1–N6 |
| `rad_cartes.py` | reads the `.cfg` files, builds the catalogue | C1–C11 (C6 revised in 0.3, C10 added in 0.4, C11 in 0.5) |
| `rad_deck.py` | analyses a text, touches no file | D1–D6 |
| `rad_fichier.py` | **only module that reads and writes `.rad` files** | F1–F5 |
| `rad_insertion.py` | builds the text of a card, insertion point | S1–S7 (S7 revised in 0.3) |
| `rad_unites.py` | starter unit codes, reading `/BEGIN`, conversion | U1–U5 |
| `rad_materiaux.py` | schema, library (**only one to write `rad_materiaux.json`** and material exports), composition, import and export | M1–M11 (M1 rewritten and M11 added in 0.6 of the module) |
| `rad_contacts.py` | contact recipes (**only one to write `rad_contacts.json`**), deck scan, identifiers, composition | K1–K11 (K1 rewritten in 0.18, K9 revised and K11 added in 0.19) |
| `rad_favoris.py` | reads and writes `rad_favoris.json` | V1–V5 |
| `rad_reglages.py` | **only module that writes `rad_config.ini`** | R1–R6 |
| `rad_gui.py` | Scintilla interface, no language logic | G1–G19 (G19 added in 0.18 of the module) |
| `rad_gui_contacts.py` | contact recipe editor, import and export, insertion assistant | E1–E12 |
| `rad_rapport.py` | coverage measurement and F1 check | P1–P3 |
| `rad_racine.py` | (0.25) makes the `radcoeur` package importable with an ordinary Python | Q1–Q2 |

Since 0.25, `rad_cartes`, `rad_deck`, `rad_fichier`, `rad_insertion`, `rad_unites`,
`rad_materiaux` and `rad_contacts` live in `SimulHub\radcoeur\` (package rules:
`radcoeur/__init__.py`, RC1–RC4). They keep their invariants, plus M12 and K12
(libraries kept in this folder). `rad_installation.py` is removed.

These invariants are the rules of the game: a request that contradicts one must
be discussed before it is coded.

A few of them govern everything else:

- **D1 / F1** — the editor never reformats, and an unmodified file comes out
  identical byte for byte.
- **F6** — before each save, the bytes about to go to disk are read back and
  compared with the displayed text. If they differ, writing is refused. Added
  after a line-ending bug corrupted a real deck without anything showing on
  screen.
- **D2 / G5** — no approximate description. A card that is not understood gets
  no help, and the interface says so.
- **S1** — no silent truncation. Refusing is better than shortening.

A design point to know before touching `rad_fichier.py`: `.rad` files are read
and written in **latin-1**, not UTF-8. RADIOSS counts its columns in bytes; in
UTF-8, an accented character takes two bytes for a single Python character and
would shift every computed position. In latin-1, one byte is one character,
decoding cannot fail and the round trip is exact. This choice cannot be changed
without reviewing the whole column computation.
