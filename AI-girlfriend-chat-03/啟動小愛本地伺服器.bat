@echo off
chcp 65001 >nul
title AI Girlfriend V3.5 - Local Server
cd /d "%~dp0"

echo ===================================================
echo   AI Girlfriend V3.5 - Local Server Launcher
echo   (Built-in Fish Audio proxy to bypass browser CORS)
echo ===================================================
echo.

set PORT=8080

where python >nul 2>nul
if %ERRORLEVEL% equ 0 (
    echo [2/2] Starting Python server on port %PORT% with Fish Audio proxy...
    echo       Opening browser: http://localhost:%PORT%/AI********V3.5.html
    start "" "http://localhost:%PORT%/AI%%E8%%B6%%85%%E7%%84%%B6%%E5%%82%%B2%%E5%%AC%%8C%%E5%%A5%%B3%%E5%%8F%%8BV3.5.html"
    python server.py
    goto end
)

where node >nul 2>nul
if %ERRORLEVEL% equ 0 (
    echo [WARN] Python not found. Using Node.js server.
    echo [WARN] No Fish Audio proxy in this mode - voice may be blocked by CORS.
    start "" "http://localhost:%PORT%/AI%%E8%%B6%%85%%E7%%84%%B6%%E5%%82%%B2%%E5%%AC%%8C%%E5%%A5%%B3%%E5%%8F%%8BV3.5.html"
    npx -y serve -l %PORT% .
    goto end
)

echo.
echo [WARN] Neither Python nor Node.js found.
echo [HINT] Install Python from python.org, then run this again.
echo        Opening project folder instead...
start "" .

echo.
echo Server window is running. Close this window or press Ctrl+C to stop.
:end
pause