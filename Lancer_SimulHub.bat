@echo off
rem ===========================================================================
rem SimulHub - lancement de l'interface
rem ---------------------------------------------------------------------------
rem Utilise pythonw.exe et non python.exe : pythonw ne cree pas de fenetre de
rem console noire derriere l'interface. Contrepartie : les messages d'erreur
rem imprimes sur la sortie standard sont perdus, c'est pourquoi hub_gui.py
rem affiche une boite de dialogue quand la configuration est invalide.
rem
rem Dossier WinPython attendu : WPy64-313130 (interpreteur dans python\).
rem Si vous mettez a jour WinPython, c'est la seule ligne a corriger.
rem ===========================================================================

set DOSSIER=%~dp0
set CHEMIN_PYTHONW=%DOSSIER%WPy64-313130\python\pythonw.exe

if not exist "%CHEMIN_PYTHONW%" (
    echo Python portable introuvable :
    echo   %CHEMIN_PYTHONW%
    echo Corrigez la variable CHEMIN_PYTHONW dans ce fichier .bat.
    pause
    exit /b 1
)

rem cd sur le dossier du projet : hub_gui doit pouvoir importer hub_core et
rem trouver hub_config.ini a cote de lui.
cd /d "%DOSSIER%"

start "" "%CHEMIN_PYTHONW%" hub_gui.py
