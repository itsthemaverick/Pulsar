@echo off
REM Builds dist\Pulsar\ with PyInstaller, then Output\Pulsar-Setup.exe with Inno Setup.
setlocal
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller || goto :fail
py -3 make_icon.py || goto :fail
py -3 -m PyInstaller --noconfirm --clean --windowed --name Pulsar --icon icon.ico ^
  --add-data "web;web" --exclude-module tkinter --exclude-module unittest --exclude-module pydoc ^
  main.py || goto :fail

set ISCC=
for %%P in ("%ProgramFiles%\Inno Setup 7\ISCC.exe" "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" ^
            "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" ^
            "%LocalAppData%\Programs\Inno Setup 7\ISCC.exe" "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe") do (
  if exist %%P set ISCC=%%~P
)
if not defined ISCC (echo Inno Setup compiler not found. Open installer\pulsar.iss in Inno Setup and press Compile. & goto :eof)
"%ISCC%" installer\pulsar.iss || goto :fail
if exist "%WINDIR%\System32\ie4uinit.exe" "%WINDIR%\System32\ie4uinit.exe" -show
echo.
echo Done: installer\Output\Pulsar-Setup.exe
goto :eof
:fail
echo Build failed.
exit /b 1
