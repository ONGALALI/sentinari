@echo off
setlocal
set "ROOT=%~dp.."
set "BLENDER=%ROOT%\blender\blender.exe"
set "CAD=%ROOT%\data\cadquery\pattern_257"
set "SCRIPT=%ROOT%\scripts\cadquery_to_blender.py"
set "OUT=%CAD%\pattern_257_exploded.blend"

if not exist "%BLENDER%" (
  echo Blender not found at "%BLENDER%"
  exit /b 1
)
if not exist "%CAD%\enclosure.stl" (
  echo CAD package not found. Run the CadQuery generator first.
  exit /b 1
)

"%BLENDER%" --background --python "%SCRIPT%" -- "%CAD%" "%OUT%"
if errorlevel 1 exit /b 1
echo Created "%OUT%"
