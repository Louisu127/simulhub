; =============================================================================
; SimulHub — installeur Windows (Inno Setup 6 ou 7)
; version = 1.5 (2026-12-25 : fichiers de développement laissés dans le dépôt, IS6) ; 1.4 (2026-12-24 : bibliothèques de matériaux et de contacts de départ) ; 1.3 (2026-12-24 : solveur OpenCourant en option) ; 1.2 (2026-12-22 : manifeste standard) ; 1.1 (2026-12-18 : plus d'option RadEdit, il tourne sur le Python de SimulHub) ; 1.0 (2026-12-17)
; =============================================================================
;
; CONTEXTE POUR REPRISE
; ---------------------
; Script de l'assistant d'installation de SimulHub bureau (setup.exe), choix
; de Louis du 2026-12-17 (étude : installation/etude_installation.md des
; fichiers du projet). Il n'est PAS compilé à la main : le workflow GitHub
; .github/workflows/installeur.yml le compile sur un poste Windows de GitHub à
; chaque release, et joint le setup.exe à la release.
;
; Ce que fait l'installeur :
;   1. copie SimulHub (le dépôt, sans .git ni .github) dans le dossier choisi,
;      SSD externe compris : aucun droit administrateur (PrivilegesRequired =
;      lowest) ;
;   2. pose un Python embeddable officiel dans {app}\python\, déjà préparé par
;      le workflow (fichier ._pth corrigé : ".." et "import site") ;
;   3. installe pip (get-pip.py, embarqué), puis les paquets de
;      requirements.txt (PySide6, numpy, matplotlib, openpyxl, vtk...),
;      TÉLÉCHARGÉS depuis PyPI : il faut Internet pendant l'installation ;
;   4. (supprimé en 1.1) RadEdit n'a plus son propre Python : il tourne sur
;      celui de SimulHub, pyside6-scintilla est dans requirements.txt ;
;   5. crée les raccourcis (menu Démarrer, Bureau en option) ;
;   6. (1.3) si la case « OpenCourant » est cochée, lance installer_outil.py,
;      qui télécharge le solveur depuis les releases GitHub d'OpenCourant et
;      le pose dans outils\OpenRADIOSS. Le solveur n'est PAS dans le
;      setup.exe (350 Mo, licence AGPL et bibliothèques Intel) : il vient
;      toujours de ses auteurs. Source déclarée dans hub_config.ini.
;
; Variables passées par le workflow (ISCC /D...) :
;   VersionSimulHub  contenu du fichier VERSION (ex. 7.5)
;   Source           racine du dépôt
;   Construction     dossier où le workflow a préparé python\ et get-pip.py,
;                    et où le setup.exe est écrit
;
; INVARIANTS
; ----------
;   IS1 Une RÉINSTALLATION par-dessus une installation existante ne touche ni
;      aux réglages personnels (hub_config_local.ini, hub_preferences.json,
;      fichiers de RadEdit), qui ne sont pas dans le dépôt, ni à exemples\
;      (onlyifdoesntexist), ni aux études.
;   IS2 La désinstallation retire ce que l'installeur a posé, plus python\ et
;      _maj\ ; JAMAIS les réglages personnels ni exemples\ modifiés.
;   IS3 Un échec de pip n'est pas silencieux : message, et conseil de relancer
;      Installer_dependances.bat.
;   IS4 (1.3) La case OpenCourant est décochée par défaut. Un échec n'empêche
;      pas d'utiliser SimulHub : message, et conseil de passer par Réglages >
;      Outils externes. Un solveur déjà en place n'est pas remplacé (TL1).
;      La désinstallation n'efface outils\OpenRADIOSS que s'il porte le
;      marqueur écrit par installer_outil.py (TL5), donc jamais un solveur
;      que l'utilisateur a installé lui-même.
;   IS5 (1.4) Les bibliothèques de matériaux et de contacts de départ sont
;      copiées de bibliotheques\ vers outils\RadEdit\, là où SimulHub et
;      RadEdit les lisent : les études de démonstration se lancent sans import.
;      Seulement si l'utilisateur n'en a pas (onlyifdoesntexist) ; ce sont
;      ensuite SES données, jamais retirées (uninsneveruninstall).
;   IS6 (1.5, choix de Louis) Les fichiers qui ne servent qu'au développement
;      ou au serveur ne sont pas posés sur le poste (environ 11 Mo) : liste
;      dans Excludes, la même que [mise_a_jour] facultatifs de hub_config.ini
;      (un test compare les deux).
; =============================================================================

#ifndef VersionSimulHub
  #define VersionSimulHub "0.0"
#endif
#ifndef Source
  #define Source ".."
#endif
#ifndef Construction
  #define Construction "..\construction"
#endif

[Setup]
AppId={{6E4C2F7A-3B1D-4E8A-9C55-1D2B7A9F0E31}
AppName=SimulHub
AppVersion={#VersionSimulHub}
AppVerName=SimulHub {#VersionSimulHub}
AppPublisher=SimulHub
DefaultDirName={userdocs}\SimulHub
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir={#Construction}
OutputBaseFilename=SimulHub-{#VersionSimulHub}-setup
SetupIconFile={#Source}\SimulHub.ico
UninstallDisplayIcon={app}\SimulHub.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=auto
; Le dossier choisi peut être sur un disque amovible : SimulHub est portable.
AllowRootDirectory=yes

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
fr.Raccourci=Créer un raccourci sur le Bureau
en.Raccourci=Create a desktop shortcut
fr.Pip=Installation de pip…
en.Pip=Installing pip…
fr.Paquets=Téléchargement et installation des paquets Python (PySide6, VTK…). Plusieurs minutes.
en.Paquets=Downloading and installing Python packages (PySide6, VTK…). Several minutes.
fr.EchecPip=L'installation des paquets Python a échoué (code %1). Vérifiez la connexion Internet, puis lancez Installer_dependances.bat dans le dossier de SimulHub.
en.EchecPip=Installing the Python packages failed (code %1). Check the Internet connection, then run Installer_dependances.bat in the SimulHub folder.
fr.OpenCourant=Télécharger et installer le solveur OpenCourant (350 Mo à télécharger, 1 Go sur le disque)
en.OpenCourant=Download and install the OpenCourant solver (350 MB download, 1 GB on disk)
fr.GroupeSolveur=Solveur (facultatif) :
en.GroupeSolveur=Solver (optional):
fr.PoseOpenCourant=Téléchargement et installation d'OpenCourant. Plusieurs minutes ; l'avancement est dans la fenêtre noire.
en.PoseOpenCourant=Downloading and installing OpenCourant. Several minutes; progress is shown in the console window.
fr.EchecOpenCourant=OpenCourant n'a pas été installé (code %1).%n%n%2%n%nSimulHub fonctionne sans lui. Pour l'ajouter plus tard : téléchargez OpenCourant_win64.zip depuis github.com/OpenCourant/OpenCourant/releases, puis Réglages > Outils externes dans SimulHub.
en.EchecOpenCourant=OpenCourant was not installed (code %1).%n%n%2%n%nSimulHub works without it. To add it later: download OpenCourant_win64.zip from github.com/OpenCourant/OpenCourant/releases, then use Settings > External tools in SimulHub.
fr.Lancer=Lancer SimulHub
en.Lancer=Start SimulHub

[Tasks]
Name: "raccourci"; Description: "{cm:Raccourci}"; Flags: unchecked
Name: "opencourant"; Description: "{cm:OpenCourant}"; GroupDescription: "{cm:GroupeSolveur}"; Flags: unchecked

[Files]
; Le dépôt. IS1 : exemples\ à part, jamais écrasé.
Source: "{#Source}\*"; DestDir: "{app}"; Excludes: "\.git\*,\.github\*,\construction\*,\exemples\*,\tests\*,\jeux_essai\*,\serveur\*,\collaboration\*,\Lancer_tests.bat,\outils\VTKHDF\openradioss-to-vtkhdf\testing\*,__pycache__,*.pyc"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Source}\exemples\*"; DestDir: "{app}\exemples"; Flags: recursesubdirs createallsubdirs onlyifdoesntexist
; IS5 : bibliothèques de départ, sous le nom que lit SimulHub.
Source: "{#Source}\bibliotheques\materiaux_demonstration.json"; DestDir: "{app}\outils\RadEdit"; DestName: "rad_materiaux.json"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "{#Source}\bibliotheques\contacts_courants.json"; DestDir: "{app}\outils\RadEdit"; DestName: "rad_contacts.json"; Flags: onlyifdoesntexist uninsneveruninstall
; Python embeddable préparé par le workflow.
Source: "{#Construction}\python\*"; DestDir: "{app}\python"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Construction}\get-pip.py"; Flags: dontcopy

[Icons]
Name: "{autoprograms}\SimulHub"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m bureau.hub_gui"; WorkingDir: "{app}"; IconFilename: "{app}\SimulHub.ico"
Name: "{autodesktop}\SimulHub"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m bureau.hub_gui"; WorkingDir: "{app}"; IconFilename: "{app}\SimulHub.ico"; Tasks: raccourci

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-m bureau.hub_gui"; WorkingDir: "{app}"; Description: "{cm:Lancer}"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
; IS2 : ce que pip et la mise à jour ont ajouté. Pas les réglages personnels.
Type: filesandordirs; Name: "{app}\python"
; Ancien Python propre à RadEdit (installeur 1.0) : encore retiré s'il existe.
Type: filesandordirs; Name: "{app}\outils\RadEdit\python"
Type: filesandordirs; Name: "{app}\_maj"

[Code]
function Lancer(const Programme, Parametres, Message: String): Integer;
var
  Code: Integer;
begin
  WizardForm.StatusLabel.Caption := Message;
  WizardForm.Update;
  if not Exec(Programme, Parametres, ExpandConstant('{app}'), SW_SHOWMINIMIZED,
              ewWaitUntilTerminated, Code) then
    Code := -1;
  Result := Code;
end;

{ IS4 : solveur OpenCourant. Console visible, elle montre l'avancement. }
procedure InstallerOpenCourant(const Python: String);
var
  Code: Integer;
  CompteRendu, Raison: String;
  Lignes: TArrayOfString;
  I: Integer;
begin
  CompteRendu := ExpandConstant('{tmp}\opencourant.txt');
  WizardForm.StatusLabel.Caption := CustomMessage('PoseOpenCourant');
  WizardForm.Update;
  if not Exec(Python, '"' + ExpandConstant('{app}\installer_outil.py') + '" OpenRADIOSS --langue ' +
              ActiveLanguage + ' --compte-rendu "' + CompteRendu + '"',
              ExpandConstant('{app}'), SW_SHOWNORMAL, ewWaitUntilTerminated, Code) then
    Code := -1;
  Raison := '';
  if LoadStringsFromFile(CompteRendu, Lignes) then
    for I := 0 to GetArrayLength(Lignes) - 1 do
      Raison := Raison + Lignes[I] + #13#10;
  Log('OpenCourant : code ' + IntToStr(Code) + ' ' + Raison);
  if Code <> 0 then
    SuppressibleMsgBox(FmtMessage(CustomMessage('EchecOpenCourant'), [IntToStr(Code), Raison]),
                       mbError, MB_OK, IDOK);
end;

{ IS4 : à la désinstallation, seul un solveur posé par l'installeur s'en va. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Dossier: String;
begin
  if CurUninstallStep <> usUninstall then
    exit;
  Dossier := ExpandConstant('{app}\outils\OpenRADIOSS');
  if FileExists(Dossier + '\_installe_par_simulhub.txt') then
    DelTree(Dossier, True, True, True);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Python, Code: String;
  Resultat: Integer;
begin
  if CurStep <> ssPostInstall then
    exit;
  Python := ExpandConstant('{app}\python\python.exe');
  ExtractTemporaryFile('get-pip.py');
  Resultat := Lancer(Python, '"' + ExpandConstant('{tmp}\get-pip.py') + '" --no-warn-script-location',
                     CustomMessage('Pip'));
  if Resultat = 0 then
    Resultat := Lancer(Python, '-m pip install --no-warn-script-location -r "' +
                       ExpandConstant('{app}\requirements.txt') + '"',
                       CustomMessage('Paquets'));
  if Resultat <> 0 then
  begin
    Code := IntToStr(Resultat);
    MsgBox(FmtMessage(CustomMessage('EchecPip'), [Code]), mbError, MB_OK);   { IS3 }
  end;
  { Même si pip a échoué : installer_outil.py n'a besoin d'aucun paquet (IO1). }
  if WizardIsTaskSelected('opencourant') then
    InstallerOpenCourant(Python);
end;
