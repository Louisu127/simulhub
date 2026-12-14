@echo off
rem ===========================================================================
rem SimulHub - lancement de l'interface
rem version = 1.1
rem ---------------------------------------------------------------------------
rem Utilise pythonw.exe et non python.exe : pythonw ne cree pas de fenetre de
rem console noire derriere l'interface. Contrepartie : les messages d'erreur
rem imprimes sur la sortie standard sont perdus, c'est pourquoi hub_gui.py
rem affiche une boite de dialogue quand la configuration est invalide.
rem
rem 1.1 (2026-10-27) : Python embeddable officiel dans SimulHub\python\ (avant :
rem WinPython dans SimulHub\WPy64-313130\python\).
rem
rem CONTROLE DU PYTHON EMBEDDABLE. Son fichier python3XX._pth le met en mode
rem isole : sans une ligne ".." dans ce fichier, hub_gui.py ne trouverait pas
rem hub_core.py, et pythonw.exe echouerait SANS AUCUN MESSAGE. Sans la ligne
rem "import site", aucun paquet installe (PySide6) ne serait visible. On le
rem verifie donc avant de lancer.
rem ===========================================================================

set "DOSSIER=%~dp0"
set "CHEMIN_PYTHONW=%DOSSIER%python\pythonw.exe"

if not exist "%CHEMIN_PYTHONW%" (
    echo Python portable introuvable :
    echo   %CHEMIN_PYTHONW%
    echo Attendu : le Python embeddable officiel decompresse dans SimulHub\python\.
    pause
    exit /b 1
)

if exist "%DOSSIER%python\python*._pth" (
    findstr /l /x /c:".." "%DOSSIER%python\python*._pth" >nul 2>&1 || goto pth_non_pret
    findstr /l /x /c:"import site" "%DOSSIER%python\python*._pth" >nul 2>&1 || goto pth_non_pret
)

rem cd sur le dossier du projet : hub_gui doit trouver hub_config.ini a cote
rem de lui (les imports, eux, passent par la ligne ".." du ._pth).
cd /d "%DOSSIER%"
start "" "%CHEMIN_PYTHONW%" hub_gui.py
exit /b 0

:pth_non_pret
echo.
echo ERREUR : le Python embeddable de SimulHub n'est pas encore prepare.
echo   Le fichier python3XX._pth de "%DOSSIER%python\" doit contenir une ligne
echo   ".." et une ligne "import site", et pip doit etre installe, avant
echo   d'installer les dependances de SimulHub.
pause
exit /b 1
