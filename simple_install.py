#!/usr/bin/env python3
"""
Simple installation script for the Image Converter project.
This script attempts to install dependencies and test basic functionality.
"""

import sys
import subprocess
import os
from pathlib import Path

def run_command(cmd, description):
    """Run a command and return success status."""
    print(f"\n{description}...")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✓ {description} successful")
            return True
        else:
            print(f"✗ {description} failed")
            print(f"Error: {result.stderr}")
            return False
    except Exception as e:
        print(f"✗ {description} failed with exception: {e}")
        return False

def find_python():
    """Find a working Python installation."""
    python_candidates = [
        "python",
        "python3",
        "python3.11",
        "python3.12",
        r"C:\Python311\python.exe",
        r"C:\Python312\python.exe",
        r"C:\msys64\ucrt64\bin\python3.11.exe",
        r"C:\msys64\ucrt64\bin\python3.12.exe",
    ]
    
    for candidate in python_candidates:
        try:
            result = subprocess.run([candidate, "--version"], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✓ Found Python: {candidate}")
                return candidate
        except:
            continue
    
    return None

def main():
    print("Image Converter - Simple Installation")
    print("=" * 40)
    
    # Find Python
    python_cmd = find_python()
    if not python_cmd:
        print("❌ No working Python installation found!")
        print("Please install Python 3.11 or 3.12 from https://python.org")
        return 1
    
    # Upgrade pip
    if not run_command(f"{python_cmd} -m pip install --upgrade pip", "Upgrading pip"):
        return 1
    
    # Install core dependencies
    dependencies = ["Pillow", "typing-extensions"]
    
    for dep in dependencies:
        if not run_command(f"{python_cmd} -m pip install {dep}", f"Installing {dep}"):
            print(f"⚠️  Failed to install {dep}, but continuing...")
    
    # Test basic functionality
    print("\nTesting basic functionality...")
    
    try:
        # Test Pillow
        test_code = """
import sys
try:
    from PIL import Image
    print("✓ Pillow imported successfully")
    
    # Test basic image creation
    img = Image.new('RGB', (100, 100), color='red')
    print("✓ Basic image creation works")
    
    # Test format support
    formats = Image.OPEN
    print(f"✓ Pillow supports {len(formats)} formats")
    
except ImportError as e:
    print(f"✗ Pillow not available: {e}")
    sys.exit(1)
except Exception as e:
    print(f"✗ Pillow test failed: {e}")
    sys.exit(1)
"""
        
        result = subprocess.run([python_cmd, "-c", test_code], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print(result.stdout)
        else:
            print("✗ Pillow test failed")
            print(result.stderr)
            return 1
            
    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        return 1
    
    print("\n" + "=" * 40)
    print("🎉 Basic installation successful!")
    print("\nYou can now:")
    print("1. Run the full installation test: python test_installation.py")
    print("2. Install the project: pip install -e .")
    print("3. Try the CLI: python -m img_convertor.cli --help")
    print("4. Launch the GUI: python -m img_convertor.gui")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
