"""Image Converter - A Python tool for batch image conversion and processing."""

__version__ = "1.0.0"
__author__ = "Image Converter Team"

from .core.models import JobConfig, ResizeMode, Result
from .core.processor import process_file, discover_inputs, plan_outputs

__all__ = [
    "JobConfig",
    "ResizeMode", 
    "Result",
    "process_file",
    "discover_inputs",
    "plan_outputs",
]
