#!/usr/bin/env python3
"""Test script to verify the image converter installation."""

import sys
from pathlib import Path

# Add src to path if not already there (for cases where project isn't installed in dev mode)
src_path = Path(__file__).parent / "src"
if src_path.exists() and str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    
    try:
        from img_convertor.core.models import JobConfig, ResizeMode, MetadataMode
        print("✓ Core models imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import core models: {e}")
        return False
    
    try:
        from img_convertor.core.processor import process_file, discover_inputs
        print("✓ Core processor imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import core processor: {e}")
        return False
    
    try:
        from img_convertor.core.utils import setup_logging, get_safe_filename
        print("✓ Core utils imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import core utils: {e}")
        return False
    
    try:
        from img_convertor.cli import parse_args, create_job_config
        print("✓ CLI module imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import CLI module: {e}")
        return False
    
    try:
        from img_convertor.gui import ImageConverterGUI
        print("✓ GUI module imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import GUI module: {e}")
        return False
    
    return True

def test_pillow():
    """Test Pillow installation and basic functionality."""
    print("\nTesting Pillow...")
    
    try:
        from PIL import Image
        print("✓ Pillow imported successfully")
        
        # Test basic image creation
        img = Image.new('RGB', (100, 100), color='red')
        print("✓ Basic image creation works")
        
        # Test format support
        formats = Image.OPEN
        print(f"✓ Pillow supports {len(formats)} formats")
        
        return True
    except ImportError as e:
        print(f"✗ Pillow not available: {e}")
        return False
    except Exception as e:
        print(f"✗ Pillow test failed: {e}")
        return False

def test_basic_functionality():
    """Test basic functionality without requiring image files."""
    print("\nTesting basic functionality...")
    
    try:
        from img_convertor.core.models import JobConfig, ResizeMode, MetadataMode
        from img_convertor.core.utils import get_safe_filename, get_format_from_extension
        
        # Test filename sanitization
        safe_name = get_safe_filename("test<file>:name?.jpg")
        assert safe_name == "test_file_name_.jpg"
        print("✓ Filename sanitization works")
        
        # Test format detection
        assert get_format_from_extension(".jpg") == "jpg"
        assert get_format_from_extension(".png") == "png"
        assert get_format_from_extension(".webp") == "webp"
        print("✓ Format detection works")
        
        # Test JobConfig creation
        config = JobConfig(
            input_paths=[Path("test.jpg")],
            output_dir=Path("output"),
            target_format="png",
            quality=85,
            resize_mode=ResizeMode.NONE,
            metadata_mode=MetadataMode.PRESERVE,
            recursive=False,
            overwrite=False,
            dry_run=False,
            quiet=False,
        )
        print("✓ JobConfig creation works")
        
        return True
    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        return False

def test_cli_parsing():
    """Test CLI argument parsing."""
    print("\nTesting CLI argument parsing...")
    
    try:
        from img_convertor.cli import parse_args
        
        # Test basic argument parsing
        args = ["--input", "test.jpg", "--to", "png"]
        parsed = parse_args(args)
        
        assert len(parsed.input) == 1
        assert parsed.input[0] == Path("test.jpg")
        assert parsed.to == "png"
        print("✓ Basic CLI argument parsing works")
        
        # Test resize arguments
        args = ["--input", "test.jpg", "--to", "jpg", "--resize", "fit", "--width", "800", "--height", "600"]
        parsed = parse_args(args)
        
        assert parsed.resize == "fit"
        assert parsed.width == 800
        assert parsed.height == 600
        print("✓ Resize argument parsing works")
        
        return True
    except Exception as e:
        print(f"✗ CLI parsing test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("Image Converter Installation Test")
    print("=" * 40)
    
    tests = [
        test_imports,
        test_pillow,
        test_basic_functionality,
        test_cli_parsing,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 40)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Installation is working correctly.")
        print("\nYou can now use the image converter:")
        print("  - CLI: imgc --help")
        print("  - GUI: python -m img_convertor.gui")
        return 0
    else:
        print("❌ Some tests failed. Please check the installation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
