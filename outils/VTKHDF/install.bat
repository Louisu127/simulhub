@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM ============================================================
REM OpenRadioss -> VTKHDF
REM INSTALLATION AUTOMATIQUE + LOG
REM ============================================================

title OpenRadioss - AnimToVTKHDF installation

REM ------------------------------------------------------------
REM CHEMINS
REM ------------------------------------------------------------

set "ROOT_DIR=%~dp0"
set "LOG_FILE=%ROOT_DIR%install.out"
set "TEMP_DIR=%TEMP%\openradioss-to-vtkhdf-install"
set "ZIP_FILE=%TEMP_DIR%\repository.zip"

REM Depot d'installation
set "INSTALL_DIR=%ROOT_DIR%openradioss-to-vtkhdf"

REM API GitLab
set "DOWNLOAD_URL=https://gitlab.kitware.com/api/v4/projects/keu-public%%2Fopenradioss-to-vtkhdf/repository/archive.zip"

REM ------------------------------------------------------------
REM LOG
REM ------------------------------------------------------------

(
    echo ============================================================
    echo OpenRadioss -> VTKHDF
    echo LOG D'INSTALLATION
    echo ============================================================
    echo.
    echo Date  : %date%
    echo Heure : %time%
    echo.
    echo ROOT_DIR    : %ROOT_DIR%
    echo INSTALL_DIR : %INSTALL_DIR%
    echo PYTHON      : %PYTHON%
    echo.
) > "%LOG_FILE%"

echo.
echo ============================================================
echo   OpenRadioss -> VTKHDF
echo   Installation automatique
echo ============================================================
echo.
echo Log :
echo %LOG_FILE%
echo.

REM ------------------------------------------------------------
REM 1 - CONFIGURATION
REM ------------------------------------------------------------

echo [1/8] Chargement de config.bat...

if not exist "%ROOT_DIR%config.bat" (
    echo [ERROR] config.bat introuvable.
    >> "%LOG_FILE%" echo [ERROR] config.bat introuvable.
    goto ERROR_10
)

call "%ROOT_DIR%config.bat" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Erreur dans config.bat.
    >> "%LOG_FILE%" echo [ERROR] Erreur dans config.bat.
    goto ERROR_10
)

if not defined PYTHON (
    echo [ERROR] PYTHON n'est pas defini dans config.bat.
    >> "%LOG_FILE%" echo [ERROR] PYTHON non defini.
    goto ERROR_11
)

echo [OK] Configuration chargee.
echo       Python : %PYTHON%
echo.

>> "%LOG_FILE%" echo [INFO] PYTHON=%PYTHON%
>> "%LOG_FILE%" echo [INFO] INSTALL_DIR=%INSTALL_DIR%

REM ------------------------------------------------------------
REM 2 - PYTHON
REM ------------------------------------------------------------

echo [2/8] Verification de Python...

if not exist "%PYTHON%" (
    echo [ERROR] Python.exe introuvable :
    echo         %PYTHON%
    >> "%LOG_FILE%" echo [ERROR] Python.exe introuvable : %PYTHON%
    goto ERROR_12
)

"%PYTHON%" --version >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Impossible d'executer Python.
    >> "%LOG_FILE%" echo [ERROR] Python inutilisable.
    goto ERROR_12
)

for /f "tokens=*" %%V in ('"%PYTHON%" --version 2^>^&1') do (
    echo       %%V
    >> "%LOG_FILE%" echo [INFO] %%V
)

"%PYTHON%" -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Python 3.10 ou plus recent est necessaire.
    >> "%LOG_FILE%" echo [ERROR] Version Python incompatible.
    goto ERROR_13
)

echo [OK] Python compatible.

REM ------------------------------------------------------------
REM 3 - PIP
REM ------------------------------------------------------------

echo.
echo [3/8] Verification de pip...

"%PYTHON%" -m pip --version >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] pip n'est pas disponible.
    >> "%LOG_FILE%" echo [ERROR] pip indisponible.
    goto ERROR_14
)

echo [OK] pip disponible.

REM ------------------------------------------------------------
REM 4 - PREPARATION
REM ------------------------------------------------------------

echo.
echo [4/8] Preparation des repertoires...

if exist "%TEMP_DIR%" (
    rmdir /s /q "%TEMP_DIR%" >> "%LOG_FILE%" 2>&1
)

mkdir "%TEMP_DIR%" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Impossible de creer le repertoire temporaire.
    >> "%LOG_FILE%" echo [ERROR] Creation TEMP impossible.
    goto ERROR_20
)

echo [OK] Repertoire temporaire :
echo      %TEMP_DIR%

REM ------------------------------------------------------------
REM 5 - TELECHARGEMENT
REM ------------------------------------------------------------

echo.
echo [5/8] Telechargement du depot Kitware...
echo.

>> "%LOG_FILE%" echo.
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo TELECHARGEMENT
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo URL : %DOWNLOAD_URL%

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
    "$ProgressPreference='SilentlyContinue';" ^
    "$url='%DOWNLOAD_URL%';" ^
    "$out='%ZIP_FILE%';" ^
    "Write-Host ('URL = ' + $url);" ^
    "try {" ^
    "    $headers=@{'User-Agent'='Mozilla/5.0'};" ^
    "    Invoke-WebRequest -Uri $url -Headers $headers -OutFile $out -ErrorAction Stop;" ^
    "    if(-not (Test-Path $out)){throw 'Le fichier ZIP n''a pas ete cree.'};" ^
    "    $size=(Get-Item $out).Length;" ^
    "    Write-Host ('Taille = ' + $size + ' octets');" ^
    "    if($size -lt 1000){throw 'Archive anormalement petite.'};" ^
    "    exit 0" ^
    "} catch {" ^
    "    Write-Host ('ERREUR = ' + $_.Exception.Message);" ^
    "    exit 1" ^
    "}" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Le telechargement a echoue.
    >> "%LOG_FILE%" echo [ERROR] Telechargement echoue.
    goto ERROR_21
)

echo [OK] Depot telecharge.

REM ------------------------------------------------------------
REM EXTRACTION
REM ------------------------------------------------------------

echo.
echo [INFO] Extraction du depot...

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
    "try {" ^
    "    Expand-Archive -LiteralPath '%ZIP_FILE%' -DestinationPath '%TEMP_DIR%\extract' -Force;" ^
    "    exit 0" ^
    "} catch {" ^
    "    Write-Host $_.Exception.Message;" ^
    "    exit 1" ^
    "}" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Extraction impossible.
    >> "%LOG_FILE%" echo [ERROR] Extraction echouee.
    goto ERROR_22
)

REM ------------------------------------------------------------
REM RECHERCHE DE PYPROJECT.TOML
REM ------------------------------------------------------------

set "SOURCE_DIR="

for /f "delims=" %%D in ('powershell.exe -NoProfile -Command ^
    "$f=Get-ChildItem -Path '%TEMP_DIR%\extract' -Filter 'pyproject.toml' -Recurse -File | Select-Object -First 1; if($f){$f.Directory.FullName}"') do (
    set "SOURCE_DIR=%%D"
)

if not defined SOURCE_DIR (
    echo [ERROR] pyproject.toml introuvable apres extraction.
    >> "%LOG_FILE%" echo [ERROR] pyproject.toml introuvable.
    goto ERROR_23
)

echo [OK] Depot extrait :
echo      !SOURCE_DIR!

>> "%LOG_FILE%" echo [INFO] SOURCE_DIR=!SOURCE_DIR!

REM ------------------------------------------------------------
REM 6 - COPIE DU DEPOT VERS LE DOSSIER RACINE
REM ------------------------------------------------------------

echo.
echo [6/8] Installation du depot dans le dossier racine...
echo.

echo Source :
echo   %SOURCE_DIR%
echo.
echo Destination :
echo   %INSTALL_DIR%
echo.

>> "%LOG_FILE%" echo.
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo COPIE DU DEPOT
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo SOURCE      : %SOURCE_DIR%
>> "%LOG_FILE%" echo DESTINATION : %INSTALL_DIR%

REM Supprimer ancienne installation
if exist "%INSTALL_DIR%" (
    echo [INFO] Suppression de l'ancienne installation...
    rmdir /s /q "%INSTALL_DIR%" >> "%LOG_FILE%" 2>&1

    if exist "%INSTALL_DIR%" (
        echo [ERROR] Impossible de supprimer l'ancienne installation.
        >> "%LOG_FILE%" echo [ERROR] Suppression ancienne installation impossible.
        goto ERROR_24
    )
)

REM Copier le depot
echo [INFO] Copie en cours...

robocopy "%SOURCE_DIR%" "%INSTALL_DIR%" /E /NFL /NDL /NJH /NJS /NP >> "%LOG_FILE%" 2>&1

REM Robocopy retourne 0 a 7 pour une operation reussie
if errorlevel 8 (
    echo [ERROR] Erreur pendant la copie.
    >> "%LOG_FILE%" echo [ERROR] Robocopy retourne un code >= 8.
    goto ERROR_25
)

if not exist "%INSTALL_DIR%\pyproject.toml" (
    echo [ERROR] pyproject.toml absent du dossier d'installation.
    >> "%LOG_FILE%" echo [ERROR] pyproject.toml absent apres copie.
    goto ERROR_26
)

echo [OK] Depot copie dans :
echo      %INSTALL_DIR%

>> "%LOG_FILE%" echo [OK] Depot installe dans %INSTALL_DIR%

REM ------------------------------------------------------------
REM 7 - INSTALLATION PYTHON
REM ------------------------------------------------------------

echo.
echo [7/8] Installation du package Python...
echo.
echo Cette etape peut prendre quelques minutes.
echo.

>> "%LOG_FILE%" echo.
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo PIP INSTALL
>> "%LOG_FILE%" echo ============================================================

"%PYTHON%" -m pip install "%INSTALL_DIR%" >> "%LOG_FILE%" 2>&1

if not errorlevel 1 (
    echo [OK] Installation Python reussie.
    >> "%LOG_FILE%" echo [OK] pip install reussi.
    goto VERIFY
)

REM ------------------------------------------------------------
REM NUMPY 1.26.4
REM ------------------------------------------------------------

echo.
echo [WARNING] L'installation standard a echoue.
echo [INFO] Verification de numpy==1.26.4...

>> "%LOG_FILE%" echo [WARNING] Installation standard echouee.

"%PYTHON%" -c "from pathlib import Path; import re; p=Path(r'%INSTALL_DIR%\pyproject.toml'); s=p.read_text(encoding='utf-8'); print('FOUND' if re.search(r'(?m)^[ \t]*[\"'']numpy==1\.26\.4[\"''],?[ \t]*$',s) else 'NOT_FOUND')" > "%TEMP_DIR%\numpy_check.txt" 2>> "%LOG_FILE%"

set /p NUMPY_CHECK=<"%TEMP_DIR%\numpy_check.txt"

if /I not "%NUMPY_CHECK%"=="FOUND" (
    echo [ERROR] Installation pip echouee.
    echo [ERROR] numpy==1.26.4 n'est pas la cause detectee.
    >> "%LOG_FILE%" echo [ERROR] numpy==1.26.4 non detecte.
    goto ERROR_30
)

echo [INFO] numpy==1.26.4 detecte.
echo [INFO] Suppression de cette dependance...

copy /y "%INSTALL_DIR%\pyproject.toml" "%INSTALL_DIR%\pyproject.toml.bak" >> "%LOG_FILE%" 2>&1

"%PYTHON%" -c "from pathlib import Path; import re; p=Path(r'%INSTALL_DIR%\pyproject.toml'); s=p.read_text(encoding='utf-8'); s=re.sub(r'(?m)^[ \t]*[\"'']numpy==1\.26\.4[\"''],?[ \t]*\r?\n','',s); p.write_text(s,encoding='utf-8')" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Impossible de modifier pyproject.toml.
    goto ERROR_31
)

echo [INFO] Nouvelle tentative pip...

"%PYTHON%" -m pip install "%INSTALL_DIR%" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Installation Python echouee.
    goto ERROR_30
)

echo [OK] Installation Python reussie.

REM ------------------------------------------------------------
REM 8 - VERIFICATION
REM ------------------------------------------------------------

:VERIFY

echo.
echo [8/8] Verification de l'installation...
echo.

echo [INFO] Test import animtovtkhdf...

"%PYTHON%" -c "import animtovtkhdf; print('IMPORT_OK')" >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] Impossible d'importer animtovtkhdf.
    >> "%LOG_FILE%" echo [ERROR] Import impossible.
    goto ERROR_32
)

echo [OK] Import reussi.

echo.
echo [INFO] Test de la ligne de commande...

"%PYTHON%" -m animtovtkhdf --help >> "%LOG_FILE%" 2>&1

if errorlevel 1 (
    echo [ERROR] La commande animtovtkhdf ne fonctionne pas.
    >> "%LOG_FILE%" echo [ERROR] CLI invalide.
    goto ERROR_33
)

echo [OK] Ligne de commande fonctionnelle.

REM ------------------------------------------------------------
REM NETTOYAGE
REM ------------------------------------------------------------

echo.
echo [INFO] Nettoyage des fichiers temporaires...

rmdir /s /q "%TEMP_DIR%" >> "%LOG_FILE%" 2>&1

>> "%LOG_FILE%" echo.
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo INSTALLATION TERMINEE AVEC SUCCES
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo INSTALL_DIR=%INSTALL_DIR%
>> "%LOG_FILE%" echo Code retour : 0

echo.
echo ============================================================
echo   INSTALLATION TERMINEE AVEC SUCCES
echo ============================================================
echo.
echo Installation :
echo   %INSTALL_DIR%
echo.
echo Log :
echo   %LOG_FILE%
echo.
echo Code retour : 0
echo.

pause
exit /b 0


REM ============================================================
REM ERREURS
REM ============================================================

:ERROR_10
call :SHOW_ERROR 10 "CONFIGURATION"
exit /b 10

:ERROR_11
call :SHOW_ERROR 11 "PYTHON NON DEFINI"
exit /b 11

:ERROR_12
call :SHOW_ERROR 12 "PYTHON INTROUVABLE OU INUTILISABLE"
exit /b 12

:ERROR_13
call :SHOW_ERROR 13 "VERSION PYTHON INCOMPATIBLE"
exit /b 13

:ERROR_14
call :SHOW_ERROR 14 "PIP INTROUVABLE"
exit /b 14

:ERROR_20
call :SHOW_ERROR 20 "REPERTOIRE TEMPORAIRE"
exit /b 20

:ERROR_21
call :SHOW_ERROR 21 "TELECHARGEMENT GITLAB"
exit /b 21

:ERROR_22
call :SHOW_ERROR 22 "EXTRACTION ZIP"
exit /b 22

:ERROR_23
call :SHOW_ERROR 23 "DEPOT INVALIDE"
exit /b 23

:ERROR_24
call :SHOW_ERROR 24 "SUPPRESSION ANCIEN DEPOT"
exit /b 24

:ERROR_25
call :SHOW_ERROR 25 "COPIE DU DEPOT"
exit /b 25

:ERROR_26
call :SHOW_ERROR 26 "DEPOT INCOMPLET"
exit /b 26

:ERROR_30
call :SHOW_ERROR 30 "INSTALLATION PIP"
exit /b 30

:ERROR_31
call :SHOW_ERROR 31 "MODIFICATION PYPROJECT"
exit /b 31

:ERROR_32
call :SHOW_ERROR 32 "IMPORT ANIMTOVTKHDF"
exit /b 32

:ERROR_33
call :SHOW_ERROR 33 "LIGNE DE COMMANDE"
exit /b 33


REM ============================================================
REM AFFICHAGE ERREUR
REM ============================================================

:SHOW_ERROR

echo.
echo ============================================================
echo   ERREUR %~1 - %~2
echo ============================================================
echo.
echo L'installation a ete interrompue.
echo.
echo Log :
echo   %LOG_FILE%
echo.
echo Code retour : %~1
echo.

>> "%LOG_FILE%" echo.
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo ERREUR %~1 - %~2
>> "%LOG_FILE%" echo ============================================================
>> "%LOG_FILE%" echo Code retour : %~1

pause
exit /b %~1