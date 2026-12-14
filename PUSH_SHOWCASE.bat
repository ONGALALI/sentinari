@echo off
cd /d "D:\sentinari"
set "PUSH_FAILED=0"
echo ===================================================
echo Pushing Sentinari to GitHub Repositories...
echo 1. origin  (ONGALALI/sentinari - Public Showcase)
echo 2. upstream (Rodenbecker/sentinari - Core Repo)
echo ===================================================
echo.

where gh >nul 2>&1
if errorlevel 1 (
    echo [ERROR] GitHub CLI is not installed.
    echo Install it from https://cli.github.com/ and rerun this script.
    pause
    exit /b 1
)
gh auth status -h github.com >nul 2>&1
if errorlevel 1 (
    echo [ERROR] GitHub CLI is not authenticated.
    echo Run this once in PowerShell, complete the browser login as Rodenbecker,
    echo then run this script again:
    echo.
    echo     gh auth login --hostname github.com --git-protocol https --web
    echo     gh auth setup-git
    pause
    exit /b 1
)
gh auth setup-git >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Could not configure Git to use the authenticated GitHub CLI session.
    pause
    exit /b 1
)

echo [1/2] Pushing to origin (ONGALALI/sentinari)...
git push origin main
if errorlevel 1 (
    echo [ERROR] Push to origin failed.
    set "PUSH_FAILED=1"
) else (
    echo [SUCCESS] Pushed to ONGALALI/sentinari!
    echo Showcase deploying at https://ongalali.github.io/sentinari/
)

echo.
echo [2/2] Pushing to upstream (Rodenbecker/sentinari)...
git push upstream main
if errorlevel 1 (
    echo [ERROR] Push to Rodenbecker/sentinari failed.
    set "PUSH_FAILED=1"
) else (
    echo [SUCCESS] Pushed to Rodenbecker/sentinari!
)

echo.
echo ===================================================
if "%PUSH_FAILED%"=="1" (
    echo FAILED: One or more repositories were not updated.
    echo Check the error above, then rerun this script.
    echo ===================================================
    pause
    exit /b 1
) else (
    echo SUCCESS: Both repositories are synchronized.
    echo ===================================================
    pause
    exit /b 0
)
