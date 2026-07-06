"""Data models for image conversion configuration and results."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import List, Optional


class ResizeMode(Enum):
    """Resize modes for image processing."""
    NONE = "none"
    FIT = "fit"  # Fit within dimensions, preserve aspect
    EXACT = "exact"  # Exact dimensions, optionally preserve aspect
    PERCENT = "percent"  # Scale by percentage


class MetadataMode(Enum):
    """Metadata handling modes."""
    PRESERVE = "preserve"
    STRIP = "strip"


@dataclass
class JobConfig:
    """Configuration for image conversion jobs."""
    input_paths: List[Path]
    output_dir: Path
    target_format: str
    quality: int = 85
    resize_mode: ResizeMode = ResizeMode.NONE
    width: Optional[int] = None
    height: Optional[int] = None
    percent: Optional[int] = None
    keep_aspect: bool = True
    metadata_mode: MetadataMode = MetadataMode.PRESERVE
    recursive: bool = False
    overwrite: bool = False
    dry_run: bool = False
    quiet: bool = False

    def __post_init__(self) -> None:
        """Validate configuration after initialization."""
        if self.quality < 1 or self.quality > 100:
            raise ValueError("Quality must be between 1 and 100")
        
        if self.resize_mode == ResizeMode.EXACT:
            if self.width is None or self.height is None:
                raise ValueError("Width and height required for exact resize mode")
        
        elif self.resize_mode == ResizeMode.FIT:
            if self.width is None and self.height is None:
                raise ValueError("At least width or height required for fit resize mode")
        
        elif self.resize_mode == ResizeMode.PERCENT:
            if self.percent is None or self.percent < 1 or self.percent > 500:
                raise ValueError("Percent must be between 1 and 500")


@dataclass
class Result:
    """Result of processing a single image file."""
    input_path: Path
    output_path: Optional[Path]
    success: bool
    message: Optional[str] = None
    original_size: Optional[int] = None
    new_size: Optional[int] = None
    processing_time: Optional[float] = None

    def __post_init__(self) -> None:
        """Ensure output_path is None if processing failed."""
        if not self.success:
            self.output_path = None
