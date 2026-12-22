@echo off
rem =============================================================================
rem RadEdit - localisation de l'interpreteur Python
rem version = 0.9 (2026-12-22 : nom standard du manifeste) ; 0.8 (2026-12-18, chantier R : le Python de SimulHub)
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Sous-programme appele par Lancer_RadEdit.bat et Lancer_tests.bat. Il ne
rem s'execute pas seul.
rem
rem Definit la variable PYTHON avec le chemin de l'interpreteur a utiliser.
rem
rem   %1 = `python` (pythonw.exe, sans console, pour lancer l'application) ou
rem        `python_console` (python.exe, avec console, pour les tests).
rem
rem DEPUIS LA 0.8 (CHANTIER R, choix de Louis du 2026-12-18) : RadEdit ne peut
rem plus tourner hors de SimulHub (son coeur est dans SimulHub\radcoeur\), il
rem n'a donc plus son propre Python. On prend celui de SimulHub, trouve par
rem SimulHub\_trouver_python.bat (python\ puis WPy64-*\python\). Les cles
rem python et python_console de rad_config.ini ne sont plus lues.
rem
rem CONTROLE : pyside6-scintilla doit etre installe dans ce Python (il est dans
rem requirements.txt depuis la 1.2). Sans lui, pythonw.exe echouerait
rem SANS AUCUN MESSAGE : on le verifie donc ici, et on le dit.
rem
rem AUCUN CHEMIN ABSOLU N'EST ECRIT ICI.
rem =============================================================================

set "PYTHON="
set "CLE_CHERCHEE=%~1"
if "%CLE_CHERCHEE%"=="" set "CLE_CHERCHEE=python"

call "%~dp0..\..\_trouver_python.bat"
if errorlevel 1 exit /b 1

if /i "%CLE_CHERCHEE%"=="python" (
    set "PYTHON=%PYTHON_DOSSIER%\pythonw.exe"
) else (
    set "PYTHON=%PYTHON_DOSSIER%\python.exe"
)

"%PYTHON_DOSSIER%\python.exe" -c "import pyside6_scintilla" >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERREUR : pyside6-scintilla n'est pas installe dans le Python de SimulHub :
    echo   "%PYTHON_DOSSIER%"
    echo   Lancer Installer_dependances.bat, a la racine de SimulHub.
    exit /b 1
)
exit /b 0
