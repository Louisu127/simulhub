@echo off
rem =============================================================================
rem SimulHub - installation des dependances
rem version = 1.6 (2026-12-19) ; 1.6 : gmsh (mailleur integre, page Modele) ; 1.5 : PySide6 fige avec pyside6-scintilla, un seul Python pour SimulHub et RadEdit ; 1.4 : h5py (courbe d'une sonde de la vue 3D) ; 1.3 : liste lue dans requirements-bureau.txt,
rem Python trouve par _trouver_python.bat ; 1.2 : vtk pour la page Vue 3D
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
rem PySide6     interface graphique de SimulHub ET de RadEdit (1.5 : un seul
rem             Python depuis le chantier R). Version FIGEE avec
rem pyside6-scintilla  editeur de texte de RadEdit, compile pour UNE version
rem             mineure de PySide6 : les deux changent ensemble.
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
rem h5py        page Vue 3D (1.4) : courbe d'une sonde au cours du temps. Lit
rem             une seule ligne par pas dans le .vtkhdf (VTK relirait le
rem             pas entier). Petit paquet (quelques Mo).
rem gmsh        page Modele (1.6) : lecture des CAO (STEP, IGES, BREP) et
rem             maillage. Lance dans un processus separe. Licence AGPL :
rem             installe par pip, jamais copie dans setup.exe. Sans lui,
rem             seule l'ouverture d'une CAO affiche un message.
rem
rem SimulHub demarre sans numpy, matplotlib ni openpyxl (G24) : seul
rem l'assistant de courbes affiche alors un message. De meme sans vtk (G28) :
rem seule la page Vue 3D affiche un message.
rem
rem Le convertisseur VTKHDF (outils\VTKHDF) a son propre install.bat ; il n'est
rem pas touche ici.
rem
rem (1.3) La liste des paquets est dans requirements-bureau.txt : c'est la
rem SEULE liste, lue aussi par setup.exe et par la mise a jour (qui relance
rem pip quand elle change). Les explications ci-dessus restent ici.
rem
rem Les paquets sont installes EN UNE SEULE COMMANDE pour que pip resolve leurs
rem versions ensemble. Les imports sont verifies SEPAREMENT : un import groupe
rem masquerait lequel a echoue.
rem =============================================================================

setlocal
set "DOSSIER=%~dp0"
rem Meme interpreteur que Lancer_SimulHub.bat (_trouver_python.bat).
call "%DOSSIER%_trouver_python.bat"
if errorlevel 1 ( pause & exit /b 1 )
set "PYTHON=%PYTHON_DOSSIER%\python.exe"

echo Interpreteur : "%PYTHON%"
echo.
echo === Installation des dependances ===
"%PYTHON%" -m pip install --no-warn-script-location -r "%DOSSIER%requirements-bureau.txt"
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
"%PYTHON%" -c "import gmsh; print('gmsh       OK', gmsh.__version__)"
if errorlevel 1 echo ECHEC : gmsh
"%PYTHON%" -c "import h5py; print('h5py       OK', h5py.__version__)"
if errorlevel 1 echo ECHEC : h5py

echo.
echo Termine.
pause
endlocal
