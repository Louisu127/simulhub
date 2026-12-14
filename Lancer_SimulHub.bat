@echo off
rem ===========================================================================
rem SimulHub - lancement de l'interface
rem version = 1.1 (2026-12-14) - 1.1 : lance le module bureau.hub_gui (paquets)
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

rem cd sur la racine de SimulHub, puis lancement par -m : Python ajoute alors
rem le dossier courant a son chemin, et bureau\hub_gui.py trouve les paquets
rem coeur\ et bureau\ ("from coeur import hub_core"). hub_config.ini reste
rem a la racine. Lancer bureau\hub_gui.py directement ne marche PAS.
cd /d "%DOSSIER%"

start "" "%CHEMIN_PYTHONW%" -m bureau.hub_gui
