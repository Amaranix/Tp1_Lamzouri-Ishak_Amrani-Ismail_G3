; Script Inno Setup de sentiment-app. Compilé par build_installateur.ps1 :
;   ISCC /DAppVersion=1.0.0 sentiment.iss
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
; Identifiant fixe : une version plus récente remplace l'ancienne au lieu de s'ajouter à côté.
AppId={{8F3C2A71-5B4E-4D2A-9C61-3E7A0B9D4F12}
AppName=sentiment-app
AppVersion={#AppVersion}
AppVerName=sentiment-app {#AppVersion}
AppPublisher=A. Larhlimi
; Installation pour l'utilisateur courant, sans droits administrateur : %LOCALAPPDATA%\Programs\sentiment-app
PrivilegesRequired=lowest
DefaultDirName={userpf}\sentiment-app
DefaultGroupName=sentiment-app
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=sentiment-app-{#AppVersion}-setup
Compression=lzma2/max
SolidCompression=yes
ChangesEnvironment=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName=sentiment-app {#AppVersion}
WizardStyle=modern

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "addtopath"; Description: "Ajouter la commande sentiment au PATH de l'utilisateur"

[Files]
Source: "build\app\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Analyser un avis"; Filename: "{cmd}"; Parameters: "/k sentiment.cmd --help"; WorkingDir: "{app}"
Name: "{group}\Lisez-moi"; Filename: "{app}\LISEZMOI.txt"
Name: "{group}\Désinstaller sentiment-app"; Filename: "{uninstallexe}"

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Tasks: addtopath; Check: DossierAbsentDuPath(ExpandConstant('{app}'))

[UninstallDelete]
; fichiers .pyc créés par Python au premier lancement
Type: filesandordirs; Name: "{app}\python"

[Code]
function DossierAbsentDuPath(Dossier: string): Boolean;
var Chemins: string;
begin
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Chemins) then
  begin
    Result := True;
    exit;
  end;
  Result := Pos(';' + Uppercase(Dossier) + ';', ';' + Uppercase(Chemins) + ';') = 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var Chemins, Dossier: string; P: Integer;
begin
  if CurUninstallStep <> usPostUninstall then exit;
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Chemins) then exit;
  Dossier := ExpandConstant('{app}');
  Chemins := ';' + Chemins + ';';
  P := Pos(';' + Uppercase(Dossier) + ';', Uppercase(Chemins));
  if P = 0 then exit;
  Delete(Chemins, P, Length(Dossier) + 1);
  Chemins := Copy(Chemins, 2, Length(Chemins) - 2);
  RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Chemins);
end;
