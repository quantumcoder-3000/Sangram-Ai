@echo off
setlocal
cd /d "%~dp0"
where node.exe >nul 2>&1
if errorlevel 1 (
  echo This preview needs Node.js 22 or 24. No software has been installed.
  pause
  exit /b 1
)
node.exe preview.mjs
if errorlevel 1 pause
