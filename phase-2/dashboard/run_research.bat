@echo off
cd /d "%~dp0"

:: ============================================================
:: BRV CLI Research Launcher
:: ============================================================

set CONTAINER=5d30b54d9ad5

:: Check Docker
docker info >nul 2>&1
if errorlevel 1 (
    echo [FAIL] Docker not running. Please start Docker Desktop.
    pause
    exit /b 1
)

:INPUT
echo ============================================================
echo   BRV Intelligence - CLI Research
echo ============================================================
echo.
set /p DOMAIN="Enter domain (e.g. bonn-group.com): "
if "%DOMAIN%"=="" goto INPUT

echo.
echo [*] Researching %DOMAIN% ...
echo ----------------------------------------
docker exec %CONTAINER% bash -c "cd /home/agent/.hermes/BIGRUN/codelife/hermes/BRV/phase-2/dashboard; ../website-crawler/.venv/bin/python cli_research.py %DOMAIN%"
echo ----------------------------------------
echo.
echo [*] Done. Press any key to exit...
pause >nul
