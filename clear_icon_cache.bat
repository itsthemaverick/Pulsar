@echo off
REM Clears and rebuilds the Windows Explorer icon cache so updated .ico/.exe icons show immediately.
setlocal
echo Refreshing Windows Shell icon cache...
if exist "%WINDIR%\System32\ie4uinit.exe" "%WINDIR%\System32\ie4uinit.exe" -show

echo Stopping Windows Explorer to release locked iconcache_*.db files...
taskkill /f /im explorer.exe >nul 2>&1
timeout /t 2 /nobreak >nul

if exist "%LOCALAPPDATA%\IconCache.db" (
    attrib -h -s -r "%LOCALAPPDATA%\IconCache.db" >nul 2>&1
    del /f /q "%LOCALAPPDATA%\IconCache.db" >nul 2>&1
)

for %%F in ("%LOCALAPPDATA%\Microsoft\Windows\Explorer\iconcache_*.db") do (
    attrib -h -s -r "%%~F" >nul 2>&1
    del /f /q "%%~F" >nul 2>&1
)

echo Restarting Windows Explorer...
start "" explorer.exe
timeout /t 2 /nobreak >nul
if exist "%WINDIR%\System32\ie4uinit.exe" "%WINDIR%\System32\ie4uinit.exe" -show
echo Windows icon cache cleared and rebuilt.
endlocal
