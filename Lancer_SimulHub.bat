@echo off
rem ===========================================================================
rem SimulHub - lancement de l'interface
rem version = 1.2 (2026-12-17) - 1.2 : Python trouve par _trouver_python.bat
rem (python\ de setup.exe, sinon WinPython) ; 1.1 : module bureau.hub_gui
rem ---------------------------------------------------------------------------
rem Utilise pythonw.exe et non python.exe : pythonw ne cree pas de fenetre de
rem console noire derriere l'interface. Contrepartie : les messages d'erreur
rem imprimes sur la sortie standard sont perdus, c'est pourquoi hub_gui.py
rem affiche une boite de dialogue quand la configuration est invalide.
rem
rem Interpreteur : voir _trouver_python.bat (python\ pose par setup.exe,
rem sinon WPy64-*\python\).
rem ===========================================================================

set DOSSIER=%~dp0
call "%DOSSIER%_trouver_python.bat"
if errorlevel 1 ( pause & exit /b 1 )
set "CHEMIN_PYTHONW=%PYTHON_DOSSIER%\pythonw.exe"

rem cd sur la racine de SimulHub, puis lancement par -m : Python ajoute alors
rem le dossier courant a son chemin, et bureau\hub_gui.py trouve les paquets
rem coeur\ et bureau\ ("from coeur import hub_core"). hub_config.ini reste
rem a la racine. Lancer bureau\hub_gui.py directement ne marche PAS.
cd /d "%DOSSIER%"

start "" "%CHEMIN_PYTHONW%" -m bureau.hub_gui
