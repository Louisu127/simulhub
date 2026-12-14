@echo off
rem =============================================================================
rem RadEdit - lanceur
rem version = 0.7
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Lance RadEdit avec le Python embarque dans le dossier RadEdit (Python
rem embeddable officiel dans python\ depuis la 0.20, WinPython avant). La
rem localisation de l'interpreteur est faite par _trouver_python.bat, commun
rem aux trois lanceurs : ne pas dupliquer cette logique ici.
rem
rem Un fichier .rad peut etre passe en argument : il est ouvert au demarrage.
rem C'est ainsi que SimulHub appelle RadEdit.
rem =============================================================================

setlocal enabledelayedexpansion

rem %~dp0 = dossier de ce .bat, avec l'antislash final qu'on retire.
set "RADEDIT=%~dp0"
if "%RADEDIT:~-1%"=="\" set "RADEDIT=%RADEDIT:~0,-1%"
rem Les deux niveaux au-dessus, pour les variables {outils} et {simulhub}.
for %%I in ("%RADEDIT%\..") do set "OUTILS=%%~fI"
for %%I in ("%RADEDIT%\..\..") do set "SIMULHUB=%%~fI"

call "%RADEDIT%\_trouver_python.bat" python
if errorlevel 1 ( pause & exit /b 1 )

rem %* transmet le fichier .rad eventuellement passe en argument.
start "" "!PYTHON!" "%RADEDIT%\rad_gui.py" %*
endlocal
