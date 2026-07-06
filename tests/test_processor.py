"""Tests for the processor module."""

import pytest
import tempfile
import shutil
from pathlib import Path
from PIL import Image
import numpy as np

from src.img_convertor.core.processor import (
    discover_inputs,
    plan_outputs,
    calculate_resize_dimensions,
    convert_image_mode,
    process_file,
    process_batch,
)
from src.img_convertor.core.models import JobConfig, ResizeMode, MetadataMode
from src.img_convertor.core.utils import setup_logging


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_images(temp_dir):
    """Create sample images for testing."""
    images = {}
    
    # Create a simple RGB image
    rgb_img = Image.new('RGB', (100, 50), color='red')
    rgb_path = temp_dir / "test_rgb.jpg"
    rgb_img.save(rgb_path, "JPEG")
    images['rgb'] = rgb_path
    
    # Create a PNG image with transparency
    rgba_img = Image.new('RGBA', (80, 60), color=(0, 255, 0, 128))
    rgba_path = temp_dir / "test_rgba.png"
    rgba_img.save(rgba_path, "PNG")
    images['rgba'] = rgba_path
    
    # Create a grayscale image
    gray_img = Image.new('L', (120, 80), color=128)
    gray_path = temp_dir / "test_gray.png"
    gray_img.save(gray_path, "PNG")
    images['gray'] = gray_path
    
    # Create a subdirectory with images
    subdir = temp_dir / "subdir"
    subdir.mkdir()
    
    sub_img = Image.new('RGB', (50, 50), color='blue')
    sub_path = subdir / "test_sub.jpg"
    sub_img.save(sub_path, "JPEG")
    images['sub'] = sub_path
    
    return images


@pytest.fixture
def logger():
    """Set up logging for tests."""
    return setup_logging(quiet=True)


class TestDiscoverInputs:
    """Test input file discovery."""
    
    def test_discover_single_file(self, sample_images):
        """Test discovering a single image file."""
        files = discover_inputs([sample_images['rgb']])
        assert len(files) == 1
        assert files[0] == sample_images['rgb']
    
    def test_discover_multiple_files(self, sample_images):
        """Test discovering multiple image files."""
        files = discover_inputs([sample_images['rgb'], sample_images['rgba']])
        assert len(files) == 2
        assert sample_images['rgb'] in files
        assert sample_images['rgba'] in files
    
    def test_discover_directory_non_recursive(self, sample_images, temp_dir):
        """Test discovering files in directory non-recursively."""
        files = discover_inputs([temp_dir], recursive=False)
        assert len(files) == 3  # rgb, rgba, gray
        assert sample_images['rgb'] in files
        assert sample_images['rgba'] in files
        assert sample_images['gray'] in files
        assert sample_images['sub'] not in files  # Not recursive
    
    def test_discover_directory_recursive(self, sample_images, temp_dir):
        """Test discovering files in directory recursively."""
        files = discover_inputs([temp_dir], recursive=True)
        assert len(files) == 4  # rgb, rgba, gray, sub
        assert sample_images['rgb'] in files
        assert sample_images['rgba'] in files
        assert sample_images['gray'] in files
        assert sample_images['sub'] in files  # Recursive
    
    def test_discover_nonexistent_path(self, temp_dir):
        """Test discovering non-existent path."""
        nonexistent = temp_dir / "nonexistent"
        files = discover_inputs([nonexistent])
        assert len(files) == 0
    
    def test_discover_unsupported_format(self, temp_dir):
        """Test discovering unsupported file format."""
        # Create a text file
        text_file = temp_dir / "test.txt"
        text_file.write_text("Hello, world!")
        
        files = discover_inputs([text_file])
        assert len(files) == 0


class TestPlanOutputs:
    """Test output path planning."""
    
    def test_plan_outputs_basic(self, sample_images, temp_dir):
        """Test basic output planning."""
        inputs = [sample_images['rgb'], sample_images['rgba']]
        output_dir = temp_dir / "output"
        
        planned = plan_outputs(inputs, output_dir, "jpg")
        
        assert len(planned) == 2
        assert planned[0][0] == sample_images['rgb']
        assert planned[0][1] == output_dir / "test_rgb.jpg"
        assert planned[1][0] == sample_images['rgba']
        assert planned[1][1] == output_dir / "test_rgba.jpg"
    
    def test_plan_outputs_with_resize_suffix(self, sample_images, temp_dir):
        """Test output planning with resize suffix."""
        inputs = [sample_images['rgb']]
        output_dir = temp_dir / "output"
        
        planned = plan_outputs(inputs, output_dir, "png", width=800, height=600)
        
        assert len(planned) == 1
        assert planned[0][1] == output_dir / "test_rgb_800x600.png"
    
    def test_plan_outputs_unique_names(self, sample_images, temp_dir):
        """Test output planning with unique names."""
        inputs = [sample_images['rgb']]
        output_dir = temp_dir / "output"
        
        # Create existing file
        output_dir.mkdir()
        existing_file = output_dir / "test_rgb.jpg"
        existing_file.write_text("existing")
        
        planned = plan_outputs(inputs, output_dir, "jpg", overwrite=False)
        
        assert len(planned) == 1
        assert planned[0][1] == output_dir / "test_rgb_(1).jpg"


class TestCalculateResizeDimensions:
    """Test resize dimension calculations."""
    
    def test_no_resize(self):
        """Test no resize mode."""
        original = (100, 50)
        new_dims = calculate_resize_dimensions(original, ResizeMode.NONE)
        assert new_dims == original
    
    def test_percent_resize(self):
        """Test percent resize mode."""
        original = (100, 50)
        new_dims = calculate_resize_dimensions(original, ResizeMode.PERCENT, percent=50)
        assert new_dims == (50, 25)
    
    def test_fit_resize_width_only(self):
        """Test fit resize with width only."""
        original = (100, 50)
        new_dims = calculate_resize_dimensions(original, ResizeMode.FIT, width=80)
        assert new_dims == (80, 40)
    
    def test_fit_resize_height_only(self):
        """Test fit resize with height only."""
        original = (100, 50)
        new_dims = calculate_resize_dimensions(original, ResizeMode.FIT, height=25)
        assert new_dims == (50, 25)
    
    def test_fit_resize_both_dimensions(self):
        """Test fit resize with both dimensions."""
        original = (100, 50)
        new_dims = calculate_resize_dimensions(original, ResizeMode.FIT, width=80, height=30)
        assert new_dims == (60, 30)  # Height constraint is more limiting
    
    def test_exact_resize_keep_aspect(self):
        """Test exact resize keeping aspect ratio."""
        original = (100, 50)
        new_dims = calculate_resize_dimensions(original, ResizeMode.EXACT, width=200, height=150, keep_aspect=True)
        assert new_dims == (150, 75)  # Width constraint is more limiting
    
    def test_exact_resize_stretch(self):
        """Test exact resize stretching."""
        original = (100, 50)
        new_dims = calculate_resize_dimensions(original, ResizeMode.EXACT, width=200, height=150, keep_aspect=False)
        assert new_dims == (200, 150)


class TestConvertImageMode:
    """Test image mode conversion."""
    
    def test_convert_rgba_to_jpg(self):
        """Test converting RGBA to JPEG (should create white background)."""
        img = Image.new('RGBA', (10, 10), (255, 0, 0, 128))
        converted = convert_image_mode(img, "jpg")
        assert converted.mode == "RGB"
        # Check that it's not transparent (should have white background)
        assert converted.getpixel((0, 0)) == (255, 255, 255)
    
    def test_convert_rgba_to_webp(self):
        """Test converting RGBA to WebP (should preserve transparency)."""
        img = Image.new('RGBA', (10, 10), (255, 0, 0, 128))
        converted = convert_image_mode(img, "webp")
        assert converted.mode == "RGBA"
    
    def test_convert_palette_to_rgb(self):
        """Test converting palette image to RGB."""
        img = Image.new('P', (10, 10), 0)
        converted = convert_image_mode(img, "jpg")
        assert converted.mode == "RGB"
    
    def test_convert_grayscale_to_png(self):
        """Test converting grayscale to PNG (should preserve mode)."""
        img = Image.new('L', (10, 10), 128)
        converted = convert_image_mode(img, "png")
        assert converted.mode == "L"


class TestProcessFile:
    """Test single file processing."""
    
    def test_process_file_basic(self, sample_images, temp_dir):
        """Test basic file processing."""
        config = JobConfig(
            input_paths=[sample_images['rgb']],
            output_dir=temp_dir / "output",
            target_format="png",
            quality=85,
            resize_mode=ResizeMode.NONE,
            metadata_mode=MetadataMode.PRESERVE,
            recursive=False,
            overwrite=False,
            dry_run=False,
            quiet=True,
        )
        
        result = process_file(sample_images['rgb'], config)
        
        assert result.success
        assert result.output_path is not None
        assert result.output_path.exists()
        assert result.original_size is not None
        assert result.new_size is not None
        assert result.processing_time is not None
    
    def test_process_file_with_resize(self, sample_images, temp_dir):
        """Test file processing with resize."""
        config = JobConfig(
            input_paths=[sample_images['rgb']],
            output_dir=temp_dir / "output",
            target_format="jpg",
            quality=90,
            resize_mode=ResizeMode.FIT,
            width=50,
            height=25,
            metadata_mode=MetadataMode.STRIP,
            recursive=False,
            overwrite=False,
            dry_run=False,
            quiet=True,
        )
        
        result = process_file(sample_images['rgb'], config)
        
        assert result.success
        assert result.output_path is not None
        
        # Check that the image was actually resized
        with Image.open(result.output_path) as img:
            assert img.size == (50, 25)
    
    def test_process_file_metadata_strip(self, sample_images, temp_dir):
        """Test file processing with metadata stripping."""
        config = JobConfig(
            input_paths=[sample_images['rgb']],
            output_dir=temp_dir / "output",
            target_format="jpg",
            quality=85,
            resize_mode=ResizeMode.NONE,
            metadata_mode=MetadataMode.STRIP,
            recursive=False,
            overwrite=False,
            dry_run=False,
            quiet=True,
        )
        
        result = process_file(sample_images['rgb'], config)
        assert result.success
    
    def test_process_file_nonexistent(self, temp_dir):
        """Test processing non-existent file."""
        config = JobConfig(
            input_paths=[temp_dir / "nonexistent.jpg"],
            output_dir=temp_dir / "output",
            target_format="jpg",
            quality=85,
            resize_mode=ResizeMode.NONE,
            metadata_mode=MetadataMode.PRESERVE,
            recursive=False,
            overwrite=False,
            dry_run=False,
            quiet=True,
        )
        
        result = process_file(temp_dir / "nonexistent.jpg", config)
        assert not result.success
        assert result.message is not None


class TestProcessBatch:
    """Test batch processing."""
    
    def test_process_batch_basic(self, sample_images, temp_dir):
        """Test basic batch processing."""
        config = JobConfig(
            input_paths=[sample_images['rgb'], sample_images['rgba']],
            output_dir=temp_dir / "output",
            target_format="png",
            quality=85,
            resize_mode=ResizeMode.NONE,
            metadata_mode=MetadataMode.PRESERVE,
            recursive=False,
            overwrite=False,
            dry_run=False,
            quiet=True,
        )
        
        results = process_batch(config)
        
        assert len(results) == 2
        assert all(r.success for r in results)
        assert all(r.output_path.exists() for r in results if r.success)
    
    def test_process_batch_recursive(self, sample_images, temp_dir):
        """Test batch processing with recursive directory."""
        config = JobConfig(
            input_paths=[temp_dir],
            output_dir=temp_dir / "output",
            target_format="jpg",
            quality=85,
            resize_mode=ResizeMode.NONE,
            metadata_mode=MetadataMode.PRESERVE,
            recursive=True,
            overwrite=False,
            dry_run=False,
            quiet=True,
        )
        
        results = process_batch(config)
        
        assert len(results) == 4  # All images including subdirectory
        assert all(r.success for r in results)
    
    def test_process_batch_no_files(self, temp_dir):
        """Test batch processing with no valid files."""
        config = JobConfig(
            input_paths=[temp_dir],
            output_dir=temp_dir / "output",
            target_format="jpg",
            quality=85,
            resize_mode=ResizeMode.NONE,
            metadata_mode=MetadataMode.PRESERVE,
            recursive=False,
            overwrite=False,
            dry_run=False,
            quiet=True,
        )
        
        results = process_batch(config)
        assert len(results) == 0
