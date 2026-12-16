@echo off
rem =============================================================================
rem SimulHub - installation des dependances
rem version = 1.2 (2026-12-16) ; 1.2 : vtk pour la page Vue 3D
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE
rem ---------------------
rem Installe dans le WinPython de SimulHub les paquets dont SimulHub a besoin.
rem Reecrit le 2026-11-18 : le zip de la version 5.4 ne contenait pas de
rem Installer_dependances.bat pour SimulHub (seul celui de RadEdit, dans
rem outils\RadEdit\, qui prepare un AUTRE interpreteur). Si une version plus
rem ancienne de ce fichier existe ailleurs, comparer avant de la remplacer.
rem
rem PySide6     interface graphique de SimulHub. Version NON figee : SimulHub
rem             n'utilise pas pyside6-scintilla, contrairement a RadEdit.
rem pytest      execution des tests (Lancer_tests.bat).
rem pygments    dependance obligatoire de pytest depuis la version 9.
rem numpy       assistant de courbes : tableaux de valeurs, filtre CFC.
rem matplotlib  assistant de courbes : trace et export PNG/JPEG (installe
rem             pillow avec lui). 3.7 au moins (1.1) : la legende placee
rem             hors du cadre utilise la mise en page "constrained" et
rem             l'emplacement "outside", apparus dans cette version.
rem openpyxl    assistant de courbes : lecture des classeurs .xlsx.
rem vtk         page Vue 3D (1.2) : lecture des .vtkhdf et rendu 3D. Gros
rem             paquet (80 Mo a telecharger, plusieurs centaines de Mo
rem             installe). 9.5 au moins : version eprouvee par les tests.
rem
rem SimulHub demarre sans numpy, matplotlib ni openpyxl (G24) : seul
rem l'assistant de courbes affiche alors un message. De meme sans vtk (G28) :
rem seule la page Vue 3D affiche un message.
rem
rem Le convertisseur VTKHDF (outils\VTKHDF) a son propre install.bat ; il n'est
rem pas touche ici.
rem
rem Les paquets sont installes EN UNE SEULE COMMANDE pour que pip resolve leurs
rem versions ensemble. Les imports sont verifies SEPAREMENT : un import groupe
rem masquerait lequel a echoue.
rem =============================================================================

setlocal
set "DOSSIER=%~dp0"
rem Meme interpreteur que Lancer_SimulHub.bat. Si WinPython est mis a jour,
rem corriger aussi cette ligne.
set "PYTHON=%DOSSIER%WPy64-313130\python\python.exe"

if not exist "%PYTHON%" (
    echo Python portable introuvable :
    echo   %PYTHON%
    echo Corrigez la variable PYTHON dans ce fichier .bat.
    pause
    exit /b 1
)

echo Interpreteur : "%PYTHON%"
echo.
echo === Installation des dependances ===
"%PYTHON%" -m pip install --no-warn-script-location ^
    PySide6 pytest pygments numpy "matplotlib>=3.7" openpyxl "vtk>=9.5"
if errorlevel 1 echo ECHEC de pip : voir les messages ci-dessus.

echo.
echo === Verification, un import a la fois ===
rem matplotlib choisit sa liaison Qt via QT_API, comme hub_gui_courbes.py.
set "QT_API=pyside6"
"%PYTHON%" -c "import PySide6; print('PySide6    OK', PySide6.__version__)"
if errorlevel 1 echo ECHEC : PySide6
"%PYTHON%" -c "import pytest; print('pytest     OK', pytest.__version__)"
if errorlevel 1 echo ECHEC : pytest
"%PYTHON%" -c "import pygments; print('pygments   OK', pygments.__version__)"
if errorlevel 1 echo ECHEC : pygments
"%PYTHON%" -c "import numpy; print('numpy      OK', numpy.__version__)"
if errorlevel 1 echo ECHEC : numpy
"%PYTHON%" -c "import matplotlib.backends.backend_qtagg as b, matplotlib; print('matplotlib OK', matplotlib.__version__)"
if errorlevel 1 echo ECHEC : matplotlib ^(ou sa liaison avec PySide6^)
"%PYTHON%" -c "import openpyxl; print('openpyxl   OK', openpyxl.__version__)"
if errorlevel 1 echo ECHEC : openpyxl
"%PYTHON%" -c "import vtkmodules.vtkIOHDF, vtkmodules.vtkRenderingOpenGL2; from vtkmodules.vtkCommonCore import vtkVersion; print('vtk        OK', vtkVersion.GetVTKVersion())"
if errorlevel 1 echo ECHEC : vtk

echo.
echo Termine.
pause
endlocal
