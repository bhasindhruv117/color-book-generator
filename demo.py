"""
Demo script for the Color-by-Number Puzzle Generator
This script demonstrates how to use the puzzle generator with different settings.
"""

import os
import time
from puzzle_generator import PuzzleGenerator


def run_demo():
    """Run demonstration of the puzzle generator with different configurations."""
    
    print("=== Color-by-Number Puzzle Generator Demo ===\n")
    
    # Check if we have sample images, if not create a simple test image
    sample_dir = "sample_images"
    os.makedirs(sample_dir, exist_ok=True)
    
    # Create a simple test image if no samples exist
    test_image_path = os.path.join(sample_dir, "test_image.png")
    if not os.path.exists(test_image_path):
        create_test_image(test_image_path)
    
    # Demo configurations
    configs = [
        {
            "name": "Basic Configuration",
            "params": {
                "max_size": 600,
                "num_segments": 200,
                "min_region_size": 40,
                "num_quantize_colors": 12
            }
        },
        {
            "name": "High Detail Configuration", 
            "params": {
                "max_size": 800,
                "num_segments": 400,
                "min_region_size": 25,
                "num_quantize_colors": 20
            }
        },
        {
            "name": "Mobile-Friendly Configuration",
            "params": {
                "max_size": 500,
                "num_segments": 150,
                "min_region_size": 60,
                "num_quantize_colors": 8
            }
        }
    ]
    
    # Run demos for each configuration
    for i, config in enumerate(configs):
        print(f"\n{'='*50}")
        print(f"Demo {i+1}: {config['name']}")
        print(f"{'='*50}")
        
        # Create generator with configuration
        generator = PuzzleGenerator(**config['params'])
        
        # Set output directory
        output_dir = f"demo_output_{i+1}_{config['name'].lower().replace(' ', '_')}"
        
        # Generate puzzle
        start_time = time.time()
        result = generator.generate_puzzle(test_image_path, output_dir)
        end_time = time.time()
        
        if result["success"]:
            print(f"\n✅ Success! Processing time: {end_time - start_time:.2f} seconds")
            print(f"📊 Statistics:")
            print(f"   - Regions: {result['stats']['regions']}")
            print(f"   - Colors: {result['stats']['colors_used']}")
            print(f"   - Image size: {result['stats']['image_size']}")
            print(f"📁 Output files:")
            print(f"   - Puzzle: {result['puzzle_image']}")
            print(f"   - Palette: {result['palette_image']}")
            print(f"   - Metadata: {result['metadata_file']}")
        else:
            print(f"❌ Failed: {result['error']}")


def create_test_image(output_path: str):
    """Create a simple test image for demonstration."""
    try:
        from PIL import Image, ImageDraw
        import random
        
        print(f"Creating test image: {output_path}")
        
        # Create a colorful test image with geometric shapes
        width, height = 400, 300
        img = Image.new('RGB', (width, height), 'white')
        draw = ImageDraw.Draw(img)
        
        # Define some colors
        colors = [
            (255, 0, 0),     # Red
            (0, 255, 0),     # Green  
            (0, 0, 255),     # Blue
            (255, 255, 0),   # Yellow
            (255, 165, 0),   # Orange
            (128, 0, 128),   # Purple
            (255, 192, 203), # Pink
            (0, 255, 255),   # Cyan
        ]
        
        # Draw some geometric shapes
        shapes = [
            # Rectangles
            [(50, 50, 150, 100), colors[0]],
            [(200, 60, 300, 120), colors[1]],
            [(80, 150, 180, 220), colors[2]],
            [(250, 180, 350, 250), colors[3]],
            
            # Circles (using ellipse)
            [(120, 80, 180, 140), colors[4]],
            [(300, 40, 350, 90), colors[5]],
            [(40, 200, 100, 260), colors[6]],
            [(280, 120, 340, 180), colors[7]],
        ]
        
        # Draw rectangles
        for i in range(0, 4):
            coords, color = shapes[i]
            draw.rectangle(coords, fill=color)
        
        # Draw circles  
        for i in range(4, 8):
            coords, color = shapes[i]
            draw.ellipse(coords, fill=color)
        
        # Add some random lines for complexity
        for _ in range(10):
            x1, y1 = random.randint(0, width), random.randint(0, height)
            x2, y2 = random.randint(0, width), random.randint(0, height)
            color = random.choice(colors)
            draw.line([(x1, y1), (x2, y2)], fill=color, width=3)
        
        img.save(output_path)
        print(f"✅ Test image created successfully!")
        
    except ImportError:
        print("❌ PIL not available for creating test image")
        print("Please provide your own test image in the sample_images directory")


def show_usage_examples():
    """Show different ways to use the puzzle generator."""
    print("\n" + "="*60)
    print("USAGE EXAMPLES")
    print("="*60)
    
    examples = [
        {
            "title": "Command Line Usage",
            "code": """# Basic usage
python puzzle_generator.py input_image.jpg

# With custom settings
python puzzle_generator.py input_image.jpg -o my_output --segments 500 --max-size 1000

# Mobile-friendly puzzle
python puzzle_generator.py input_image.jpg --segments 150 --min-region-size 60 --colors 8"""
        },
        {
            "title": "Python API Usage",
            "code": """from puzzle_generator import PuzzleGenerator

# Create generator with custom settings
generator = PuzzleGenerator(
    max_size=800,
    num_segments=300,
    min_region_size=50,
    num_quantize_colors=15
)

# Generate puzzle
result = generator.generate_puzzle("input_image.jpg", "output_folder")

if result["success"]:
    print(f"Puzzle created with {result['stats']['colors_used']} colors!")
else:
    print(f"Error: {result['error']}")"""
        },
        {
            "title": "Unity Integration",
            "code": """// In Unity C#, load the generated files:

// Load puzzle texture
Texture2D puzzleTexture = Resources.Load<Texture2D>("puzzle_image");

// Load metadata JSON
string metadataJson = Resources.Load<TextAsset>("metadata").text;
PuzzleMetadata metadata = JsonUtility.FromJson<PuzzleMetadata>(metadataJson);

// Use the color palette and region mappings for gameplay"""
        }
    ]
    
    for example in examples:
        print(f"\n{example['title']}:")
        print("-" * len(example['title']))
        print(example['code'])


if __name__ == "__main__":
    run_demo()
    show_usage_examples()
    
    print(f"\n{'='*60}")
    print("Demo completed! Check the demo_output_* folders for results.")
    print("You can now use your own images with the puzzle generator!")
    print(f"{'='*60}")
