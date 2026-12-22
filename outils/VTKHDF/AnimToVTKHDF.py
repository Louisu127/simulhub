#!/usr/bin/env python3

"""
OpenRadioss ANIM -> VTKHDF wrapper.

Usage:
    AnimToVTKHDF.bat <ANIM_DIR> <OUTPUT_DIR> <OUTPUT_FILE> [options]

Example:
    AnimToVTKHDF.bat "D:\\Calc\\Run01" "D:\\Results" "Run01.vtkhdf"

With nostatic:
    AnimToVTKHDF.bat "D:\\Calc\\Run01" "D:\\Results" "Run01.vtkhdf" -n

The actual conversion is performed by:
    python -m animtovtkhdf

VERSION 1.3 (2026-12-22 : jamais de reussite sans fichier complet. La conversion
ecrit dans <sortie>.partiel, controle par controler_sortie, puis renomme : un
echec ne laisse pas de .vtkhdf illisible et garde celui d'avant. Prix : pendant
une reconversion, l'ancien et le nouveau fichier occupent le disque ensemble) ;
1.2 (2026-12-22 : nom standard du manifeste) ; 1.1 (2026-12-17, SimulHub) : le convertisseur est lu dans la copie
livree a cote de ce fichier (openradioss-to-vtkhdf/src), sans « pip install ».
Avant, il fallait lancer install.bat dans chaque Python : le Python
embeddable pose par le setup.exe de SimulHub ne l'avait pas (code 20).
Ses dependances (numpy, h5py) sont dans requirements.txt.
Le chemin est ajoute par la commande elle-meme (-c ... runpy), et non par
PYTHONPATH : le Python embeddable ignore PYTHONPATH (fichier ._pth).
Si le dossier livre manque, on retombe sur un animtovtkhdf installe par pip.
"""

__version__ = "1.3"


import os
import re
import subprocess
import sys
from pathlib import Path


# ============================================================
# Return codes
# ============================================================

SUCCESS = 0

ERR_ARGUMENTS = 1
ERR_ANIM_DIR = 2
ERR_OUTPUT_DIR = 3
ERR_NO_ANIM = 4
ERR_INVALID_OUTPUT = 5
ERR_INVALID_ANIM_SEQUENCE = 6

ERR_PYTHON = 11
ERR_CONVERTER_NOT_INSTALLED = 20
ERR_CONVERSION = 30


# ============================================================
# Converter location (VERSION 1.1)
# ============================================================

# Copie livree du convertisseur de Kitware : modules a plat dans src/
# (animtovtkhdf.py importe « animreader », « vtkhdfwriter »... en absolu).
SOURCES_CONVERTISSEUR = Path(__file__).resolve().parent / "openradioss-to-vtkhdf" / "src"


def commande_python(module_principal: bool) -> list[str]:
    """Debut de la commande qui importe (ou lance) animtovtkhdf.

    Le dossier livre est mis en tete de sys.path par la commande elle-meme,
    seul moyen qui marche aussi dans le Python embeddable (PYTHONPATH y est
    ignore). Sans dossier livre : animtovtkhdf installe par pip, comme avant.

    Args:
        module_principal : True pour lancer la conversion (« python -m »),
            False pour verifier seulement que l'import passe.
    """
    if not SOURCES_CONVERTISSEUR.is_dir():
        if module_principal:
            return [sys.executable, "-m", "animtovtkhdf"]
        return [sys.executable, "-c", "import animtovtkhdf"]
    # repr() : chemin Windows avec antislashs, ecrit tel quel dans le code.
    prefixe = f"import sys; sys.path.insert(0, {str(SOURCES_CONVERTISSEUR)!r}); "
    if module_principal:
        # alter_sys=True : sys.argv[0] devient le module, comme avec -m ;
        # les arguments qui suivent la commande sont gardes.
        code = prefixe + ("import runpy; runpy.run_module('animtovtkhdf', "
                          "run_name='__main__', alter_sys=True)")
    else:
        code = prefixe + "import animtovtkhdf"
    return [sys.executable, "-c", code]


# ============================================================
# ANIM filename detection
# ============================================================

# OpenRadioss animation files normally end with:
#
#     A001
#     A002
#     A003
#     ...
#
# We deliberately accept any filename ending with A + 3 digits.
#
# Examples:
#
#     Run01A001
#     Run01A002
#     crashA001
#     modelA025
#
ANIM_PATTERN = re.compile(r"^(.*)A(\d{3})$", re.IGNORECASE)


# ============================================================
# Display helpers
# ============================================================

def error(message: str, code: int) -> int:
    """Display an error and return the associated code."""
    print()
    print("=" * 70)
    print(f"[ERROR] {message}")
    print(f"Return code: {code}")
    print("=" * 70)
    print()
    return code


def info(message: str):
    """Display an informational message."""
    print(f"[INFO] {message}")


def ok(message: str):
    """Display a success message."""
    print(f"[OK] {message}")


# ============================================================
# ANIM detection
# ============================================================

def find_anim_files(directory: Path):
    """
    Find OpenRadioss ANIM files.

    Files must have a name ending with Axxx, where xxx is a
    three-digit animation number.

    The files are sorted numerically according to xxx.
    """

    anim_files = []

    for path in directory.iterdir():

        if not path.is_file():
            continue

        match = ANIM_PATTERN.match(path.name)

        if not match:
            continue

        prefix = match.group(1)
        number = int(match.group(2))

        anim_files.append(
            {
                "path": path,
                "prefix": prefix,
                "number": number,
            }
        )

    # Nothing found
    if not anim_files:
        return []

    # --------------------------------------------------------
    # Check that all files belong to the same series.
    # --------------------------------------------------------

    prefixes = {item["prefix"] for item in anim_files}

    if len(prefixes) > 1:
        raise ValueError(
            "Several different ANIM series were found: "
            + ", ".join(sorted(prefixes))
        )

    # --------------------------------------------------------
    # Sort numerically.
    #
    # This guarantees:
    #
    # A001
    # A002
    # A003
    # ...
    # A009
    # A010
    #
    # rather than alphabetical sorting.
    # --------------------------------------------------------

    anim_files.sort(key=lambda item: item["number"])

    # --------------------------------------------------------
    # Check duplicate animation numbers.
    # --------------------------------------------------------

    numbers = [item["number"] for item in anim_files]

    if len(numbers) != len(set(numbers)):
        raise ValueError("Duplicate ANIM numbers were detected.")

    return [item["path"] for item in anim_files]


# ============================================================
# Output check (VERSION 1.3)
# ============================================================

def controler_sortie(chemin: Path, nombre_pas: int) -> str:
    """Dit ce qui manque dans un .vtkhdf fraichement ecrit ("" s'il est complet).

    Le convertisseur n'ecrit l'assemblage qu'au dernier pas de temps : son
    absence signale une conversion interrompue. Seule la structure est
    controlee, pas les valeurs des champs.

    Args:
        chemin : fichier a controler.
        nombre_pas : nombre d'animations converties.
    """
    # Import tardif : h5py peut manquer, et le code 20 doit alors sortir avant.
    import h5py

    try:
        with h5py.File(chemin, "r") as fichier:
            racine = fichier.get("VTKHDF")
            if racine is None:
                return "the file is empty (no VTKHDF group)"
            if not len(racine.get("Assembly", ())):
                return "the conversion stopped before the last time step (no part in the assembly)"
            for nom in racine["Assembly"]:
                bloc = racine[nom]
                if "Points" not in bloc:
                    return f"part {nom} has no points"
                # Un seul pas de temps : le convertisseur n'ecrit pas « Steps ».
                pas = len(bloc["NumberOfPoints"])
                if pas != nombre_pas:
                    return f"part {nom} has {pas} time step(s) instead of {nombre_pas}"
    except (OSError, KeyError) as exc:
        return f"unreadable file ({exc})"
    return ""


# ============================================================
# Command line parsing
# ============================================================

def parse_arguments(argv):
    """
    Parse wrapper arguments.

    Required:
        argv[0] = ANIM directory
        argv[1] = output directory
        argv[2] = output filename

    Optional:
        -n
        --nostatic
        -q
        --quiet

    Options may be placed at the end of the command.
    """

    if len(argv) < 3:
        raise ValueError("Three arguments are required.")

    anim_dir = Path(argv[0])
    output_dir = Path(argv[1])
    output_file = argv[2]

    options = argv[3:]

    # --------------------------------------------------------
    # Currently supported converter options
    # --------------------------------------------------------

    nostatic = False
    quiet = False

    for option in options:

        if option in ("-n", "--nostatic"):
            nostatic = True

        elif option in ("-q", "--quiet"):
            quiet = True

        elif option in ("-h", "--help"):
            print_help()
            sys.exit(SUCCESS)

        else:
            raise ValueError(
                f"Unknown option: {option}"
            )

    return anim_dir, output_dir, output_file, nostatic, quiet


# ============================================================
# Help
# ============================================================

def print_help():
    print(
        """
OpenRadioss ANIM -> VTKHDF converter wrapper

Usage:

    AnimToVTKHDF.bat <ANIM_DIR> <OUTPUT_DIR> <OUTPUT_FILE> [options]

Arguments:

    ANIM_DIR
        Directory containing the OpenRadioss ANIM files.

    OUTPUT_DIR
        Directory where the VTKHDF file will be written.

    OUTPUT_FILE
        Name of the resulting .vtkhdf file.

Options:

    -n
    --nostatic
        Do not write cells as static.

    -q
    --quiet
        Do not display conversion details.

    -h
    --help
        Display this help.

Examples:

    AnimToVTKHDF.bat ^
        "D:\\Calculations\\Run01" ^
        "D:\\Results" ^
        "Run01.vtkhdf"

    AnimToVTKHDF.bat ^
        "D:\\Calculations\\Run01" ^
        "D:\\Results" ^
        "Run01.vtkhdf" ^
        -n

    AnimToVTKHDF.bat ^
        "D:\\Calculations\\Run01" ^
        "D:\\Results" ^
        "Run01.vtkhdf" ^
        -n -q
"""
    )


# ============================================================
# Main
# ============================================================

def main(argv):

    print()
    print("=" * 70)
    print("       OpenRadioss ANIM -> VTKHDF")
    print("=" * 70)
    print()

    # --------------------------------------------------------
    # Arguments
    # --------------------------------------------------------

    try:
        (
            anim_dir,
            output_dir,
            output_filename,
            nostatic,
            quiet,
        ) = parse_arguments(argv)

    except ValueError as exc:
        return error(str(exc), ERR_ARGUMENTS)

    # --------------------------------------------------------
    # ANIM directory
    # --------------------------------------------------------

    if not anim_dir.exists():
        return error(
            f"ANIM directory does not exist:\n{anim_dir}",
            ERR_ANIM_DIR,
        )

    if not anim_dir.is_dir():
        return error(
            f"ANIM path is not a directory:\n{anim_dir}",
            ERR_ANIM_DIR,
        )

    # --------------------------------------------------------
    # Output directory
    # --------------------------------------------------------

    if not output_dir.exists():
        return error(
            f"Output directory does not exist:\n{output_dir}",
            ERR_OUTPUT_DIR,
        )

    if not output_dir.is_dir():
        return error(
            f"Output path is not a directory:\n{output_dir}",
            ERR_OUTPUT_DIR,
        )

    # --------------------------------------------------------
    # Output filename
    # --------------------------------------------------------

    if not output_filename.lower().endswith(".vtkhdf"):
        return error(
            "Output filename must have the .vtkhdf extension.",
            ERR_INVALID_OUTPUT,
        )

    output_path = output_dir / output_filename

    # --------------------------------------------------------
    # Detect ANIM files
    # --------------------------------------------------------

    info(f"Searching ANIM files in:\n       {anim_dir}")

    try:
        anim_files = find_anim_files(anim_dir)

    except ValueError as exc:
        return error(
            str(exc),
            ERR_INVALID_ANIM_SEQUENCE,
        )

    if not anim_files:
        return error(
            "No ANIM files were found.\n"
            "Expected filenames ending with Axxx, "
            "for example A001, A002, A003...",
            ERR_NO_ANIM,
        )

    print()

    ok(f"{len(anim_files)} ANIM file(s) detected.")

    print()

    for path in anim_files:
        print(f"       {path.name}")

    print()

    # --------------------------------------------------------
    # Check converter installation
    # --------------------------------------------------------

    info("Checking animtovtkhdf installation...")

    check = subprocess.run(
        commande_python(module_principal=False),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    if check.returncode != 0:
        return error(
            "The Python module 'animtovtkhdf' is not installed.",
            ERR_CONVERTER_NOT_INSTALLED,
        )

    ok("animtovtkhdf is available.")

    print()

    # --------------------------------------------------------
    # Build converter command
    # --------------------------------------------------------

    command = commande_python(module_principal=True)

    if nostatic:
        command.append("-n")

    if quiet:
        command.append("-q")

    # Add ANIM files
    command.extend(str(path) for path in anim_files)

    # Fichier provisoire : le nom final n'apparait qu'apres controle. Son
    # extension n'est pas .vtkhdf, SimulHub ne le prend donc pas pour un resultat.
    partial_path = output_dir / (output_filename + ".partiel")
    command.append(str(partial_path))

    # --------------------------------------------------------
    # Display operation
    # --------------------------------------------------------

    info("Output file:")
    print(f"       {output_path}")
    print()

    if nostatic:
        info("Option -n / --nostatic enabled.")

    if quiet:
        info("Option -q / --quiet enabled.")

    print()

    info("Starting conversion...")
    print()

    # --------------------------------------------------------
    # Execute converter
    # --------------------------------------------------------

    try:

        result = subprocess.run(command)

    except OSError as exc:

        partial_path.unlink(missing_ok=True)
        return error(
            f"Unable to execute the converter:\n{exc}",
            ERR_CONVERSION,
        )

    # --------------------------------------------------------
    # Check converter return code
    # --------------------------------------------------------

    if result.returncode != 0:

        print()

        partial_path.unlink(missing_ok=True)
        return error(
            "animtovtkhdf reported an error (see the message above).\n"
            f"Converter return code: {result.returncode}",
            ERR_CONVERSION,
        )

    # --------------------------------------------------------
    # Check resulting file
    # --------------------------------------------------------

    if not partial_path.exists():

        return error(
            "The converter returned success, "
            "but the VTKHDF output file was not found:\n"
            f"{partial_path}",
            ERR_CONVERSION,
        )

    defaut = controler_sortie(partial_path, len(anim_files))
    if defaut:
        partial_path.unlink(missing_ok=True)
        return error(
            "The converter returned success, "
            f"but the VTKHDF file is incomplete:\n{defaut}",
            ERR_CONVERSION,
        )

    try:
        os.replace(partial_path, output_path)
    except OSError as exc:
        # Windows : l'ancien .vtkhdf est encore ouvert (Vue 3D, ParaView). Le
        # nouveau est complet : on le garde au lieu de refaire la conversion.
        return error(
            f"Unable to replace the VTKHDF file, is it still open?\n{exc}\n"
            f"The converted file is kept here:\n{partial_path}",
            ERR_CONVERSION,
        )

    # --------------------------------------------------------
    # Success
    # --------------------------------------------------------

    print()
    print("=" * 70)
    print("[OK] Conversion completed successfully.")
    print("=" * 70)
    print()
    print(f"ANIM files : {len(anim_files)}")
    print(f"Output     : {output_path}")
    print()

    return SUCCESS


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))