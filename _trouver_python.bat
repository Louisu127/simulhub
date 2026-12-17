@echo off
rem =============================================================================
rem SimulHub - localisation de l'interpreteur Python
rem version = 1.0 (2026-12-17)
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Sous-programme appele par Lancer_SimulHub.bat, Installer_dependances.bat et
rem Lancer_tests.bat. Il ne s'execute pas seul.
rem
rem Definit la variable PYTHON_DOSSIER (dossier qui contient python.exe et
rem pythonw.exe), cherche dans cet ordre, a cote de ce fichier :
rem   1. python\            Python embeddable pose par l'installeur setup.exe
rem                         (depuis SimulHub 7.5) ;
rem   2. WPy64-*\python\    WinPython (installation a la main, avant la 7.5) ;
rem                         le premier trouve, dans l'ordre alphabetique.
rem Rend le code 1, apres un message, si aucun n'est trouve.
rem
rem Avant la 7.5, chaque .bat ecrivait en dur WPy64-313130 : une mise a jour
rem de WinPython obligeait a corriger trois fichiers.
rem =============================================================================

set "PYTHON_DOSSIER="
if exist "%~dp0python\python.exe" (
    set "PYTHON_DOSSIER=%~dp0python"
    exit /b 0
)
for /d %%D in ("%~dp0WPy64-*") do (
    if not defined PYTHON_DOSSIER if exist "%%~fD\python\python.exe" set "PYTHON_DOSSIER=%%~fD\python"
)
if defined PYTHON_DOSSIER exit /b 0

echo Aucun Python trouve a cote de SimulHub :
echo   %~dp0python\python.exe          (installe par setup.exe)
echo   %~dp0WPy64-*\python\python.exe  (WinPython)
echo Installez SimulHub avec setup.exe, ou placez WinPython dans ce dossier.
exit /b 1
