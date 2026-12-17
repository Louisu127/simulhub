@echo off
REM ============================================================
REM OpenRadioss -> VTKHDF
REM Configuration
REM version = 1.1 (2026-12-17 : Python trouve par _trouver_python.bat
REM de SimulHub, Python embeddable du setup.exe compris)
REM ============================================================
REM ------------------------------------------------------------
REM CHEMIN VERS PYTHON.EXE
REM Avant la 1.1, le dossier WPy64-313130 etait ecrit ici en dur :
REM une installation par setup.exe (Python embeddable dans
REM SimulHub\python\) tombait sur le code 11.
REM On reutilise _trouver_python.bat, a la racine de SimulHub (deux
REM niveaux au-dessus de ce fichier) : il cherche python\, puis
REM WPy64-*\python\. Une seule regle pour tous les lanceurs.
REM Si rien n'est trouve, PYTHON garde un chemin qui n'existe pas :
REM AnimToVTKHDF.bat le signale alors (code 11).
REM ------------------------------------------------------------
set "PYTHON=%~dp0..\..\python\python.exe"
if exist "%~dp0..\..\_trouver_python.bat" (
    call "%~dp0..\..\_trouver_python.bat" >nul
)
if defined PYTHON_DOSSIER set "PYTHON=%PYTHON_DOSSIER%\python.exe"
REM ------------------------------------------------------------
REM NE PAS MODIFIER CI-DESSOUS
REM ------------------------------------------------------------
set "INSTALL_DIR=%~dp0openradioss-to-vtkhdf"
