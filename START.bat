
@echo off
title OpenJarvis
cd /d C:\OpenJarvis

echo ========================================
echo       Starting FreeHive and Jarvis
echo ========================================

if not exist "C:\FreeHive\.venv\Scripts\activate.bat" (
    echo ERROR: FreeHive virtual environment not found.
    pause
    exit /b 1
)

if not exist "C:\OpenJarvis\.venv\Scripts\python.exe" (
    echo ERROR: OpenJarvis Python environment not found.
    pause
    exit /b 1
)

REM Start FreeHive backend if it is not running
netstat -ano | findstr /R /C:":7200 .*LISTENING" >nul
if errorlevel 1 (
    echo Starting FreeHive backend...
    start "FreeHive Backend" cmd /k "cd /d C:\FreeHive && .venv\Scripts\activate.bat && uvicorn backend.main:app --host 127.0.0.1 --port 7200 --reload"
) else (
    echo FreeHive backend is already running.
)

REM Start FreeHive frontend if it is not running
netstat -ano | findstr /R /C:":5173 .*LISTENING" >nul
if errorlevel 1 (
    echo Starting FreeHive frontend...
    start "FreeHive Frontend" cmd /k "cd /d C:\FreeHive && npm run dev"
) else (
    echo FreeHive frontend is already running.
)

echo Waiting for FreeHive...
timeout /t 7 /nobreak >nul

echo Starting OpenJarvis...
cd /d C:\OpenJarvis
".venv\Scripts\python.exe" -m openjarvis chat

if errorlevel 1 (
    echo.
    echo OpenJarvis exited with an error.
    pause
)
