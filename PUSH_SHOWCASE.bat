@echo off
cd /d "D:\sentinari"
echo ===================================================
echo Pushing latest showcase and GCI studio to GitHub...
echo ===================================================
echo.
git push origin main
if errorlevel 1 (
    echo.
    echo Push encountered an issue. See above for details.
) else (
    echo.
    echo ===================================================
    echo SUCCESS! Pushed to https://github.com/ONGALALI/sentinari
    echo GitHub Pages will deploy to https://ongalali.github.io/sentinari/
    echo ===================================================
)
echo.
pause
