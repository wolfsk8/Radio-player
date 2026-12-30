; Inno Setup Script para Radio Player
; Descargar Inno Setup: https://jrsoftware.org/isinfo.php

#define MyAppName "Radio Player"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "wolfsk8"
#define MyAppURL "https://github.com/wolfsk8/Radio-player"
#define MyAppExeName "RadioPlayer.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
; NO borrar configuracion del usuario al desinstalar
UninstallDisplayName={#MyAppName}
OutputDir=installer_output
OutputBaseFilename=RadioPlayer_v{#MyAppVersion}_Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
; Permitir instalar sobre version anterior sin preguntar
UsePreviousAppDir=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el Escritorio"; GroupDescription: "Iconos adicionales:"

[Files]
; Copiar todo el contenido de la carpeta dist/RadioPlayer
Source: "dist\RadioPlayer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Ejecutar {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; NO borrar la carpeta de datos del usuario (AppData)
; Solo borrar archivos del programa
Type: filesandordirs; Name: "{app}"

[Code]
// Mensaje personalizado al desinstalar
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if MsgBox('Deseas eliminar tambien tu configuracion guardada (carpetas favoritas, volumenes)?',
              mbConfirmation, MB_YESNO) = IDYES then
    begin
      DelTree(ExpandConstant('{userappdata}\RadioPlayer'), True, True, True);
      // Limpiar registro (QSettings)
      RegDeleteKeyIncludingSubkeys(HKCU, 'Software\RadioPlayer');
    end;
  end;
end;
