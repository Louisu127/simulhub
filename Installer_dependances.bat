@echo off
rem =============================================================================
rem SimulHub - installation des dependances
rem version = 1.8 (2026-12-22 : manifeste standard) ; 1.7 (2026-12-20) ; 1.7 : diagnostic et reparation ciblee de Qt ; 1.6 : gmsh (mailleur integre, page Modele) ; 1.5 : PySide6 fige avec pyside6-scintilla, un seul Python pour SimulHub et RadEdit ; 1.4 : h5py (courbe d'une sonde de la vue 3D) ; 1.3 : liste lue dans requirements.txt,
rem Python trouve par _trouver_python.bat ; 1.2 : vtk pour la page Vue 3D
rem =============================================================================
rem
rem CONTEXTE POUR REPRISE DU CODE
rem ---------------------
rem Installe dans le WinPython de SimulHub les paquets dont SimulHub a besoin.
rem ID1 Meme interpreteur et memes contraintes que SimulHub et RadEdit.
rem ID2 Si Qt echoue, comparer avec un import isole avant de proposer une
rem     reinstallation. Ne rien reparer sans accord. Ne pas effacer de dossier.
rem ID3 Une erreur de pip ou un import final en echec donne un code non nul.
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
rem (1.3) La liste des paquets est dans requirements.txt : c'est la
rem SEULE liste, lue aussi par setup.exe et par la mise a jour (qui relance
rem pip quand elle change). Les explications ci-dessus restent ici.
rem
rem Les paquets sont installes EN UNE SEULE COMMANDE pour que pip resolve leurs
rem versions ensemble. Les imports sont verifies SEPAREMENT : un import groupe
rem masquerait lequel a echoue.
rem =============================================================================

setlocal DisableDelayedExpansion
set "ECHEC=0"
set "DOSSIER=%~dp0"
rem Meme interpreteur que Lancer_SimulHub.bat (_trouver_python.bat).
call "%DOSSIER%_trouver_python.bat"
if errorlevel 1 ( pause & exit /b 1 )
set "PYTHON=%PYTHON_DOSSIER%\python.exe"

echo Interpreteur : "%PYTHON%"
echo.
echo === Installation des dependances ===
"%PYTHON%" -m pip install --no-warn-script-location -r "%DOSSIER%requirements.txt"
if not "%errorlevel%"=="0" (
    set "ECHEC=1"
    echo ECHEC de pip : voir les messages ci-dessus.
)

echo.
echo === Verification, un import a la fois ===
rem matplotlib choisit sa liaison Qt via QT_API, comme hub_gui_courbes.py.
set "QT_API=pyside6"
call :verifier_qt
if errorlevel 1 call :diagnostic_qt
if errorlevel 1 set "ECHEC=1"
"%PYTHON%" -c "import pytest; print('pytest     OK', pytest.__version__)"
if not "%errorlevel%"=="0" ( echo ECHEC : pytest & set "ECHEC=1" )
"%PYTHON%" -c "import pygments; print('pygments   OK', pygments.__version__)"
if not "%errorlevel%"=="0" ( echo ECHEC : pygments & set "ECHEC=1" )
"%PYTHON%" -c "import numpy; print('numpy      OK', numpy.__version__)"
if not "%errorlevel%"=="0" ( echo ECHEC : numpy & set "ECHEC=1" )
"%PYTHON%" -c "import matplotlib.backends.backend_qtagg as b, matplotlib; print('matplotlib OK', matplotlib.__version__)"
if not "%errorlevel%"=="0" ( echo ECHEC : matplotlib ou sa liaison avec PySide6 & set "ECHEC=1" )
"%PYTHON%" -c "import openpyxl; print('openpyxl   OK', openpyxl.__version__)"
if not "%errorlevel%"=="0" ( echo ECHEC : openpyxl & set "ECHEC=1" )
"%PYTHON%" -c "import vtkmodules.vtkIOHDF, vtkmodules.vtkRenderingOpenGL2; from vtkmodules.vtkCommonCore import vtkVersion; print('vtk        OK', vtkVersion.GetVTKVersion())"
if not "%errorlevel%"=="0" ( echo ECHEC : vtk & set "ECHEC=1" )
"%PYTHON%" -c "import gmsh; print('gmsh       OK', gmsh.__version__)"
if not "%errorlevel%"=="0" ( echo ECHEC : gmsh & set "ECHEC=1" )
"%PYTHON%" -c "import h5py; print('h5py       OK', h5py.__version__)"
if not "%errorlevel%"=="0" ( echo ECHEC : h5py & set "ECHEC=1" )

echo.
if "%ECHEC%"=="0" (
    echo Termine. Toutes les verifications ont reussi.
) else (
    echo Installation incomplete. Voir les erreurs ci-dessus.
)
pause
exit /b %ECHEC%

:verifier_qt
rem %1 est vide ou vaut -I. Charger aussi les DLL et la liaison de RadEdit.
"%PYTHON%" %1 -c "import PySide6; print('PySide6 charge depuis', getattr(PySide6, '__file__', None), flush=True); from PySide6 import QtCore, QtGui, QtWidgets, QtSvg, __version__; print('PySide6    OK', __version__, 'Qt', QtCore.qVersion())"
if not "%errorlevel%"=="0" exit /b 1
"%PYTHON%" %1 -c "from PySide6 import QtWidgets; from pyside6_scintilla import ScintillaEdit; print('Scintilla  OK')"
if not "%errorlevel%"=="0" exit /b 1
exit /b 0

:diagnostic_qt
echo.
echo === Echec de Qt ou de Scintilla ===
"%PYTHON%" -c "import sys, importlib.util as u; print(sys.executable); print('PySide6', u.find_spec('PySide6')); print('shiboken6', u.find_spec('shiboken6'))"
"%PYTHON%" -m pip show PySide6 PySide6-Essentials PySide6-Addons shiboken6 pyside6-scintilla
echo === Nouvel essai en mode isole ===
call :verifier_qt -I
if not errorlevel 1 (
    echo Qt fonctionne en mode isole. Verifiez le dossier courant, PYTHONPATH
    echo et les paquets du profil utilisateur qui peuvent masquer ceux de SimulHub.
    exit /b 1
)
echo Fermez SimulHub, RadEdit et les programmes utilisant ce Python.
echo La reparation telecharge a nouveau PySide6, ses dependances et Scintilla.
choice /C ON /M "Reinstaller uniquement ces paquets dans le Python de SimulHub ?"
if errorlevel 2 exit /b 1
if not errorlevel 1 exit /b 1
rem -c applique les versions du projet sans reinstaller les autres paquets.
"%PYTHON%" -I -m pip install --no-user --only-binary=:all: --no-cache-dir --force-reinstall --no-warn-script-location -c "%DOSSIER%requirements.txt" PySide6 pyside6-scintilla
if not "%errorlevel%"=="0" (
    echo ECHEC de la reparation Qt. Voir le premier message de pip ci-dessus.
    exit /b 1
)
call :verifier_qt
if errorlevel 1 (
    echo Qt reste indisponible. Conservez les messages et le chemin de PySide6.
    exit /b 1
)
exit /b 0
