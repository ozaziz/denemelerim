@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Günün Konuları.lnk');" ^
  "$s.TargetPath='%~dp0Baslat.bat'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7;" ^
  "$s.IconLocation='%SystemRoot%\System32\shell32.dll,23'; $s.Description='kuranvemeali.com - Günün Konuları'; $s.Save()"
echo Masaustune "Gunun Konulari" kisayolu eklendi.
pause
