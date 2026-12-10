@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python generate.py
) else (
    py -3 generate.py
)
if errorlevel 1 (
    echo Build failed. See README.md for dependencies.
    pause
    exit /b 1
)
start "" "%~dp0dist\codebook.pdf"
