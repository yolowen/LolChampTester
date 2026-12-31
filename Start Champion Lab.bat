@echo off
rem Opens Champion Lab in the browser. Starts the game first if it is not running yet.
rem The desktop shortcut "Champion Lab" runs this file. Close this window to stop the game.
title Champion Lab
set "PORT=5173"
set "URL=http://localhost:%PORT%"
set "CURL=%SystemRoot%\System32\curl.exe"
set "FIND=%SystemRoot%\System32\find.exe"

rem Already running: only open the page.
"%CURL%" -s -m 5 %URL%/ | "%FIND%" "<title>Champion Lab" >nul
if not errorlevel 1 (
  if not "%BROWSER%"=="none" start "" %URL%
  exit /b 0
)

"%SystemRoot%\System32\where.exe" npm >nul 2>nul
if errorlevel 1 (
  echo Champion Lab needs Node.js, and this computer does not have it.
  echo Install it from https://nodejs.org and try again.
  pause
  exit /b 1
)

cd /d "%~dp0web"
if not exist node_modules (
  echo First start: getting the parts the game needs. This happens once.
  call npm install
)
echo.
echo   Champion Lab is starting. Your browser opens by itself when it is ready.
echo   Keep this window open while you play. Close it to stop the game.
echo.
rem --open makes Vite open the page once it is ready, not before.
call npm run dev -- --open
if errorlevel 1 (
  rem A second click while the game was still starting: it is up now, so just close.
  "%CURL%" -s -m 5 %URL%/ | "%FIND%" "<title>Champion Lab" >nul && exit /b 0
  echo.
  echo Champion Lab stopped or could not start. The lines above say why.
  pause
)
