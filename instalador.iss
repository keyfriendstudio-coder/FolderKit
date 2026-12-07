; Instalador de FolderKit (Inno Setup 6). Compilar desde la raíz del repo: ISCC instalador.iss
#define AppName "FolderKit"
#define AppVersion "1.0.0"
#define Publisher "TU NOMBRE O EMPRESA"
#define AppExe "FolderKit.exe"
#define MenuKey "Software\Classes\Directory\Background\shell\FolderKit"

[Setup]
AppId={{B7E2C1A4-5D3F-4E8A-9C61-2F0A7D4E9B15}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#Publisher}
VersionInfoVersion={#AppVersion}.0
VersionInfoDescription=Instalador de {#AppName}
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=salida
OutputBaseFilename=FolderKit_Setup_v{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#AppExe}
#if FileExists("icono.ico")
SetupIconFile=icono.ico
#endif

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "menucontextual"; Description: "Añadir «Crear proyecto aquí (FolderKit)» al menú de clic derecho"

[Files]
Source: "dist\FolderKit\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"

; Con PrivilegesRequired=lowest, HKA == HKCU: no toca nada a nivel de equipo.
[Registry]
Root: HKA; Subkey: "{#MenuKey}"; ValueType: string; ValueData: "Crear proyecto aquí (FolderKit)"; Flags: uninsdeletekey; Tasks: menucontextual
Root: HKA; Subkey: "{#MenuKey}"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\{#AppExe}"""; Tasks: menucontextual
Root: HKA; Subkey: "{#MenuKey}\command"; ValueType: string; ValueData: """{app}\{#AppExe}"" ""%V"""; Tasks: menucontextual

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir {#AppName}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and DirExists(ExpandConstant('{userappdata}\{#AppName}')) then
    if MsgBox('¿Borrar también tus plantillas guardadas?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{userappdata}\{#AppName}'), True, True, True);
end;
