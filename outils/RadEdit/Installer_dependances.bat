@echo off
rem =============================================================================
rem RadEdit - installation des dependances
rem version = 0.9 (2026-12-22 : nom standard du manifeste) ; 0.8 (2026-12-18, chantier R)
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Depuis le chantier R (choix de Louis du 2026-12-18), RadEdit tourne sur le
rem Python de SimulHub : ses paquets (PySide6, pyside6-scintilla, pytest) sont
rem dans requirements.txt, a la racine. Ce fichier ne fait plus que
rem lancer Installer_dependances.bat de SimulHub, pour qu'un ancien reflexe
rem (double-clic ici) marche encore.
rem
rem Jusqu'a la 0.7, il preparait un Python embeddable propre a RadEdit
rem (outils\RadEdit\python, avec rad_installation.py, retire). Ce dossier
rem n'est plus utilise : il peut etre supprime a la main.
rem =============================================================================

call "%~dp0..\..\Installer_dependances.bat"
