"""Utility functions for image conversion."""

import logging
import os
import re
import sys
from pathlib import Path
from typing import Optional, Dict, Any
import platform

try:
    import piexif
    HAS_PIEXIF = True
except ImportError:
    HAS_PIEXIF = False

# Supported image formats
SUPPORTED_FORMATS = {
    "jpg": ["jpg", "jpeg"],
    "png": ["png"],
    "webp": ["webp"],
    "tiff": ["tiff", "tif"],
    "bmp": ["bmp"],
}

FORMAT_EXTENSIONS = {
    "jpg": ".jpg",
    "png": ".png", 
    "webp": ".webp",
    "tiff": ".tiff",
    "bmp": ".bmp",
}

# Windows reserved characters
RESERVED_CHARS = r'[<>:"/\\|?*]'


def setup_logging(quiet: bool = False) -> logging.Logger:
    """Set up logging configuration.
    
    Args:
        quiet: If True, only log warnings and errors
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("img_convertor")
    
    if logger.handlers:  # Already configured
        return logger
    
    logger.setLevel(logging.DEBUG)
    
    # Create logs directory
    log_dir = get_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # File handler
    log_file = log_dir / "img_convertor.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_level = logging.WARNING if quiet else logging.INFO
    console_handler.setLevel(console_level)
    
    # Formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def get_log_dir() -> Path:
    """Get the log directory path based on the operating system."""
    system = platform.system().lower()
    
    if system == "windows":
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            return Path(appdata) / "img-convertor" / "logs"
        return Path.home() / "AppData" / "Roaming" / "img-convertor" / "logs"
    
    elif system == "darwin":  # macOS
        return Path.home() / "Library" / "Logs" / "img-convertor"
    
    else:  # Linux and others
        return Path.home() / ".local" / "share" / "img-convertor" / "logs"


def get_safe_filename(filename: str) -> str:
    """Sanitize filename to be safe for all operating systems.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename safe for all OS
    """
    # Remove or replace reserved characters
    safe_name = re.sub(RESERVED_CHARS, "_", filename)
    
    # Remove leading/trailing spaces and dots
    safe_name = safe_name.strip(" .")
    
    # Ensure filename is not empty
    if not safe_name:
        safe_name = "unnamed"
    
    # Limit length (leaving room for extension)
    if len(safe_name) > 200:
        safe_name = safe_name[:200]
    
    return safe_name


def get_format_from_extension(extension: str) -> Optional[str]:
    """Get format from file extension.
    
    Args:
        extension: File extension (with or without dot)
        
    Returns:
        Format name or None if not supported
    """
    ext = extension.lower().lstrip(".")
    
    for format_name, extensions in SUPPORTED_FORMATS.items():
        if ext in extensions:
            return format_name
    
    return None


def is_supported_format(file_path: Path) -> bool:
    """Check if file format is supported.
    
    Args:
        file_path: Path to the file
        
    Returns:
        True if format is supported
    """
    return get_format_from_extension(file_path.suffix) is not None


def get_output_filename(
    input_path: Path, 
    target_format: str, 
    width: Optional[int] = None,
    height: Optional[int] = None,
    overwrite: bool = False
) -> Path:
    """Generate output filename with optional size suffix.
    
    Args:
        input_path: Input file path
        target_format: Target format
        width: New width (for suffix)
        height: New height (for suffix)
        overwrite: Whether to overwrite existing files
        
    Returns:
        Output file path
    """
    # Get base name without extension
    base_name = input_path.stem
    
    # Add size suffix if dimensions provided
    if width and height:
        base_name = f"{base_name}_{width}x{height}"
    
    # Get extension for target format
    ext = FORMAT_EXTENSIONS.get(target_format.lower(), f".{target_format.lower()}")
    
    # Create safe filename
    safe_name = get_safe_filename(base_name + ext)
    
    return Path(safe_name)


def ensure_unique_filename(output_path: Path, overwrite: bool = False) -> Path:
    """Ensure output filename is unique by adding suffix if needed.
    
    Args:
        output_path: Desired output path
        overwrite: Whether to overwrite existing files
        
    Returns:
        Unique output path
    """
    if overwrite or not output_path.exists():
        return output_path
    
    # Add suffix to make unique
    counter = 1
    while True:
        stem = output_path.stem
        suffix = output_path.suffix
        
        # Remove existing suffix if present
        if "_(" in stem and stem.endswith(")"):
            base_stem = stem.rsplit("_(", 1)[0]
        else:
            base_stem = stem
        
        new_name = f"{base_stem}_({counter}){suffix}"
        new_path = output_path.parent / new_name
        
        if not new_path.exists():
            return new_path
        
        counter += 1


def copy_exif_data(input_path: Path, output_path: Path) -> bool:
    """Copy EXIF data from input to output file.
    
    Args:
        input_path: Input file path
        output_path: Output file path
        
    Returns:
        True if EXIF data was copied successfully
    """
    if not HAS_PIEXIF:
        return False
    
    try:
        # Read EXIF from input
        exif_dict = piexif.load(str(input_path))
        
        # Check if there's actual EXIF data
        if not exif_dict or exif_dict == {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}:
            return False
        
        # Write EXIF to output
        exif_bytes = piexif.dump(exif_dict)
        piexif.insert(exif_bytes, str(output_path))
        return True
        
    except Exception:
        # Fail silently - EXIF copy is not critical
        return False


def strip_exif_data(output_path: Path) -> bool:
    """Strip EXIF data from output file.
    
    Args:
        output_path: Output file path
        
    Returns:
        True if EXIF data was stripped successfully
    """
    if not HAS_PIEXIF:
        return False
    
    try:
        # Remove EXIF data
        piexif.remove(str(output_path))
        return True
        
    except Exception:
        # Fail silently - EXIF strip is not critical
        return False


def get_file_size_mb(file_path: Path) -> float:
    """Get file size in megabytes.
    
    Args:
        file_path: Path to file
        
    Returns:
        File size in MB
    """
    try:
        return file_path.stat().st_size / (1024 * 1024)
    except OSError:
        return 0.0


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
