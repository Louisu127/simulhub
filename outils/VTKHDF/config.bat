@echo off
REM ============================================================
REM OpenRadioss -> VTKHDF
REM Configuration
REM ============================================================
REM ------------------------------------------------------------
REM CHEMIN VERS PYTHON.EXE DE WINPYTHON
REM Derive de la position de ce fichier (%~dp0), donc portable :
REM la lettre de lecteur suit le disque, plus rien en absolu.
REM Seul le nom du dossier WinPython reste ecrit en dur ; a
REM corriger ici uniquement si vous changez de version WinPython.
REM ------------------------------------------------------------
set "PYTHON=%~dp0..\..\WPy64-313130\python\python.exe"
REM ------------------------------------------------------------
REM NE PAS MODIFIER CI-DESSOUS
REM ------------------------------------------------------------
set "INSTALL_DIR=%~dp0openradioss-to-vtkhdf"