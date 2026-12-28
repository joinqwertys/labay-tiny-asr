@echo off
rem Optional. Adds Windows Firewall rules that keep this copy of the program off the network.
rem Needs administrator rights. Run again after moving the folder. To undo: block-internet.cmd off
setlocal
set "SELF=%~f0"
net session >nul 2>&1
if errorlevel 1 (
  if "%~1"=="" (powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath $env:SELF") else (powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath $env:SELF -ArgumentList off")
  exit /b
)
netsh advfirewall firewall delete rule name="TinyASR block" >nul
if /i "%~1"=="off" (
  echo The rules are removed.
  pause
  exit /b
)
set FAILED=
for %%F in (python.exe pythonw.exe) do for %%D in (in out) do (
  netsh advfirewall firewall add rule name="TinyASR block" dir=%%D action=block profile=any program="%~dp0python\%%F" >nul || set FAILED=1
)
if defined FAILED (echo Some rules were NOT added.) else (echo Done: this copy of the program cannot use the network.)
pause
