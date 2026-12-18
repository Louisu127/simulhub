@echo off
rem =============================================================================
rem RadEdit - execution des tests
rem version = 0.8 (2026-12-18, chantier R : Python de SimulHub)
rem =============================================================================
rem Lance pytest sur les fichiers test_rad_*.py de ce dossier, avec le Python
rem de SimulHub. Voir _trouver_python.bat pour la localisation de
rem l'interpreteur. conftest.py rend le paquet radcoeur trouvable.
rem =============================================================================

setlocal enabledelayedexpansion

set "RADEDIT=%~dp0"
if "%RADEDIT:~-1%"=="\" set "RADEDIT=%RADEDIT:~0,-1%"
for %%I in ("%RADEDIT%\..") do set "OUTILS=%%~fI"
for %%I in ("%RADEDIT%\..\..") do set "SIMULHUB=%%~fI"

call "%RADEDIT%\_trouver_python.bat" python_console
if errorlevel 1 ( pause & exit /b 1 )

cd /d "%RADEDIT%"
rem Les tests de rad_gui creent de vraies fenetres. En mode "offscreen", Qt les
rem construit sans rien afficher : les tests passent sans faire clignoter des
rem fenetres a l'ecran, et fonctionneraient aussi sur une machine sans affichage.
set "QT_QPA_PLATFORM=offscreen"
"!PYTHON!" -m pytest
pause
endlocal
