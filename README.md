# Color-by-Number Puzzle Generator

A powerful Python-based puzzle generator that converts any image into a color-by-number puzzle using advanced image processing and graph coloring algorithms. Perfect for creating puzzles for coloring book games, especially those built with Unity for mobile platforms.

## Features

- **Smart Image Processing**: Automatically resizes, quantizes colors, and reduces noise
- **Advanced Segmentation**: Uses SLIC superpixels for natural region boundaries  
- **Optimal Coloring**: Implements graph coloring algorithms to minimize colors needed
- **Mobile-Friendly**: Configurable region sizes and complexity for touch interfaces
- **Unity-Ready Outputs**: PNG images and JSON metadata compatible with Unity
- **Flexible Configuration**: Customizable parameters for different puzzle styles

## Quick Start

1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

2. **Run with Default Settings**
```bash
python puzzle_generator.py input_image.jpg
```

3. **Try the Demo**
```bash
python demo.py
```

## Output Files

The generator creates three files for each puzzle:

- **`*_puzzle.png`**: The main puzzle image with numbered regions and outlines
- **`*_palette.png`**: Visual color palette showing all colors used  
- **`*_metadata.json`**: Complete metadata including region mappings and RGB values

## Configuration Options

| Parameter | Default | Description |
|-----------|---------|-------------|
| `max_size` | 800 | Maximum image dimension (pixels) |
| `num_segments` | 300 | Target number of regions |
| `min_region_size` | 50 | Minimum region size (pixels) |
| `num_quantize_colors` | 15 | Colors for K-means quantization |

## Usage Examples

### Command Line
```bash
# Basic usage
python puzzle_generator.py input_image.jpg

# Custom output directory
python puzzle_generator.py input_image.jpg -o my_puzzles

# High detail puzzle
python puzzle_generator.py input_image.jpg --segments 500 --max-size 1000

# Mobile-friendly puzzle  
python puzzle_generator.py input_image.jpg --segments 150 --min-region-size 60
```

### Python API
```python
from puzzle_generator import PuzzleGenerator

# Create generator
generator = PuzzleGenerator(
    max_size=800,
    num_segments=300,
    min_region_size=50
)

# Generate puzzle
result = generator.generate_puzzle("input.jpg", "output_folder")

if result["success"]:
    print(f"Created puzzle with {result['stats']['colors_used']} colors!")
    print(f"Files saved: {result['puzzle_image']}")
else:
    print(f"Error: {result['error']}")
```

## Unity Integration

### Loading Generated Assets

```csharp
// Load puzzle texture
Texture2D puzzleTexture = Resources.Load<Texture2D>("puzzle_image");

// Load metadata
string metadataJson = Resources.Load<TextAsset>("puzzle_metadata").text;
PuzzleData puzzle = JsonUtility.FromJson<PuzzleData>(metadataJson);

// Access color palette
foreach(var color in puzzle.color_palette) 
{
    int colorNumber = int.Parse(color.Key);
    Color32 rgb = new Color32(
        (byte)color.Value.rgb[0], 
        (byte)color.Value.rgb[1], 
        (byte)color.Value.rgb[2], 
        255
    );
}
```

### Unity Data Classes

```csharp
[System.Serializable]
public class PuzzleData
{
    public PuzzleInfo puzzle_info;
    public Dictionary<string, ColorInfo> color_palette;
    public Dictionary<string, RegionInfo> region_mappings;
}

[System.Serializable]
public class ColorInfo
{
    public int[] rgb;
    public string hex;
}

[System.Serializable]
public class RegionInfo  
{
    public int color_number;
    public int[] rgb_color;
}

[System.Serializable]
public class PuzzleInfo
{
    public int total_regions;
    public int colors_used;
    public string segmentation_method;
    public string coloring_algorithm;
}
```

## Algorithm Details

### 1. Image Preprocessing
- Resizes images while maintaining aspect ratio
- Applies K-means color quantization to reduce complexity
- Uses bilateral filtering to reduce noise while preserving edges

### 2. Image Segmentation  
- SLIC (Simple Linear Iterative Clustering) superpixels for natural boundaries
- Removes regions smaller than threshold to avoid tiny areas
- Re-labels regions for consecutive numbering

### 3. Graph Construction
- Treats each region as a graph node
- Connects adjacent regions with edges
- Uses efficient boundary detection for adjacency

### 4. Graph Coloring
- Applies greedy coloring with "largest-first" strategy
- Ensures no adjacent regions share the same color
- Generates additional colors using HSV space if needed

### 5. Output Generation
- Creates outlined puzzle image with region numbers
- Generates visual color palette
- Exports comprehensive JSON metadata

## Performance

- **Typical Processing Time**: 5-15 seconds per image
- **Memory Usage**: ~200-500MB during processing  
- **Recommended Input Size**: 500x500 to 1024x1024 pixels
- **Output Complexity**: 100-500 regions, 4-20 colors

## Configuration Presets

### Mobile-Friendly
```python
generator = PuzzleGenerator(
    max_size=500,
    num_segments=150,
    min_region_size=60,
    num_quantize_colors=8
)
```

### High Detail
```python  
generator = PuzzleGenerator(
    max_size=1000,
    num_segments=500,
    min_region_size=25,
    num_quantize_colors=20
)
```

### Simple/Kids
```python
generator = PuzzleGenerator(
    max_size=400,
    num_segments=100,
    min_region_size=80,
    num_quantize_colors=6
)
```

## Technical Requirements

- **Python**: 3.7+
- **Dependencies**: OpenCV, scikit-image, scikit-learn, NetworkX, Pillow
- **Memory**: 2GB+ RAM recommended
- **Platform**: Windows, macOS, Linux

## Troubleshooting

### Common Issues

**"Could not load image"**
- Check file path and format (JPG, PNG supported)
- Ensure image is not corrupted

**"Too many colors"**  
- Reduce `num_quantize_colors` parameter
- Increase `min_region_size` to merge small regions

**"Processing too slow"**
- Reduce `max_size` and `num_segments`
- Use simpler input images

**"Regions too small for mobile"**
- Increase `min_region_size` parameter
- Reduce `num_segments` for larger regions

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is open source and available under the MIT License.
