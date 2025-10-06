# Ultima VII Sprite Exporter

A professional Python package for viewing and exporting sprites from Ultima VII game files.

## Package Structure

```
sprite_exporter/
├── __init__.py              # Package initializer
├── ultima_sprite_viewer.py  # Main GUI application
├── vga_file.py             # Fast VGA file reader (lazy loading)
├── sprite_exporter.py      # Core sprite export functionality
├── extractor.py            # Shape extraction logic
└── README.md               # This file
```

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### Running the Application

```bash
python run_ultima_sprite_viewer.py
```

## Features

- **🎮 Game Support**: Both Ultima VII: The Black Gate and Serpent Isle
- **👀 Visual Browsing**: Grid layout with shape names
- **🖼️ Frame Viewer**: View all frames (0-31) of selected shapes
- **📤 Flexible Export**: All sprites, tiles only, or shapes only
- **🔍 2x Upscaling**: Optional upscaling for better visibility
- **📝 Shape Names**: Optional automatic loading from TEXT.FLX

## Usage

1. **Select Game Type**: Choose Black Gate (1024 shapes) or Serpent Isle (1132 shapes)
2. **Load Files**: Select SHAPES.VGA, PALETTES.FLX, and optionally TEXT.FLX
3. **Browse**: Click "Load Sprites" to view all sprites in a grid
4. **View Frames**: Click any sprite to see its frames in the right panel
5. **Export**: Choose export options and output folder, then click "Export Selected"

## Export Options

- **Export All**: All sprites and frames
- **Export Tiles Only (0-149)**: Only tile sprites
- **Export Shapes Only (150+)**: Only object/character sprites
- **2x Upscaling**: Doubles image size for better visibility

## File Naming

Exported files follow the format: `shape_XXXX_YY_name.png`

- `XXXX` = 4-digit shape ID (zero-padded)
- `YY` = 2-digit frame number (zero-padded)  
- `name` = Shape name from TEXT.FLX (only included if TEXT.FLX is provided)

Examples: 
- With TEXT.FLX: `shape_0150_00_gangplank.png`
- Without TEXT.FLX: `shape_0150_00.png`

## Dependencies

- **PyQt5**: GUI framework
- **Pillow (PIL)**: Image processing
- **NumPy**: Pixel data handling

## Legal Notice

This tool works with Ultima VII game files (SHAPES.VGA, PALETTES.FLX, TEXT.FLX). These files are proprietary and copyrighted by Electronic Arts Inc. This tool does NOT include or distribute any copyrighted game files. Users must own legitimate copies of Ultima VII.

## License

MIT License

## Developer

Developed by UrAnt
