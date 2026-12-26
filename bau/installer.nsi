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

; Laeuft der FRN-Client noch (auch unsichtbar im Hintergrund, z. B. direkt nach "Installieren" im
; Programm), sind seine Dateien gesperrt und koennen nicht ersetzt werden. Darum zuerst beenden.
Function AltesBeenden
  DetailPrint "Laufenden FRN-Client beenden …"
  nsExec::Exec `powershell.exe -NoProfile -NonInteractive -Command "Get-WmiObject Win32_Process | Where-Object { $$_.ExecutablePath -like '$INSTDIR\python\*' } | ForEach-Object { $$_.Terminate() | Out-Null }"`
  Pop $0
  Sleep 1500
FunctionEnd

Section "FRN-Client"
  SetOutPath "$INSTDIR"
  nochmal:
  Call AltesBeenden
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\python"   ; alte Laufzeit ganz ersetzen (z. B. Wechsel 64/32 Bit)
  IfFileExists "$INSTDIR\python\*.*" 0 frei
    MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Der FRN-Client läuft noch, seine Dateien sind gesperrt.$\r$\n$\r$\nBitte den FRN-Client schließen. Falls er nicht zu sehen ist: Task-Manager öffnen, „pythonw.exe“ bzw. „FRN-Client“ beenden.$\r$\n$\r$\nDann auf „Wiederholen“ klicken." IDRETRY nochmal
    Abort "Abgebrochen: FRN-Client läuft noch."
  frei:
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

Function un.AltesBeenden
  nsExec::Exec `powershell.exe -NoProfile -NonInteractive -Command "Get-WmiObject Win32_Process | Where-Object { $$_.ExecutablePath -like '$INSTDIR\python\*' } | ForEach-Object { $$_.Terminate() | Out-Null }"`
  Pop $0
  Sleep 1500
FunctionEnd

Section "Uninstall"
  Call un.AltesBeenden
  Delete "$DESKTOP\FRN-Client.lnk"
  RMDir /r "$SMPROGRAMS\FRN-Client"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\FRN-Client"
  DeleteRegKey HKLM "Software\FRN-Client"
  ; Einstellungen in %APPDATA%\FRN-Client bleiben erhalten
SectionEnd
