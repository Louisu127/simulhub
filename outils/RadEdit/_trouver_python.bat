@echo off
rem =============================================================================
rem RadEdit - localisation de l'interpreteur Python
rem version = 0.7
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Sous-programme appele par les autres .bat. Il ne s'execute pas seul.
rem
rem Definit la variable PYTHON avec le chemin de l'interpreteur a utiliser.
rem
rem   %1 = nom de la cle a lire dans rad_config.ini : `python` (sans console,
rem        pour lancer l'application) ou `python_console` (avec console, pour
rem        les tests et le rapport).
rem   %2 = `sans_controle` pour sauter le controle du Python embeddable (seul
rem        Installer_dependances.bat le demande : c'est lui qui le prepare).
rem
rem DEUX SOURCES, DANS CET ORDRE :
rem   1. la cle de la section [chemins] de rad_config.ini, si elle est
rem      renseignee ET que le fichier existe ;
rem   2. sinon, une recherche automatique dans le dossier de RadEdit :
rem      python\ d'abord (Python embeddable officiel, depuis la 0.20), puis les
rem      anciens dossiers WinPython (WPy64-*\python\, WinPython*\python\).
rem
rem CONTROLE DU PYTHON EMBEDDABLE (0.20)
rem   Un Python embeddable porte un fichier python3XX._pth. Tant que
rem   Installer_dependances.bat ne l'a pas corrige (lignes ".." et
rem   "import site", voir rad_installation.py), RadEdit ne peut pas demarrer :
rem   ses modules sont invisibles, et pythonw.exe echouerait SANS AUCUN MESSAGE.
rem   On le verifie donc ici, et on le dit.
rem
rem AUCUN CHEMIN ABSOLU N'EST ECRIT ICI.
rem =============================================================================

set "PYTHON="
set "CLE_CHERCHEE=%~1"
if "%CLE_CHERCHEE%"=="" set "CLE_CHERCHEE=python"

rem --- 1. lecture de rad_config.ini -------------------------------------------
if exist "%RADEDIT%\rad_config.ini" (
    for /f "usebackq tokens=1,* delims==" %%A in ("%RADEDIT%\rad_config.ini") do (
        set "CLE=%%A"
        set "CLE=!CLE: =!"
        if /i "!CLE!"=="%CLE_CHERCHEE%" if not defined PYTHON (
            set "VAL=%%B"
            for /f "tokens=* delims= " %%C in ("!VAL!") do set "PYTHON=%%C"
        )
    )
)

rem Substitution des variables de chemin.
if defined PYTHON (
    set "PYTHON=!PYTHON:{radedit}=%RADEDIT%!"
    set "PYTHON=!PYTHON:{outils}=%OUTILS%!"
    set "PYTHON=!PYTHON:{simulhub}=%SIMULHUB%!"
    if not exist "!PYTHON!" (
        echo   La cle `%CLE_CHERCHEE%` de rad_config.ini designe un fichier absent :
        echo     "!PYTHON!"
        echo   Recherche automatique d'un Python dans le dossier de RadEdit...
        set "PYTHON="
    )
)

rem --- 2. recherche automatique ------------------------------------------------
rem Deux executables selon la cle demandee : pythonw.exe n'ouvre pas de console.
if /i "%CLE_CHERCHEE%"=="python" ( set "EXE=pythonw.exe" ) else ( set "EXE=python.exe" )

if not defined PYTHON (
    if exist "%RADEDIT%\python\%EXE%" set "PYTHON=%RADEDIT%\python\%EXE%"
)
if not defined PYTHON (
    for /d %%D in ("%RADEDIT%\WPy64-*") do (
        if exist "%%D\python\%EXE%" if not defined PYTHON set "PYTHON=%%D\python\%EXE%"
    )
)
if not defined PYTHON (
    for /d %%D in ("%RADEDIT%\WinPython*") do (
        if exist "%%D\python\%EXE%" if not defined PYTHON set "PYTHON=%%D\python\%EXE%"
    )
)

if not defined PYTHON (
    echo.
    echo ERREUR : aucun interpreteur Python trouve.
    echo   Attendu : le Python embeddable officiel dans le dossier de RadEdit,
    echo     "%RADEDIT%\python\%EXE%"
    echo   ou la cle `%CLE_CHERCHEE%` renseignee dans rad_config.ini, section [chemins].
    exit /b 1
)

rem --- 3. controle du Python embeddable ---------------------------------------
if /i "%~2"=="sans_controle" exit /b 0
for %%F in ("!PYTHON!") do set "DOSSIER_PY=%%~dpF"
if not exist "!DOSSIER_PY!python*._pth" exit /b 0
set "PTH_PRET=oui"
findstr /l /x /c:".." "!DOSSIER_PY!python*._pth" >nul 2>&1 || set "PTH_PRET=non"
findstr /l /x /c:"import site" "!DOSSIER_PY!python*._pth" >nul 2>&1 || set "PTH_PRET=non"
if "!PTH_PRET!"=="non" (
    echo.
    echo ERREUR : le Python embeddable de RadEdit n'est pas encore prepare.
    echo   "!DOSSIER_PY!"
    echo   Lancer d'abord Installer_dependances.bat : il corrige le fichier
    echo   python3XX._pth, installe pip, puis PySide6 et les autres paquets.
    exit /b 1
)
exit /b 0
