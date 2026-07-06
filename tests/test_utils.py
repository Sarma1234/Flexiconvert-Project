"""Tests for the utils module."""

import pytest
import tempfile
import shutil
import os
import platform
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.img_convertor.core.utils import (
    setup_logging,
    get_log_dir,
    get_safe_filename,
    get_format_from_extension,
    is_supported_format,
    get_output_filename,
    ensure_unique_filename,
    copy_exif_data,
    strip_exif_data,
    get_file_size_mb,
    format_file_size,
)


class TestSetupLogging:
    """Test logging setup."""
    
    def test_setup_logging_basic(self):
        """Test basic logging setup."""
        logger = setup_logging(quiet=False)
        
        assert logger.name == "img_convertor"
        assert logger.level == 10  # DEBUG
        assert len(logger.handlers) == 2  # File and console handlers
    
    def test_setup_logging_quiet(self):
        """Test logging setup with quiet mode."""
        logger = setup_logging(quiet=True)
        
        # Find console handler
        console_handler = None
        for handler in logger.handlers:
            if hasattr(handler, 'stream') and handler.stream is not None:
                console_handler = handler
                break
        
        assert console_handler is not None
        assert console_handler.level == 30  # WARNING
    
    def test_setup_logging_idempotent(self):
        """Test that setup_logging is idempotent."""
        logger1 = setup_logging(quiet=False)
        logger2 = setup_logging(quiet=True)
        
        assert logger1 is logger2
        assert len(logger1.handlers) == 2  # Should not add duplicate handlers


class TestGetLogDir:
    """Test log directory path generation."""
    
    @patch('platform.system')
    def test_get_log_dir_windows(self, mock_system):
        """Test log directory on Windows."""
        mock_system.return_value = "Windows"
        
        with patch.dict(os.environ, {'APPDATA': 'C:\\Users\\Test\\AppData\\Roaming'}):
            log_dir = get_log_dir()
            assert log_dir == Path("C:\\Users\\Test\\AppData\\Roaming") / "img-convertor" / "logs"
        
        # Test fallback when APPDATA not set
        with patch.dict(os.environ, {}, clear=True):
            with patch('pathlib.Path.home') as mock_home:
                mock_home.return_value = Path("C:\\Users\\Test")
                log_dir = get_log_dir()
                assert log_dir == Path("C:\\Users\\Test") / "AppData" / "Roaming" / "img-convertor" / "logs"
    
    @patch('platform.system')
    def test_get_log_dir_macos(self, mock_system):
        """Test log directory on macOS."""
        mock_system.return_value = "Darwin"
        
        with patch('pathlib.Path.home') as mock_home:
            mock_home.return_value = Path("/Users/test")
            log_dir = get_log_dir()
            assert log_dir == Path("/Users/test") / "Library" / "Logs" / "img-convertor"
    
    @patch('platform.system')
    def test_get_log_dir_linux(self, mock_system):
        """Test log directory on Linux."""
        mock_system.return_value = "Linux"
        
        with patch('pathlib.Path.home') as mock_home:
            mock_home.return_value = Path("/home/test")
            log_dir = get_log_dir()
            assert log_dir == Path("/home/test") / ".local" / "share" / "img-convertor" / "logs"


class TestGetSafeFilename:
    """Test filename sanitization."""
    
    def test_get_safe_filename_basic(self):
        """Test basic filename sanitization."""
        safe = get_safe_filename("normal_file.jpg")
        assert safe == "normal_file.jpg"
    
    def test_get_safe_filename_reserved_chars(self):
        """Test sanitization of reserved characters."""
        safe = get_safe_filename("file<with>:reserved|chars?.txt")
        assert safe == "file_with_reserved_chars_.txt"
    
    def test_get_safe_filename_spaces_and_dots(self):
        """Test sanitization of leading/trailing spaces and dots."""
        safe = get_safe_filename("  .file with spaces.  ")
        assert safe == "file with spaces"
    
    def test_get_safe_filename_empty(self):
        """Test sanitization of empty filename."""
        safe = get_safe_filename("")
        assert safe == "unnamed"
    
    def test_get_safe_filename_only_dots(self):
        """Test sanitization of filename with only dots."""
        safe = get_safe_filename("...")
        assert safe == "unnamed"
    
    def test_get_safe_filename_long(self):
        """Test sanitization of very long filename."""
        long_name = "a" * 300
        safe = get_safe_filename(long_name)
        assert len(safe) == 200
        assert safe.startswith("a" * 200)


class TestGetFormatFromExtension:
    """Test format detection from extensions."""
    
    def test_get_format_from_extension_jpg(self):
        """Test JPEG format detection."""
        assert get_format_from_extension(".jpg") == "jpg"
        assert get_format_from_extension(".jpeg") == "jpg"
        assert get_format_from_extension("jpg") == "jpg"
        assert get_format_from_extension("JPEG") == "jpg"
    
    def test_get_format_from_extension_png(self):
        """Test PNG format detection."""
        assert get_format_from_extension(".png") == "png"
        assert get_format_from_extension("png") == "png"
        assert get_format_from_extension("PNG") == "png"
    
    def test_get_format_from_extension_webp(self):
        """Test WebP format detection."""
        assert get_format_from_extension(".webp") == "webp"
        assert get_format_from_extension("webp") == "webp"
    
    def test_get_format_from_extension_tiff(self):
        """Test TIFF format detection."""
        assert get_format_from_extension(".tiff") == "tiff"
        assert get_format_from_extension(".tif") == "tiff"
        assert get_format_from_extension("tiff") == "tiff"
    
    def test_get_format_from_extension_bmp(self):
        """Test BMP format detection."""
        assert get_format_from_extension(".bmp") == "bmp"
        assert get_format_from_extension("bmp") == "bmp"
    
    def test_get_format_from_extension_unsupported(self):
        """Test unsupported format detection."""
        assert get_format_from_extension(".txt") is None
        assert get_format_from_extension(".pdf") is None
        assert get_format_from_extension("") is None


class TestIsSupportedFormat:
    """Test supported format checking."""
    
    def test_is_supported_format_supported(self):
        """Test supported formats."""
        assert is_supported_format(Path("image.jpg"))
        assert is_supported_format(Path("image.jpeg"))
        assert is_supported_format(Path("image.png"))
        assert is_supported_format(Path("image.webp"))
        assert is_supported_format(Path("image.tiff"))
        assert is_supported_format(Path("image.tif"))
        assert is_supported_format(Path("image.bmp"))
    
    def test_is_supported_format_unsupported(self):
        """Test unsupported formats."""
        assert not is_supported_format(Path("image.txt"))
        assert not is_supported_format(Path("image.pdf"))
        assert not is_supported_format(Path("image"))
        assert not is_supported_format(Path("image."))


class TestGetOutputFilename:
    """Test output filename generation."""
    
    def test_get_output_filename_basic(self):
        """Test basic output filename generation."""
        input_path = Path("photo.jpg")
        output_path = get_output_filename(input_path, "png")
        assert output_path == Path("photo.png")
    
    def test_get_output_filename_with_resize(self):
        """Test output filename with resize dimensions."""
        input_path = Path("photo.jpg")
        output_path = get_output_filename(input_path, "webp", width=800, height=600)
        assert output_path == Path("photo_800x600.webp")
    
    def test_get_output_filename_safe_name(self):
        """Test output filename with unsafe characters."""
        input_path = Path("photo<with>:chars?.jpg")
        output_path = get_output_filename(input_path, "png")
        assert output_path == Path("photo_with_chars_.png")
    
    def test_get_output_filename_uppercase_format(self):
        """Test output filename with uppercase format."""
        input_path = Path("photo.jpg")
        output_path = get_output_filename(input_path, "PNG")
        assert output_path == Path("photo.png")


class TestEnsureUniqueFilename:
    """Test unique filename generation."""
    
    def test_ensure_unique_filename_new(self, temp_dir):
        """Test unique filename for new file."""
        output_path = temp_dir / "new_file.jpg"
        unique_path = ensure_unique_filename(output_path, overwrite=False)
        assert unique_path == output_path
    
    def test_ensure_unique_filename_existing(self, temp_dir):
        """Test unique filename for existing file."""
        # Create existing file
        existing_path = temp_dir / "existing_file.jpg"
        existing_path.write_text("existing")
        
        unique_path = ensure_unique_filename(existing_path, overwrite=False)
        assert unique_path == temp_dir / "existing_file_(1).jpg"
    
    def test_ensure_unique_filename_multiple_existing(self, temp_dir):
        """Test unique filename with multiple existing files."""
        # Create existing files
        for i in range(1, 4):
            existing_path = temp_dir / f"file_(i).jpg"
            existing_path.write_text("existing")
        
        original_path = temp_dir / "file.jpg"
        unique_path = ensure_unique_filename(original_path, overwrite=False)
        assert unique_path == temp_dir / "file_(4).jpg"
    
    def test_ensure_unique_filename_overwrite(self, temp_dir):
        """Test unique filename with overwrite enabled."""
        # Create existing file
        existing_path = temp_dir / "existing_file.jpg"
        existing_path.write_text("existing")
        
        unique_path = ensure_unique_filename(existing_path, overwrite=True)
        assert unique_path == existing_path


class TestCopyExifData:
    """Test EXIF data copying."""
    
    def test_copy_exif_data_with_piexif(self, temp_dir):
        """Test EXIF copying with piexif available."""
        input_path = temp_dir / "input.jpg"
        output_path = temp_dir / "output.jpg"
        
        # Create dummy files
        input_path.write_text("input")
        output_path.write_text("output")
        
        with patch('src.img_convertor.core.utils.HAS_PIEXIF', True):
            with patch('src.img_convertor.core.utils.piexif') as mock_piexif:
                mock_piexif.load.return_value = {"0th": {"test": "data"}}
                mock_piexif.dump.return_value = b"exif_data"
                
                result = copy_exif_data(input_path, output_path)
                
                assert result is True
                mock_piexif.load.assert_called_once_with(str(input_path))
                mock_piexif.dump.assert_called_once_with({"0th": {"test": "data"}})
                mock_piexif.insert.assert_called_once_with(b"exif_data", str(output_path))
    
    def test_copy_exif_data_without_piexif(self, temp_dir):
        """Test EXIF copying without piexif."""
        input_path = temp_dir / "input.jpg"
        output_path = temp_dir / "output.jpg"
        
        with patch('src.img_convertor.core.utils.HAS_PIEXIF', False):
            result = copy_exif_data(input_path, output_path)
            assert result is False
    
    def test_copy_exif_data_no_exif(self, temp_dir):
        """Test EXIF copying when no EXIF data exists."""
        input_path = temp_dir / "input.jpg"
        output_path = temp_dir / "output.jpg"
        
        with patch('src.img_convertor.core.utils.HAS_PIEXIF', True):
            with patch('src.img_convertor.core.utils.piexif') as mock_piexif:
                mock_piexif.load.return_value = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
                
                result = copy_exif_data(input_path, output_path)
                
                assert result is False
                mock_piexif.load.assert_called_once()
                mock_piexif.dump.assert_not_called()
    
    def test_copy_exif_data_exception(self, temp_dir):
        """Test EXIF copying with exception."""
        input_path = temp_dir / "input.jpg"
        output_path = temp_dir / "output.jpg"
        
        with patch('src.img_convertor.core.utils.HAS_PIEXIF', True):
            with patch('src.img_convertor.core.utils.piexif') as mock_piexif:
                mock_piexif.load.side_effect = Exception("EXIF error")
                
                result = copy_exif_data(input_path, output_path)
                
                assert result is False


class TestStripExifData:
    """Test EXIF data stripping."""
    
    def test_strip_exif_data_with_piexif(self, temp_dir):
        """Test EXIF stripping with piexif available."""
        output_path = temp_dir / "output.jpg"
        output_path.write_text("output")
        
        with patch('src.img_convertor.core.utils.HAS_PIEXIF', True):
            with patch('src.img_convertor.core.utils.piexif') as mock_piexif:
                result = strip_exif_data(output_path)
                
                assert result is True
                mock_piexif.remove.assert_called_once_with(str(output_path))
    
    def test_strip_exif_data_without_piexif(self, temp_dir):
        """Test EXIF stripping without piexif."""
        output_path = temp_dir / "output.jpg"
        
        with patch('src.img_convertor.core.utils.HAS_PIEXIF', False):
            result = strip_exif_data(output_path)
            assert result is False
    
    def test_strip_exif_data_exception(self, temp_dir):
        """Test EXIF stripping with exception."""
        output_path = temp_dir / "output.jpg"
        
        with patch('src.img_convertor.core.utils.HAS_PIEXIF', True):
            with patch('src.img_convertor.core.utils.piexif') as mock_piexif:
                mock_piexif.remove.side_effect = Exception("EXIF error")
                
                result = strip_exif_data(output_path)
                
                assert result is False


class TestGetFileSizeMb:
    """Test file size calculation."""
    
    def test_get_file_size_mb(self, temp_dir):
        """Test file size calculation in MB."""
        # Create a file with known size
        test_file = temp_dir / "test.txt"
        test_file.write_text("Hello, world!")  # 13 bytes
        
        size_mb = get_file_size_mb(test_file)
        assert size_mb == 13 / (1024 * 1024)  # Convert bytes to MB
    
    def test_get_file_size_mb_nonexistent(self, temp_dir):
        """Test file size calculation for non-existent file."""
        nonexistent_file = temp_dir / "nonexistent.txt"
        size_mb = get_file_size_mb(nonexistent_file)
        assert size_mb == 0.0


class TestFormatFileSize:
    """Test file size formatting."""
    
    def test_format_file_size_bytes(self):
        """Test formatting small file sizes."""
        assert format_file_size(512) == "512 B"
        assert format_file_size(1023) == "1023 B"
    
    def test_format_file_size_kilobytes(self):
        """Test formatting kilobyte file sizes."""
        assert format_file_size(1024) == "1.0 KB"
        assert format_file_size(1536) == "1.5 KB"
        assert format_file_size(1024 * 1024 - 1) == "1024.0 KB"
    
    def test_format_file_size_megabytes(self):
        """Test formatting megabyte file sizes."""
        assert format_file_size(1024 * 1024) == "1.0 MB"
        assert format_file_size(1024 * 1024 * 1024 - 1) == "1024.0 MB"
    
    def test_format_file_size_gigabytes(self):
        """Test formatting gigabyte file sizes."""
        assert format_file_size(1024 * 1024 * 1024) == "1.0 GB"
        assert format_file_size(1024 * 1024 * 1024 * 2) == "2.0 GB"
