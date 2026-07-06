@echo off
REM Build script for Windows executables
REM Usage: build_win.bat [gui|cli|both]

setlocal enabledelayedexpansion

echo Building Image Converter for Windows...

REM Check if PyInstaller is installed
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

REM Set build directory
set BUILD_DIR=dist
set SPEC_DIR=build

REM Create build directories
if not exist "%BUILD_DIR%" mkdir "%BUILD_DIR%"
if not exist "%SPEC_DIR%" mkdir "%SPEC_DIR%"

REM Check command line argument
set BUILD_TYPE=%1
if "%BUILD_TYPE%"=="" set BUILD_TYPE=both

if "%BUILD_TYPE%"=="gui" goto :build_gui
if "%BUILD_TYPE%"=="cli" goto :build_cli
if "%BUILD_TYPE%"=="both" goto :build_both

echo Invalid build type. Use: gui, cli, or both
exit /b 1

:build_gui
echo Building GUI executable...
pyinstaller --name ImageConverter --windowed --icon assets/app_icon.png --distpath "%BUILD_DIR%" --workpath "%SPEC_DIR%" src/img_convertor/gui.py
goto :end

:build_cli
echo Building CLI executable...
pyinstaller --name imgc --onefile --distpath "%BUILD_DIR%" --workpath "%SPEC_DIR%" src/img_convertor/cli.py
goto :end

:build_both
echo Building both GUI and CLI executables...

echo Building GUI executable...
pyinstaller --name ImageConverter --windowed --icon assets/app_icon.png --distpath "%BUILD_DIR%" --workpath "%SPEC_DIR%" src/img_convertor/gui.py

echo Building CLI executable...
pyinstaller --name imgc --onefile --distpath "%BUILD_DIR%" --workpath "%SPEC_DIR%" src/img_convertor/cli.py

:end
echo.
echo Build completed!
echo Executables are in the %BUILD_DIR% directory:
if exist "%BUILD_DIR%\ImageConverter" (
    echo   - ImageConverter.exe (GUI)
)
if exist "%BUILD_DIR%\imgc.exe" (
    echo   - imgc.exe (CLI)
)
echo.
pause
