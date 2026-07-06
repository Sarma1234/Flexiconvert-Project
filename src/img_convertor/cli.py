"""Command-line interface for image conversion."""

import argparse
import sys
from pathlib import Path
from typing import List

from .core.models import JobConfig, ResizeMode, MetadataMode
from .core.processor import process_batch
from .core.utils import setup_logging


def parse_args(args: List[str]) -> argparse.Namespace:
    """Parse command line arguments.
    
    Args:
        args: Command line arguments
        
    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description="Convert, resize, and compress images in batch",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert JPG to WEBP with quality 80
  imgc --input photo.jpg --to webp --quality 80

  # Resize images to fit within 1920x1080
  imgc --input ./photos --recursive --to jpg --resize fit --width 1920 --height 1080

  # Scale images to 50% of original size
  imgc --input image.png --to png --resize percent --percent 50

  # Convert with exact dimensions, strip metadata
  imgc --input photo.jpg --to webp --resize exact --width 800 --height 600 --metadata strip

  # Dry run to see what would be processed
  imgc --input ./photos --recursive --to jpg --dry-run
        """
    )
    
    # Input arguments
    parser.add_argument(
        "--input", "-i",
        nargs="+",
        required=True,
        type=Path,
        help="Input files or directories"
    )
    
    parser.add_argument(
        "--recursive", "-r",
        action="store_true",
        help="Search directories recursively"
    )
    
    # Output arguments
    parser.add_argument(
        "--out", "-o",
        type=Path,
        help="Output directory (defaults to <first_input>/converted)"
    )
    
    parser.add_argument(
        "--to", "-t",
        required=True,
        choices=["jpg", "png", "webp", "tiff"],
        help="Target format"
    )
    
    # Quality and compression
    parser.add_argument(
        "--quality", "-q",
        type=int,
        default=85,
        choices=range(1, 101),
        metavar="1-100",
        help="Quality setting for JPEG/WEBP (default: 85)"
    )
    
    # Resize options
    resize_group = parser.add_argument_group("Resize Options")
    resize_group.add_argument(
        "--resize",
        choices=["none", "fit", "exact", "percent"],
        default="none",
        help="Resize mode (default: none)"
    )
    
    resize_group.add_argument(
        "--width", "-w",
        type=int,
        help="Target width (for fit/exact modes)"
    )
    
    resize_group.add_argument(
        "--height", "-h",
        type=int,
        help="Target height (for fit/exact modes)"
    )
    
    resize_group.add_argument(
        "--percent",
        type=int,
        choices=range(1, 501),
        metavar="1-500",
        help="Scale percentage (for percent mode)"
    )
    
    resize_group.add_argument(
        "--no-keep-aspect",
        action="store_true",
        help="Don't keep aspect ratio (for exact mode)"
    )
    
    # Metadata options
    parser.add_argument(
        "--metadata",
        choices=["preserve", "strip"],
        default="preserve",
        help="Metadata handling (default: preserve)"
    )
    
    # Other options
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing files"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be processed without writing files"
    )
    
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Reduce output verbosity"
    )
    
    return parser.parse_args(args)


def validate_args(args: argparse.Namespace) -> None:
    """Validate parsed arguments.
    
    Args:
        args: Parsed arguments
        
    Raises:
        ValueError: If arguments are invalid
    """
    # Validate resize mode requirements
    if args.resize == "exact":
        if args.width is None or args.height is None:
            raise ValueError("Width and height required for exact resize mode")
    
    elif args.resize == "fit":
        if args.width is None and args.height is None:
            raise ValueError("At least width or height required for fit resize mode")
    
    elif args.resize == "percent":
        if args.percent is None:
            raise ValueError("Percent required for percent resize mode")
    
    # Validate quality for non-compressed formats
    if args.to in ["png", "tiff"] and args.quality != 85:
        print("Warning: Quality setting ignored for PNG/TIFF formats", file=sys.stderr)


def create_job_config(args: argparse.Namespace) -> JobConfig:
    """Create JobConfig from parsed arguments.
    
    Args:
        args: Parsed arguments
        
    Returns:
        Job configuration
    """
    # Determine output directory
    if args.out:
        output_dir = args.out
    else:
        # Default to <first_input>/converted
        first_input = args.input[0]
        if first_input.is_file():
            output_dir = first_input.parent / "converted"
        else:
            output_dir = first_input / "converted"
    
    # Map resize mode
    resize_mode_map = {
        "none": ResizeMode.NONE,
        "fit": ResizeMode.FIT,
        "exact": ResizeMode.EXACT,
        "percent": ResizeMode.PERCENT,
    }
    
    # Map metadata mode
    metadata_mode_map = {
        "preserve": MetadataMode.PRESERVE,
        "strip": MetadataMode.STRIP,
    }
    
    return JobConfig(
        input_paths=args.input,
        output_dir=output_dir,
        target_format=args.to,
        quality=args.quality,
        resize_mode=resize_mode_map[args.resize],
        width=args.width,
        height=args.height,
        percent=args.percent,
        keep_aspect=not args.no_keep_aspect,
        metadata_mode=metadata_mode_map[args.metadata],
        recursive=args.recursive,
        overwrite=args.overwrite,
        dry_run=args.dry_run,
        quiet=args.quiet,
    )


def main(args: List[str] = None) -> int:
    """Main CLI entry point.
    
    Args:
        args: Command line arguments (defaults to sys.argv[1:])
        
    Returns:
        Exit code (0 for success, 1 for error)
    """
    if args is None:
        args = sys.argv[1:]
    
    try:
        # Parse arguments
        parsed_args = parse_args(args)
        
        # Validate arguments
        validate_args(parsed_args)
        
        # Set up logging
        logger = setup_logging(quiet=parsed_args.quiet)
        
        # Create job configuration
        config = create_job_config(parsed_args)
        
        # Log configuration
        if not config.quiet:
            logger.info(f"Input paths: {[str(p) for p in config.input_paths]}")
            logger.info(f"Output directory: {config.output_dir}")
            logger.info(f"Target format: {config.target_format}")
            logger.info(f"Quality: {config.quality}")
            logger.info(f"Resize mode: {config.resize_mode.value}")
            if config.width and config.height:
                logger.info(f"Target dimensions: {config.width}x{config.height}")
            if config.percent:
                logger.info(f"Scale percent: {config.percent}%")
            logger.info(f"Keep aspect ratio: {config.keep_aspect}")
            logger.info(f"Metadata mode: {config.metadata_mode.value}")
            logger.info(f"Recursive: {config.recursive}")
            logger.info(f"Overwrite: {config.overwrite}")
            logger.info(f"Dry run: {config.dry_run}")
        
        # Handle dry run
        if config.dry_run:
            from .core.processor import discover_inputs
            input_files = discover_inputs(config.input_paths, config.recursive)
            
            if not input_files:
                logger.warning("No supported image files found")
                return 0
            
            logger.info(f"Would process {len(input_files)} files:")
            for file_path in input_files:
                logger.info(f"  {file_path}")
            
            return 0
        
        # Process files
        results = process_batch(config)
        
        # Determine exit code
        if not results:
            logger.warning("No files were processed")
            return 0
        
        successful = sum(1 for r in results if r.success)
        failed = len(results) - successful
        
        if failed > 0:
            logger.error(f"Failed to process {failed} files")
            return 1
        
        return 0
    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        return 1
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
