"""Core image processing functionality using Pillow."""

import time
from pathlib import Path
from typing import List, Optional, Tuple
from PIL import Image, ImageOps
import logging

from .models import JobConfig, Result, ResizeMode, MetadataMode
from .utils import (
    is_supported_format,
    get_output_filename,
    ensure_unique_filename,
    copy_exif_data,
    strip_exif_data,
    get_file_size_mb,
    format_file_size,
)

logger = logging.getLogger(__name__)


def discover_inputs(paths: List[Path], recursive: bool = False) -> List[Path]:
    """Discover image files from input paths.
    
    Args:
        paths: List of file or directory paths
        recursive: Whether to search directories recursively
        
    Returns:
        List of discovered image file paths
    """
    discovered_files = []
    
    for path in paths:
        if not path.exists():
            logger.warning(f"Path does not exist: {path}")
            continue
            
        if path.is_file():
            if is_supported_format(path):
                discovered_files.append(path)
            else:
                logger.warning(f"Unsupported format: {path}")
        elif path.is_dir():
            if recursive:
                # Recursive search
                for file_path in path.rglob("*"):
                    if file_path.is_file() and is_supported_format(file_path):
                        discovered_files.append(file_path)
            else:
                # Non-recursive search
                for file_path in path.iterdir():
                    if file_path.is_file() and is_supported_format(file_path):
                        discovered_files.append(file_path)
        else:
            logger.warning(f"Not a file or directory: {path}")
    
    return discovered_files


def plan_outputs(
    inputs: List[Path], 
    output_dir: Path, 
    target_format: str,
    width: Optional[int] = None,
    height: Optional[int] = None,
    overwrite: bool = False
) -> List[Tuple[Path, Path]]:
    """Plan output paths for input files.
    
    Args:
        inputs: List of input file paths
        output_dir: Output directory
        target_format: Target format
        width: New width (for filename suffix)
        height: New height (for filename suffix)
        overwrite: Whether to overwrite existing files
        
    Returns:
        List of (input_path, output_path) tuples
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    planned_outputs = []
    
    for input_path in inputs:
        # Generate output filename
        output_filename = get_output_filename(
            input_path, target_format, width, height, overwrite
        )
        
        # Create full output path
        output_path = output_dir / output_filename
        
        # Ensure unique filename if not overwriting
        if not overwrite:
            output_path = ensure_unique_filename(output_path, overwrite)
        
        planned_outputs.append((input_path, output_path))
    
    return planned_outputs


def calculate_resize_dimensions(
    original_size: Tuple[int, int],
    resize_mode: ResizeMode,
    width: Optional[int] = None,
    height: Optional[int] = None,
    percent: Optional[int] = None,
    keep_aspect: bool = True
) -> Tuple[int, int]:
    """Calculate new dimensions based on resize mode and parameters.
    
    Args:
        original_size: Original (width, height)
        resize_mode: Resize mode
        width: Target width
        height: Target height
        percent: Scale percentage
        keep_aspect: Whether to keep aspect ratio
        
    Returns:
        New (width, height) tuple
    """
    orig_width, orig_height = original_size
    
    if resize_mode == ResizeMode.NONE:
        return original_size
    
    elif resize_mode == ResizeMode.PERCENT:
        if percent is None:
            return original_size
        
        scale_factor = percent / 100.0
        new_width = int(orig_width * scale_factor)
        new_height = int(orig_height * scale_factor)
        return (new_width, new_height)
    
    elif resize_mode == ResizeMode.FIT:
        if width is None and height is None:
            return original_size
        
        # Calculate scale factors for both dimensions
        scale_w = width / orig_width if width else float('inf')
        scale_h = height / orig_height if height else float('inf')
        
        # Use the smaller scale factor to fit within bounds
        scale = min(scale_w, scale_h)
        
        new_width = int(orig_width * scale)
        new_height = int(orig_height * scale)
        return (new_width, new_height)
    
    elif resize_mode == ResizeMode.EXACT:
        if width is None or height is None:
            return original_size
        
        if keep_aspect:
            # Calculate scale factors for both dimensions
            scale_w = width / orig_width
            scale_h = height / orig_height
            
            # Use the smaller scale factor to fit within bounds
            scale = min(scale_w, scale_h)
            
            new_width = int(orig_width * scale)
            new_height = int(orig_height * scale)
            return (new_width, new_height)
        else:
            # Stretch to exact dimensions
            return (width, height)
    
    return original_size


def convert_image_mode(image: Image.Image, target_format: str) -> Image.Image:
    """Convert image to appropriate mode for target format.
    
    Args:
        image: PIL Image object
        target_format: Target format
        
    Returns:
        Converted image
    """
    target_format = target_format.lower()
    
    if target_format in ["jpg", "jpeg"]:
        # JPEG doesn't support transparency, convert to RGB
        if image.mode in ["RGBA", "LA", "P"]:
            # Create white background for transparent images
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode == "P":
                image = image.convert("RGBA")
            background.paste(image, mask=image.split()[-1] if image.mode == "RGBA" else None)
            return background
        elif image.mode != "RGB":
            return image.convert("RGB")
        return image
    
    elif target_format == "webp":
        # WEBP supports transparency, keep RGBA if present
        if image.mode in ["P", "LA"]:
            return image.convert("RGBA")
        elif image.mode not in ["RGB", "RGBA"]:
            return image.convert("RGB")
        return image
    
    elif target_format == "png":
        # PNG supports transparency, keep RGBA if present
        if image.mode in ["P", "LA"]:
            return image.convert("RGBA")
        elif image.mode not in ["RGB", "RGBA", "L"]:
            return image.convert("RGB")
        return image
    
    elif target_format in ["tiff", "tif"]:
        # TIFF supports various modes, convert as needed
        if image.mode in ["P", "LA"]:
            return image.convert("RGBA")
        elif image.mode not in ["RGB", "RGBA", "L"]:
            return image.convert("RGB")
        return image
    
    elif target_format == "bmp":
        # BMP supports RGB and L modes
        if image.mode in ["RGBA", "LA", "P"]:
            return image.convert("RGB")
        elif image.mode not in ["RGB", "L"]:
            return image.convert("RGB")
        return image
    
    return image


def save_image(
    image: Image.Image, 
    output_path: Path, 
    target_format: str, 
    quality: int = 85
) -> None:
    """Save image with appropriate format-specific settings.
    
    Args:
        image: PIL Image object
        output_path: Output file path
        target_format: Target format
        quality: Quality setting (1-100)
    """
    target_format = target_format.lower()
    
    save_kwargs = {}
    
    if target_format in ["jpg", "jpeg"]:
        save_kwargs.update({
            "format": "JPEG",
            "quality": quality,
            "optimize": True,
        })
    
    elif target_format == "webp":
        save_kwargs.update({
            "format": "WEBP",
            "quality": quality,
            "method": 6,  # Best compression
        })
    
    elif target_format == "png":
        save_kwargs.update({
            "format": "PNG",
            "optimize": True,
        })
    
    elif target_format in ["tiff", "tif"]:
        save_kwargs.update({
            "format": "TIFF",
            "compression": "tiff_lzw",
        })
    
    elif target_format == "bmp":
        save_kwargs.update({
            "format": "BMP",
        })
    
    image.save(output_path, **save_kwargs)


def process_file(input_path: Path, config: JobConfig) -> Result:
    """Process a single image file according to configuration.
    
    Args:
        input_path: Input file path
        config: Job configuration
        
    Returns:
        Processing result
    """
    start_time = time.time()
    
    try:
        # Get original file size
        original_size = input_path.stat().st_size
        
        # Open image
        with Image.open(input_path) as image:
            # Store original dimensions
            original_dims = image.size
            
            # Convert image mode for target format
            image = convert_image_mode(image, config.target_format)
            
            # Calculate new dimensions
            new_dims = calculate_resize_dimensions(
                original_dims,
                config.resize_mode,
                config.width,
                config.height,
                config.percent,
                config.keep_aspect
            )
            
            # Resize if needed
            if new_dims != original_dims:
                # Use high-quality resampling
                resampling = Image.Resampling.LANCZOS
                image = image.resize(new_dims, resampling)
            
            # Generate output path
            output_filename = get_output_filename(
                input_path, 
                config.target_format,
                new_dims[0] if new_dims != original_dims else None,
                new_dims[1] if new_dims != original_dims else None,
                config.overwrite
            )
            output_path = config.output_dir / output_filename
            
            # Ensure unique filename if not overwriting
            if not config.overwrite:
                output_path = ensure_unique_filename(output_path, config.overwrite)
            
            # Create output directory if needed
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save image
            save_image(image, output_path, config.target_format, config.quality)
            
            # Handle metadata
            if config.metadata_mode == MetadataMode.PRESERVE:
                copy_exif_data(input_path, output_path)
            elif config.metadata_mode == MetadataMode.STRIP:
                strip_exif_data(output_path)
            
            # Get new file size
            new_size = output_path.stat().st_size
            processing_time = time.time() - start_time
            
            return Result(
                input_path=input_path,
                output_path=output_path,
                success=True,
                original_size=original_size,
                new_size=new_size,
                processing_time=processing_time,
                message=f"Converted {original_dims[0]}x{original_dims[1]} → {new_dims[0]}x{new_dims[1]} "
                        f"({format_file_size(original_size)} → {format_file_size(new_size)})"
            )
    
    except Exception as e:
        processing_time = time.time() - start_time
        logger.error(f"Error processing {input_path}: {e}")
        
        return Result(
            input_path=input_path,
            output_path=None,
            success=False,
            processing_time=processing_time,
            message=f"Error: {str(e)}"
        )


def process_batch(config: JobConfig) -> List[Result]:
    """Process a batch of images according to configuration.
    
    Args:
        config: Job configuration
        
    Returns:
        List of processing results
    """
    # Discover input files
    input_files = discover_inputs(config.input_paths, config.recursive)
    
    if not input_files:
        logger.warning("No supported image files found")
        return []
    
    logger.info(f"Found {len(input_files)} image files to process")
    
    # Process each file
    results = []
    for i, input_file in enumerate(input_files, 1):
        if not config.quiet:
            logger.info(f"Processing {i}/{len(input_files)}: {input_file.name}")
        
        result = process_file(input_file, config)
        results.append(result)
        
        if not result.success:
            logger.error(f"Failed to process {input_file}: {result.message}")
    
    # Log summary
    successful = sum(1 for r in results if r.success)
    failed = len(results) - successful
    
    if successful > 0:
        total_original = sum(r.original_size or 0 for r in results if r.success)
        total_new = sum(r.new_size or 0 for r in results if r.success)
        total_time = sum(r.processing_time or 0 for r in results if r.success)
        
        logger.info(
            f"Batch complete: {successful} successful, {failed} failed. "
            f"Total time: {total_time:.2f}s. "
            f"Size change: {format_file_size(total_original)} → {format_file_size(total_new)}"
        )
    
    return results
