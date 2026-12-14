@echo off

REM ============================================================
REM OpenRadioss ANIM -> VTKHDF
REM Simple Python launcher
REM ============================================================

REM Charger la configuration
if not exist "%~dp0config.bat" (
    echo [ERROR] config.bat not found.
    exit /b 10
)

call "%~dp0config.bat"

REM Vérifier Python
if not exist "%PYTHON%" (
    echo [ERROR] Python executable not found:
    echo %PYTHON%
    exit /b 11
)

REM Lancer le programme Python en transmettant tous les arguments
"%PYTHON%" "%~dp0AnimToVTKHDF.py" %*

REM Transmettre le code retour Python
exit /b %ERRORLEVEL%
