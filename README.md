# Image Converter (img-convertor)

A powerful Python tool for batch image conversion, resizing, and compression with both command-line interface (CLI) and graphical user interface (GUI).

## Features

- **Multiple Formats**: Convert between JPG, PNG, WebP, TIFF, and BMP
- **Batch Processing**: Process multiple files or entire directories
- **Resize Options**: 
  - Fit within dimensions (preserve aspect ratio)
  - Exact dimensions (with or without aspect ratio preservation)
  - Percentage scaling
- **Quality Control**: Adjustable quality settings for JPEG/WebP
- **Metadata Handling**: Preserve or strip EXIF data
- **Recursive Processing**: Process subdirectories
- **Progress Tracking**: Real-time progress bars and status updates
- **Cross-Platform**: Works on Windows, macOS, and Linux

## Installation

### Prerequisites

- Python 3.11 or higher
- pip (Python package installer)

### Install from Source

1. Clone or download this repository
2. Navigate to the project directory
3. Install in development mode:

```bash
pip install -e .
```

### Install with EXIF Support (Optional)

For enhanced EXIF metadata handling:

```bash
pip install -e .[exif]
```

### Install Development Dependencies

For testing and development:

```bash
pip install -e .[dev]
```

## Usage

### Command Line Interface (CLI)

The CLI tool is available as `imgc` after installation.

#### Basic Usage

```bash
# Convert a single file
imgc --input photo.jpg --to png

# Convert multiple files
imgc --input photo1.jpg photo2.png --to webp

# Convert entire directory
imgc --input ./photos --recursive --to jpg
```

#### Resize Options

```bash
# Fit within 1920x1080 (preserve aspect ratio)
imgc --input photo.jpg --to jpg --resize fit --width 1920 --height 1080

# Exact dimensions (stretch if needed)
imgc --input photo.jpg --to png --resize exact --width 800 --height 600 --no-keep-aspect

# Scale to 50% of original size
imgc --input photo.jpg --to webp --resize percent --percent 50
```

#### Quality and Metadata

```bash
# High quality JPEG with metadata preservation
imgc --input photo.png --to jpg --quality 95 --metadata preserve

# Compressed WebP with metadata stripped
imgc --input photo.jpg --to webp --quality 80 --metadata strip
```

#### Advanced Options

```bash
# Custom output directory
imgc --input ./photos --out ./converted --to png

# Overwrite existing files
imgc --input photo.jpg --to png --overwrite

# Dry run (see what would be processed)
imgc --input ./photos --recursive --to jpg --dry-run

# Quiet mode (minimal output)
imgc --input photo.jpg --to png --quiet
```

#### Complete Example

```bash
# Convert all photos in directory to WebP, resize to fit 1920x1080, 
# quality 85, strip metadata, recursive processing
imgc --input ./vacation_photos --recursive --to webp --quality 85 \
     --resize fit --width 1920 --height 1080 --metadata strip \
     --out ./optimized_photos
```

### Graphical User Interface (GUI)

Launch the GUI application:

```bash
python -m img_convertor.gui
```

Or if installed with GUI scripts:

```bash
img-convertor-gui
```

#### GUI Features

- **File Management**: Add files/folders, clear queue, remove selected items
- **Settings Panel**: Configure format, quality, resize options, metadata handling
- **Progress Tracking**: Real-time progress bar and status updates
- **Results View**: Detailed conversion results with file sizes and timing
- **Output Management**: Open output folder directly from results

## Supported Formats

### Input Formats
- JPEG (.jpg, .jpeg)
- PNG (.png)
- WebP (.webp)
- TIFF (.tiff, .tif)
- BMP (.bmp)

### Output Formats
- JPEG (.jpg) - Quality control, no transparency
- PNG (.png) - Lossless, supports transparency
- WebP (.webp) - Modern format, quality control, transparency support
- TIFF (.tiff) - High quality, metadata support

## Configuration

### Log Files

Logs are automatically saved to platform-specific locations:

- **Windows**: `%APPDATA%/img-convertor/logs/`
- **macOS**: `~/Library/Logs/img-convertor/`
- **Linux**: `~/.local/share/img-convertor/logs/`

### Default Settings

- **Quality**: 85 (for JPEG/WebP)
- **Metadata**: Preserve (when possible)
- **Resize**: None (original size)
- **Output Directory**: `<input_directory>/converted`

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/img_convertor

# Run specific test file
pytest tests/test_processor.py
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

### Building Standalone Executables

#### Windows

```bash
# Install PyInstaller
pip install pyinstaller

# Build GUI executable
pyinstaller --name ImageConverter --windowed --icon assets/app_icon.png src/img_convertor/gui.py

# Build CLI executable
pyinstaller --name imgc --onefile src/img_convertor/cli.py
```

#### macOS

```bash
# Build GUI app
pyinstaller --name ImageConverter --windowed --icon assets/app_icon.png src/img_convertor/gui.py

# Build CLI executable
pyinstaller --name imgc --onefile src/img_convertor/cli.py
```

#### Linux

```bash
# Build GUI executable
pyinstaller --name image-converter --windowed --icon assets/app_icon.png src/img_convertor/gui.py

# Build CLI executable
pyinstaller --name imgc --onefile src/img_convertor/cli.py
```

## Troubleshooting

### Common Issues

#### "Cannot write file" Error
- **Cause**: Insufficient permissions or disk space
- **Solution**: Check file permissions and available disk space
- **Alternative**: Use `--out` to specify a different output directory

#### "Unknown format" Error
- **Cause**: Unsupported file format or corrupted file
- **Solution**: Verify the file is a supported image format
- **Check**: Use `--dry-run` to see which files would be processed

#### "Pillow not built with WEBP" Error
- **Cause**: Pillow installation missing WebP support
- **Solution**: Reinstall Pillow with WebP support:
  ```bash
  pip uninstall Pillow
  pip install Pillow --force-reinstall
  ```

#### GUI Not Responding During Processing
- **Cause**: Large files or many files being processed
- **Solution**: Processing runs in background thread, wait for completion
- **Note**: Progress bar and status updates should continue working

#### EXIF Metadata Not Preserved
- **Cause**: `piexif` library not installed or target format doesn't support EXIF
- **Solution**: Install with EXIF support: `pip install -e .[exif]`
- **Note**: Only JPEG and TIFF fully support EXIF metadata

### Performance Tips

- **Large Batches**: Use `--quiet` mode for faster processing
- **Memory Usage**: Process files in smaller batches for very large directories
- **Quality vs Size**: Lower quality settings (60-80) for web optimization
- **Format Choice**: WebP typically provides best compression for web use

### Platform-Specific Notes

#### Windows
- File paths with spaces work correctly
- Drag-and-drop support in GUI
- Logs stored in `%APPDATA%`

#### macOS
- Native file dialogs in GUI
- Logs stored in `~/Library/Logs`
- May need to grant accessibility permissions for drag-and-drop

#### Linux
- Requires tkinter (usually included with Python)
- Logs stored in `~/.local/share`
- Drag-and-drop may require additional setup

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- **Pillow**: Image processing library
- **piexif**: EXIF metadata handling
- **Tkinter**: GUI framework
- **pytest**: Testing framework

## Screenshots

*[Screenshots will be added here showing the GUI interface]*

---

For more information, see the inline documentation in the source code or run:

```bash
imgc --help
```
