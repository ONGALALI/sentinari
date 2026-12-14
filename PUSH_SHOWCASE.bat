@echo off
cd /d "D:\sentinari"
echo ===================================================
echo Pushing Sentinari to GitHub Repositories...
echo 1. origin  (ONGALALI/sentinari - Public Showcase)
echo 2. upstream (Rodenbecker/sentinari - Core Repo)
echo ===================================================
echo.
echo [1/2] Pushing to origin (ONGALALI/sentinari)...
git push origin main
if errorlevel 1 (
    echo [WARNING] Push to origin had an issue.
) else (
    echo [SUCCESS] Pushed to ONGALALI/sentinari!
    echo Showcase deploying at https://ongalali.github.io/sentinari/
)
echo.
echo [2/2] Pushing to upstream (Rodenbecker/sentinari)...
git push upstream main
if errorlevel 1 (
    echo.
    echo If push to upstream was rejected or required authorization,
    echo pulling latest changes or signing in with your Rodenbecker account.
) else (
    echo [SUCCESS] Pushed to Rodenbecker/sentinari!
)
echo.
echo ===================================================
echo Finished.
echo ===================================================
pause
