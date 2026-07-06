#!/bin/bash

# Build script for macOS executables
# Usage: ./build_mac.sh [gui|cli|both]

set -e

echo "Building Image Converter for macOS..."

# Check if PyInstaller is installed
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    echo "Installing PyInstaller..."
    pip3 install pyinstaller
fi

# Set build directory
BUILD_DIR="dist"
SPEC_DIR="build"

# Create build directories
mkdir -p "$BUILD_DIR"
mkdir -p "$SPEC_DIR"

# Check command line argument
BUILD_TYPE="${1:-both}"

build_gui() {
    echo "Building GUI application..."
    pyinstaller --name ImageConverter \
                --windowed \
                --icon assets/app_icon.png \
                --distpath "$BUILD_DIR" \
                --workpath "$SPEC_DIR" \
                src/img_convertor/gui.py
}

build_cli() {
    echo "Building CLI executable..."
    pyinstaller --name imgc \
                --onefile \
                --distpath "$BUILD_DIR" \
                --workpath "$SPEC_DIR" \
                src/img_convertor/cli.py
}

case "$BUILD_TYPE" in
    "gui")
        build_gui
        ;;
    "cli")
        build_cli
        ;;
    "both")
        build_gui
        build_cli
        ;;
    *)
        echo "Invalid build type. Use: gui, cli, or both"
        exit 1
        ;;
esac

echo ""
echo "Build completed!"
echo "Executables are in the $BUILD_DIR directory:"

if [ -d "$BUILD_DIR/ImageConverter.app" ]; then
    echo "  - ImageConverter.app (GUI)"
fi

if [ -f "$BUILD_DIR/imgc" ]; then
    echo "  - imgc (CLI)"
fi

echo ""
