@echo off
rem =============================================================================
rem SimulHub - lancement des tests
rem version = 1.0 (2026-11-18)
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Lance pytest sur les test_hub_*.py de ce dossier (voir pytest.ini). Les
rem tests de RadEdit ont leur propre Lancer_tests.bat dans outils\RadEdit\ :
rem ils tournent avec un AUTRE interpreteur, ou pyside6-scintilla est installe.
rem
rem Reecrit le 2026-11-18 : le zip de la version 5.4 ne contenait pas ce
rem fichier pour SimulHub.
rem
rem python.exe et non pythonw.exe : on veut lire le compte rendu.
rem Les arguments sont transmis a pytest (ex. : Lancer_tests.bat -k courbes).
rem =============================================================================

setlocal
set "DOSSIER=%~dp0"
set "PYTHON=%DOSSIER%WPy64-313130\python\python.exe"

if not exist "%PYTHON%" (
    echo Python portable introuvable :
    echo   %PYTHON%
    echo Corrigez la variable PYTHON dans ce fichier .bat.
    pause
    exit /b 1
)

rem cd sur le dossier : pytest.ini et les modules hub_*.py y sont.
cd /d "%DOSSIER%"
"%PYTHON%" -m pytest %*
rem Code de retour lu tout de suite : une commande intermediaire pourrait le
rem modifier.
set "CODE=%ERRORLEVEL%"
echo.
if not "%CODE%"=="0" (echo Des tests ont echoue : voir ci-dessus.) else (echo Tous les tests sont passes.)
pause
endlocal
