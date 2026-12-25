; Windows-Installer fuer den FRN-Client (NSIS)
; Aufruf: makensis -DVERSION=0.1.0 -DQUELLE=<stage-Ordner> -DAUSGABE=<datei.exe> installer.nsi
Unicode true
!include "MUI2.nsh"
Name "FRN-Client DL9LA ${VERSION}"
OutFile "${AUSGABE}"
!ifdef BITS
  InstallDir "$PROGRAMFILES\FRN-Client"
!else
  InstallDir "$PROGRAMFILES64\FRN-Client"
!endif
InstallDirRegKey HKLM "Software\FRN-Client" "Ordner"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
!define MUI_ICON "${QUELLE}\frn.ico"
!define MUI_UNICON "${QUELLE}\frn.ico"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION Starten
!define MUI_FINISHPAGE_RUN_TEXT "FRN-Client jetzt starten"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "German"

Function Starten
  ExecShell "" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\FRN-Client.pyw"'
FunctionEnd

Section "FRN-Client"
  SetOutPath "$INSTDIR"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\python"   ; alte Laufzeit ganz ersetzen (z. B. Wechsel 64/32 Bit)
  File /r "${QUELLE}\*.*"
  WriteUninstaller "$INSTDIR\Deinstallieren.exe"
  CreateDirectory "$SMPROGRAMS\FRN-Client"
  CreateShortcut "$SMPROGRAMS\FRN-Client\FRN-Client.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\FRN-Client.pyw"' "$INSTDIR\frn.ico"
  CreateShortcut "$SMPROGRAMS\FRN-Client\FRN-Client deinstallieren.lnk" "$INSTDIR\Deinstallieren.exe"
  CreateShortcut "$DESKTOP\FRN-Client.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\FRN-Client.pyw"' "$INSTDIR\frn.ico"
  WriteRegStr HKLM "Software\FRN-Client" "Ordner" "$INSTDIR"
  !define UNINST "Software\Microsoft\Windows\CurrentVersion\Uninstall\FRN-Client"
  WriteRegStr HKLM "${UNINST}" "DisplayName" "FRN-Client DL9LA"
  WriteRegStr HKLM "${UNINST}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINST}" "Publisher" "DL9LA"
  WriteRegStr HKLM "${UNINST}" "DisplayIcon" "$INSTDIR\frn.ico"
  WriteRegStr HKLM "${UNINST}" "UninstallString" '"$INSTDIR\Deinstallieren.exe"'
  WriteRegDWORD HKLM "${UNINST}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINST}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\FRN-Client.lnk"
  RMDir /r "$SMPROGRAMS\FRN-Client"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\FRN-Client"
  DeleteRegKey HKLM "Software\FRN-Client"
  ; Einstellungen in %APPDATA%\FRN-Client bleiben erhalten
SectionEnd
