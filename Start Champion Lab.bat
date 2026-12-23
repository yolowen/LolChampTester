@echo off
rem Starts Champion Lab on this computer and opens it in the browser. Close this window to stop it.
cd /d "%~dp0web"
if not exist node_modules call npm install
start "" http://localhost:5173
npm run dev
