; =============================================================================
; SimulHub — installeur Windows (Inno Setup 6 ou 7)
; version = 1.0 (2026-12-17)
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
;      requirements-bureau.txt (PySide6, numpy, matplotlib, openpyxl, vtk...),
;      TÉLÉCHARGÉS depuis PyPI : il faut Internet pendant l'installation ;
;   4. en option, prépare RadEdit (son propre Python, PySide6 figé) avec son
;      Installer_dependances.bat ;
;   5. crée les raccourcis (menu Démarrer, Bureau en option).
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
fr.RadEdit=Préparer RadEdit (son propre Python et PySide6, environ 150 Mo à télécharger)
en.RadEdit=Prepare RadEdit (its own Python and PySide6, about 150 MB to download)
fr.Pip=Installation de pip…
en.Pip=Installing pip…
fr.Paquets=Téléchargement et installation des paquets Python (PySide6, VTK…). Plusieurs minutes.
en.Paquets=Downloading and installing Python packages (PySide6, VTK…). Several minutes.
fr.PreparationRadEdit=Préparation de RadEdit…
en.PreparationRadEdit=Preparing RadEdit…
fr.EchecPip=L'installation des paquets Python a échoué (code %1). Vérifiez la connexion Internet, puis lancez Installer_dependances.bat dans le dossier de SimulHub.
en.EchecPip=Installing the Python packages failed (code %1). Check the Internet connection, then run Installer_dependances.bat in the SimulHub folder.
fr.EchecRadEdit=La préparation de RadEdit a échoué (code %1). Lancez outils\RadEdit\Installer_dependances.bat.
en.EchecRadEdit=Preparing RadEdit failed (code %1). Run outils\RadEdit\Installer_dependances.bat.
fr.Lancer=Lancer SimulHub
en.Lancer=Start SimulHub

[Tasks]
Name: "raccourci"; Description: "{cm:Raccourci}"; Flags: unchecked
Name: "radedit"; Description: "{cm:RadEdit}"; Flags: unchecked

[Files]
; Le dépôt. IS1 : exemples\ à part, jamais écrasé.
Source: "{#Source}\*"; DestDir: "{app}"; Excludes: "\.git\*,\.github\*,\construction\*,\exemples\*,__pycache__,*.pyc"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Source}\exemples\*"; DestDir: "{app}\exemples"; Flags: recursesubdirs createallsubdirs onlyifdoesntexist
; Python embeddable préparé par le workflow.
Source: "{#Construction}\python\*"; DestDir: "{app}\python"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Construction}\get-pip.py"; Flags: dontcopy
; Option RadEdit : la même distribution Python, dans son dossier ; son
; Installer_dependances.bat trouve get-pip.py à côté de lui.
Source: "{#Construction}\python\*"; DestDir: "{app}\outils\RadEdit\python"; Tasks: radedit; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Construction}\get-pip.py"; DestDir: "{app}\outils\RadEdit"; Tasks: radedit; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\SimulHub"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m bureau.hub_gui"; WorkingDir: "{app}"; IconFilename: "{app}\SimulHub.ico"
Name: "{autodesktop}\SimulHub"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m bureau.hub_gui"; WorkingDir: "{app}"; IconFilename: "{app}\SimulHub.ico"; Tasks: raccourci

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-m bureau.hub_gui"; WorkingDir: "{app}"; Description: "{cm:Lancer}"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
; IS2 : ce que pip et la mise à jour ont ajouté. Pas les réglages personnels.
Type: filesandordirs; Name: "{app}\python"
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
                       ExpandConstant('{app}\requirements-bureau.txt') + '"',
                       CustomMessage('Paquets'));
  if Resultat <> 0 then
  begin
    Code := IntToStr(Resultat);
    MsgBox(FmtMessage(CustomMessage('EchecPip'), [Code]), mbError, MB_OK);   { IS3 }
  end;
  if WizardIsTaskSelected('radedit') then
  begin
    { < nul : le .bat se termine par « pause », qui bloquerait l'installeur. }
    Resultat := Lancer(ExpandConstant('{cmd}'),
                       '/c ""' + ExpandConstant('{app}\outils\RadEdit\Installer_dependances.bat') + '" < nul"',
                       CustomMessage('PreparationRadEdit'));
    if Resultat <> 0 then
      MsgBox(FmtMessage(CustomMessage('EchecRadEdit'), [IntToStr(Resultat)]), mbError, MB_OK);
  end;
end;
