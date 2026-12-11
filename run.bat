@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"

rem --- Beállítások ---
set "BE=%~dp0INVOICES"
set "KI=%USERPROFILE%\Documents\Szamlak_rendezett"
rem Eredetik törlése feldolgozás után; ha nem kell, hagyd üresen: set "TOROL="
set "TOROL=--delete-source"

uv run python main.py --in "%BE%" --out "%KI%" %TOROL%

echo.
pause
