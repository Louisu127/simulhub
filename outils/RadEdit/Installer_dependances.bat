@echo off
rem =============================================================================
rem RadEdit - installation des dependances
rem version = 0.7
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Prepare le Python embeddable officiel place dans RadEdit\python\, puis y
rem installe les paquets dont RadEdit a besoin. Les paquets vont dans son
rem Lib\site-packages : ils voyagent avec le dossier, comme le reste de l'outil.
rem
rem ETAPES, DANS CET ORDRE (chacune arrete le script si elle echoue) :
rem   1. rad_installation.py pth : corrige python3XX._pth (ligne ".." pour que
rem      les modules de RadEdit soient importables, "import site" pour
rem      site-packages). Sans effet sur un WinPython ou un Python classique.
rem   2. rad_installation.py pip : installe pip s'il manque (le Python
rem      embeddable n'en a pas). Utilise get-pip.py pose dans ce dossier s'il y
rem      est, sinon le telecharge depuis bootstrap.pypa.io.
rem      Ces deux etapes sont deux processus distincts : le ._pth n'est lu
rem      qu'au demarrage de Python.
rem   3. pip installe les paquets, EN UNE SEULE COMMANDE pour que pip respecte
rem      toutes les versions figees a la fois.
rem
rem PySide6 6.11      interface graphique. VERSION FIGEE (0.20) : pyside6-
rem                   scintilla 5.6.3.7 est compile pour PySide6 6.11 ; avec
rem                   6.12, son import echoue et RadEdit ne demarre plus.
rem                   PySide6_Essentials, PySide6_Addons et shiboken6 sont
rem                   figes a la meme version, sinon pip les met a jour seuls.
rem pyside6-scintilla composant d'edition Scintilla, le moteur de Notepad++.
rem                   Licence MIT. Figee aussi : une version plus recente peut
rem                   demander un autre PySide6. Changer les deux ENSEMBLE.
rem pytest            execution des tests.
rem pygments          dependance obligatoire de pytest depuis la version 9.
rem
rem Les imports sont verifies SEPAREMENT en fin de script : un import groupe
rem masquerait lequel a echoue.
rem =============================================================================

setlocal enabledelayedexpansion

set "RADEDIT=%~dp0"
if "%RADEDIT:~-1%"=="\" set "RADEDIT=%RADEDIT:~0,-1%"
for %%I in ("%RADEDIT%\..") do set "OUTILS=%%~fI"
for %%I in ("%RADEDIT%\..\..") do set "SIMULHUB=%%~fI"

rem `python_console` et non `python` : pythonw.exe n'affiche aucune sortie, et
rem on veut voir ce que pip raconte. `sans_controle` : c'est ce script qui
rem prepare le Python embeddable, il ne peut pas exiger qu'il le soit deja.
call "%RADEDIT%\_trouver_python.bat" python_console sans_controle
if errorlevel 1 ( pause & exit /b 1 )

echo Interpreteur : "!PYTHON!"
echo.
echo === 1. Preparation du Python embeddable ===
"!PYTHON!" "%RADEDIT%\rad_installation.py" pth
if errorlevel 1 ( pause & exit /b 1 )
echo.
echo === 2. pip ===
"!PYTHON!" "%RADEDIT%\rad_installation.py" pip
if errorlevel 1 ( pause & exit /b 1 )
"!PYTHON!" -m pip install --upgrade pip --no-warn-script-location

echo.
echo === 3. Installation des dependances ===
"!PYTHON!" -m pip install --no-warn-script-location ^
    "PySide6==6.11.*" "PySide6_Essentials==6.11.*" "PySide6_Addons==6.11.*" ^
    "shiboken6==6.11.*" "pyside6-scintilla==5.6.3.7" pytest pygments
if errorlevel 1 echo ECHEC de pip : voir les messages ci-dessus.

echo.
echo === Verification, un import a la fois ===
"!PYTHON!" -c "import PySide6; print('PySide6           OK', PySide6.__version__)"
if errorlevel 1 echo ECHEC : PySide6
"!PYTHON!" -c "import pyside6_scintilla; print('pyside6-scintilla OK')"
if errorlevel 1 echo ECHEC : pyside6-scintilla ^(compile pour PySide6 6.11^)
"!PYTHON!" -c "import pytest; print('pytest            OK', pytest.__version__)"
if errorlevel 1 echo ECHEC : pytest
"!PYTHON!" -c "import pygments; print('pygments          OK', pygments.__version__)"
if errorlevel 1 echo ECHEC : pygments
"!PYTHON!" -c "import rad_cartes; print('modules RadEdit   OK')"
if errorlevel 1 echo ECHEC : modules de RadEdit introuvables ^(ligne ".." du ._pth^)

echo.
echo Termine.
pause
endlocal
