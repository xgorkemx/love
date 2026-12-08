; Windows installer for the Jade Caravan Online PC client (NSIS 3).
; Installs for the current user only (no administrator prompt) into
; %LOCALAPPDATA%\Programs\Jade Caravan Online, adds Start menu and desktop
; shortcuts and an uninstaller (Settings > Apps). Saved characters and
; settings live in %APPDATA%\Godot\app_userdata\Jade Caravan Online and are
; never touched, by the installer or the uninstaller.
;   godot --headless --path pc --export-release "Windows Desktop" build/windows/JadeCaravan/Launcher.exe
;   makensis -DBUILD=pc/build/windows/JadeCaravan -DOUT=JadeCaravan-Setup.exe tools/pc/installer.nsi

Unicode true
SetCompressor /SOLID lzma
SetCompressorDictSize 64

!ifndef BUILD
  !define BUILD "..\..\pc\build\windows\JadeCaravan"
!endif
!ifndef OUT
  !define OUT "JadeCaravan-Setup.exe"
!endif
!define NAME "Jade Caravan Online"
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\JadeCaravanOnline"

Name "${NAME}"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\${NAME}"
InstallDirRegKey HKCU "${UNINST_KEY}" "InstallLocation"
RequestExecutionLevel user
BrandingText "${NAME}"

!include "MUI2.nsh"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\Launcher.exe"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Turkish"
!insertmacro MUI_LANGUAGE "English"

Section "Install"
  SetOutPath "$INSTDIR"
  File "${BUILD}\Launcher.exe"
  File "${BUILD}\Launcher.pck"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\${NAME}"
  CreateShortcut "$SMPROGRAMS\${NAME}\${NAME}.lnk" "$INSTDIR\Launcher.exe"
  CreateShortcut "$SMPROGRAMS\${NAME}\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\Launcher.exe"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayIcon" "$INSTDIR\Launcher.exe"
  WriteRegStr HKCU "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  ; only the program files: characters and settings in %APPDATA% stay
  Delete "$INSTDIR\Launcher.exe"
  Delete "$INSTDIR\Launcher.pck"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${NAME}\${NAME}.lnk"
  Delete "$SMPROGRAMS\${NAME}\Uninstall.lnk"
  RMDir "$SMPROGRAMS\${NAME}"
  Delete "$DESKTOP\${NAME}.lnk"
  DeleteRegKey HKCU "${UNINST_KEY}"
SectionEnd
