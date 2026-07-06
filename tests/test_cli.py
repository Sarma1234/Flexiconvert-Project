"""Tests for the CLI module."""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.img_convertor.cli import (
    parse_args,
    validate_args,
    create_job_config,
    main,
)
from src.img_convertor.core.models import ResizeMode, MetadataMode


class TestParseArgs:
    """Test command line argument parsing."""
    
    def test_parse_basic_args(self):
        """Test parsing basic arguments."""
        args = ["--input", "test.jpg", "--to", "png"]
        parsed = parse_args(args)
        
        assert len(parsed.input) == 1
        assert parsed.input[0] == Path("test.jpg")
        assert parsed.to == "png"
        assert parsed.quality == 85
        assert parsed.resize == "none"
        assert parsed.metadata == "preserve"
        assert not parsed.recursive
        assert not parsed.overwrite
        assert not parsed.dry_run
        assert not parsed.quiet
    
    def test_parse_multiple_inputs(self):
        """Test parsing multiple input files."""
        args = ["--input", "file1.jpg", "file2.png", "--to", "webp"]
        parsed = parse_args(args)
        
        assert len(parsed.input) == 2
        assert parsed.input[0] == Path("file1.jpg")
        assert parsed.input[1] == Path("file2.png")
    
    def test_parse_resize_options(self):
        """Test parsing resize options."""
        args = [
            "--input", "test.jpg",
            "--to", "jpg",
            "--resize", "fit",
            "--width", "800",
            "--height", "600"
        ]
        parsed = parse_args(args)
        
        assert parsed.resize == "fit"
        assert parsed.width == 800
        assert parsed.height == 600
    
    def test_parse_percent_resize(self):
        """Test parsing percent resize."""
        args = [
            "--input", "test.jpg",
            "--to", "png",
            "--resize", "percent",
            "--percent", "50"
        ]
        parsed = parse_args(args)
        
        assert parsed.resize == "percent"
        assert parsed.percent == 50
    
    def test_parse_exact_resize(self):
        """Test parsing exact resize."""
        args = [
            "--input", "test.jpg",
            "--to", "jpg",
            "--resize", "exact",
            "--width", "1000",
            "--height", "800",
            "--no-keep-aspect"
        ]
        parsed = parse_args(args)
        
        assert parsed.resize == "exact"
        assert parsed.width == 1000
        assert parsed.height == 800
        assert parsed.no_keep_aspect
    
    def test_parse_metadata_options(self):
        """Test parsing metadata options."""
        args = ["--input", "test.jpg", "--to", "jpg", "--metadata", "strip"]
        parsed = parse_args(args)
        
        assert parsed.metadata == "strip"
    
    def test_parse_quality(self):
        """Test parsing quality setting."""
        args = ["--input", "test.jpg", "--to", "jpg", "--quality", "95"]
        parsed = parse_args(args)
        
        assert parsed.quality == 95
    
    def test_parse_flags(self):
        """Test parsing boolean flags."""
        args = [
            "--input", "test.jpg",
            "--to", "png",
            "--recursive",
            "--overwrite",
            "--dry-run",
            "--quiet"
        ]
        parsed = parse_args(args)
        
        assert parsed.recursive
        assert parsed.overwrite
        assert parsed.dry_run
        assert parsed.quiet
    
    def test_parse_output_directory(self):
        """Test parsing output directory."""
        args = ["--input", "test.jpg", "--to", "png", "--out", "/path/to/output"]
        parsed = parse_args(args)
        
        assert parsed.out == Path("/path/to/output")


class TestValidateArgs:
    """Test argument validation."""
    
    def test_validate_valid_args(self):
        """Test validation of valid arguments."""
        args = MagicMock()
        args.resize = "none"
        args.width = None
        args.height = None
        args.percent = None
        args.to = "jpg"
        args.quality = 85
        
        # Should not raise any exception
        validate_args(args)
    
    def test_validate_exact_resize_missing_dimensions(self):
        """Test validation of exact resize without dimensions."""
        args = MagicMock()
        args.resize = "exact"
        args.width = None
        args.height = None
        args.percent = None
        args.to = "jpg"
        args.quality = 85
        
        with pytest.raises(ValueError, match="Width and height required"):
            validate_args(args)
    
    def test_validate_fit_resize_missing_dimensions(self):
        """Test validation of fit resize without dimensions."""
        args = MagicMock()
        args.resize = "fit"
        args.width = None
        args.height = None
        args.percent = None
        args.to = "jpg"
        args.quality = 85
        
        with pytest.raises(ValueError, match="At least width or height required"):
            validate_args(args)
    
    def test_validate_percent_resize_missing_percent(self):
        """Test validation of percent resize without percent."""
        args = MagicMock()
        args.resize = "percent"
        args.width = None
        args.height = None
        args.percent = None
        args.to = "jpg"
        args.quality = 85
        
        with pytest.raises(ValueError, match="Percent required"):
            validate_args(args)
    
    def test_validate_quality_warning_png(self, capsys):
        """Test quality warning for PNG format."""
        args = MagicMock()
        args.resize = "none"
        args.width = None
        args.height = None
        args.percent = None
        args.to = "png"
        args.quality = 90
        
        validate_args(args)
        
        captured = capsys.readouterr()
        assert "Quality setting ignored for PNG/TIFF formats" in captured.err
    
    def test_validate_quality_warning_tiff(self, capsys):
        """Test quality warning for TIFF format."""
        args = MagicMock()
        args.resize = "none"
        args.width = None
        args.height = None
        args.percent = None
        args.to = "tiff"
        args.quality = 90
        
        validate_args(args)
        
        captured = capsys.readouterr()
        assert "Quality setting ignored for PNG/TIFF formats" in captured.err


class TestCreateJobConfig:
    """Test job configuration creation."""
    
    def test_create_basic_config(self):
        """Test creating basic job configuration."""
        args = MagicMock()
        args.input = [Path("test.jpg")]
        args.out = None
        args.to = "png"
        args.quality = 85
        args.resize = "none"
        args.width = None
        args.height = None
        args.percent = None
        args.no_keep_aspect = False
        args.metadata = "preserve"
        args.recursive = False
        args.overwrite = False
        args.dry_run = False
        args.quiet = False
        
        config = create_job_config(args)
        
        assert config.input_paths == [Path("test.jpg")]
        assert config.output_dir == Path("test.jpg").parent / "converted"
        assert config.target_format == "png"
        assert config.quality == 85
        assert config.resize_mode == ResizeMode.NONE
        assert config.metadata_mode == MetadataMode.PRESERVE
        assert not config.recursive
        assert not config.overwrite
        assert not config.dry_run
        assert not config.quiet
    
    def test_create_config_with_output_dir(self):
        """Test creating config with specified output directory."""
        args = MagicMock()
        args.input = [Path("test.jpg")]
        args.out = Path("/custom/output")
        args.to = "jpg"
        args.quality = 90
        args.resize = "none"
        args.width = None
        args.height = None
        args.percent = None
        args.no_keep_aspect = False
        args.metadata = "strip"
        args.recursive = True
        args.overwrite = True
        args.dry_run = True
        args.quiet = True
        
        config = create_job_config(args)
        
        assert config.output_dir == Path("/custom/output")
        assert config.target_format == "jpg"
        assert config.quality == 90
        assert config.metadata_mode == MetadataMode.STRIP
        assert config.recursive
        assert config.overwrite
        assert config.dry_run
        assert config.quiet
    
    def test_create_config_with_resize_fit(self):
        """Test creating config with fit resize mode."""
        args = MagicMock()
        args.input = [Path("test.jpg")]
        args.out = None
        args.to = "webp"
        args.quality = 80
        args.resize = "fit"
        args.width = 800
        args.height = 600
        args.percent = None
        args.no_keep_aspect = False
        args.metadata = "preserve"
        args.recursive = False
        args.overwrite = False
        args.dry_run = False
        args.quiet = False
        
        config = create_job_config(args)
        
        assert config.resize_mode == ResizeMode.FIT
        assert config.width == 800
        assert config.height == 600
        assert config.keep_aspect
    
    def test_create_config_with_resize_exact(self):
        """Test creating config with exact resize mode."""
        args = MagicMock()
        args.input = [Path("test.jpg")]
        args.out = None
        args.to = "jpg"
        args.quality = 85
        args.resize = "exact"
        args.width = 1000
        args.height = 800
        args.percent = None
        args.no_keep_aspect = True
        args.metadata = "preserve"
        args.recursive = False
        args.overwrite = False
        args.dry_run = False
        args.quiet = False
        
        config = create_job_config(args)
        
        assert config.resize_mode == ResizeMode.EXACT
        assert config.width == 1000
        assert config.height == 800
        assert not config.keep_aspect
    
    def test_create_config_with_resize_percent(self):
        """Test creating config with percent resize mode."""
        args = MagicMock()
        args.input = [Path("test.jpg")]
        args.out = None
        args.to = "png"
        args.quality = 85
        args.resize = "percent"
        args.width = None
        args.height = None
        args.percent = 75
        args.no_keep_aspect = False
        args.metadata = "preserve"
        args.recursive = False
        args.overwrite = False
        args.dry_run = False
        args.quiet = False
        
        config = create_job_config(args)
        
        assert config.resize_mode == ResizeMode.PERCENT
        assert config.percent == 75
    
    def test_create_config_directory_input(self):
        """Test creating config with directory input."""
        args = MagicMock()
        args.input = [Path("/path/to/directory")]
        args.out = None
        args.to = "jpg"
        args.quality = 85
        args.resize = "none"
        args.width = None
        args.height = None
        args.percent = None
        args.no_keep_aspect = False
        args.metadata = "preserve"
        args.recursive = False
        args.overwrite = False
        args.dry_run = False
        args.quiet = False
        
        config = create_job_config(args)
        
        assert config.output_dir == Path("/path/to/directory") / "converted"


class TestMain:
    """Test main CLI function."""
    
    @patch('src.img_convertor.cli.parse_args')
    @patch('src.img_convertor.cli.validate_args')
    @patch('src.img_convertor.cli.setup_logging')
    @patch('src.img_convertor.cli.create_job_config')
    @patch('src.img_convertor.cli.process_batch')
    def test_main_success(self, mock_process_batch, mock_create_config, 
                         mock_setup_logging, mock_validate, mock_parse):
        """Test successful main execution."""
        # Mock return values
        mock_args = MagicMock()
        mock_args.quiet = False
        mock_parse.return_value = mock_args
        
        mock_config = MagicMock()
        mock_create_config.return_value = mock_config
        
        mock_results = [MagicMock(success=True), MagicMock(success=True)]
        mock_process_batch.return_value = mock_results
        
        # Test
        result = main(["--input", "test.jpg", "--to", "png"])
        
        assert result == 0
        mock_parse.assert_called_once()
        mock_validate.assert_called_once_with(mock_args)
        mock_create_config.assert_called_once_with(mock_args)
        mock_process_batch.assert_called_once_with(mock_config)
    
    @patch('src.img_convertor.cli.parse_args')
    @patch('src.img_convertor.cli.validate_args')
    def test_main_validation_error(self, mock_validate, mock_parse):
        """Test main with validation error."""
        mock_args = MagicMock()
        mock_parse.return_value = mock_args
        mock_validate.side_effect = ValueError("Invalid arguments")
        
        result = main(["--input", "test.jpg", "--to", "png"])
        
        assert result == 1
    
    @patch('src.img_convertor.cli.parse_args')
    @patch('src.img_convertor.cli.validate_args')
    @patch('src.img_convertor.cli.setup_logging')
    @patch('src.img_convertor.cli.create_job_config')
    @patch('src.img_convertor.cli.process_batch')
    def test_main_processing_failure(self, mock_process_batch, mock_create_config,
                                   mock_setup_logging, mock_validate, mock_parse):
        """Test main with processing failures."""
        mock_args = MagicMock()
        mock_args.quiet = False
        mock_parse.return_value = mock_args
        
        mock_config = MagicMock()
        mock_create_config.return_value = mock_config
        
        # Some failures
        mock_results = [MagicMock(success=True), MagicMock(success=False)]
        mock_process_batch.return_value = mock_results
        
        result = main(["--input", "test.jpg", "--to", "png"])
        
        assert result == 1
    
    @patch('src.img_convertor.cli.parse_args')
    def test_main_keyboard_interrupt(self, mock_parse):
        """Test main with keyboard interrupt."""
        mock_parse.side_effect = KeyboardInterrupt()
        
        result = main(["--input", "test.jpg", "--to", "png"])
        
        assert result == 1
    
    @patch('src.img_convertor.cli.parse_args')
    def test_main_general_exception(self, mock_parse):
        """Test main with general exception."""
        mock_parse.side_effect = Exception("Unexpected error")
        
        result = main(["--input", "test.jpg", "--to", "png"])
        
        assert result == 1
    
    @patch('src.img_convertor.cli.parse_args')
    @patch('src.img_convertor.cli.validate_args')
    @patch('src.img_convertor.cli.setup_logging')
    @patch('src.img_convertor.cli.create_job_config')
    @patch('src.img_convertor.cli.process_batch')
    def test_main_dry_run(self, mock_process_batch, mock_create_config,
                         mock_setup_logging, mock_validate, mock_parse):
        """Test main with dry run mode."""
        mock_args = MagicMock()
        mock_args.quiet = False
        mock_args.dry_run = True
        mock_parse.return_value = mock_args
        
        mock_config = MagicMock()
        mock_config.dry_run = True
        mock_create_config.return_value = mock_config
        
        # Mock discover_inputs for dry run
        with patch('src.img_convertor.cli.discover_inputs') as mock_discover:
            mock_discover.return_value = [Path("test.jpg"), Path("test2.png")]
            
            result = main(["--input", "test.jpg", "--to", "png", "--dry-run"])
            
            assert result == 0
            mock_process_batch.assert_not_called()
    
    @patch('src.img_convertor.cli.parse_args')
    @patch('src.img_convertor.cli.validate_args')
    @patch('src.img_convertor.cli.setup_logging')
    @patch('src.img_convertor.cli.create_job_config')
    @patch('src.img_convertor.cli.process_batch')
    def test_main_no_files_processed(self, mock_process_batch, mock_create_config,
                                   mock_setup_logging, mock_validate, mock_parse):
        """Test main when no files are processed."""
        mock_args = MagicMock()
        mock_args.quiet = False
        mock_parse.return_value = mock_args
        
        mock_config = MagicMock()
        mock_create_config.return_value = mock_config
        
        mock_process_batch.return_value = []
        
        result = main(["--input", "test.jpg", "--to", "png"])
        
        assert result == 0
