"""
Color-by-Number Puzzle Generator
Creates color-by-number puzzles from input images using graph coloring algorithms.
"""

import cv2
import numpy as np
import json
import os
from typing import Tuple, Dict, List, Optional
from sklearn.cluster import KMeans
from skimage.segmentation import slic, mark_boundaries
from skimage.measure import label, regionprops
from skimage.morphology import remove_small_objects
from scipy.ndimage import binary_dilation
import networkx as nx
from PIL import Image, ImageDraw, ImageFont
import matplotlib.pyplot as plt


class PuzzleGenerator:
    """Main class for generating color-by-number puzzles from images."""
    
    def __init__(self, max_size: int = 800, num_segments: int = 300, 
                 min_region_size: int = 50, num_quantize_colors: int = 15):
        """
        Initialize the puzzle generator with configuration parameters.
        
        Args:
            max_size: Maximum dimension for resizing input images
            num_segments: Target number of segments for SLIC algorithm
            min_region_size: Minimum size of regions to keep (smaller ones merged)
            num_quantize_colors: Number of colors for K-means quantization
        """
        self.max_size = max_size
        self.num_segments = num_segments
        self.min_region_size = min_region_size
        self.num_quantize_colors = num_quantize_colors
        
        # Default color palette (expandable)
        self.base_palette = [
            (255, 0, 0),     # Red
            (0, 255, 0),     # Green
            (0, 0, 255),     # Blue
            (255, 255, 0),   # Yellow
            (255, 165, 0),   # Orange
            (128, 0, 128),   # Purple
            (255, 192, 203), # Pink
            (165, 42, 42),   # Brown
            (0, 255, 255),   # Cyan
            (255, 20, 147),  # Deep Pink
            (0, 128, 0),     # Dark Green
            (75, 0, 130),    # Indigo
            (255, 215, 0),   # Gold
            (220, 20, 60),   # Crimson
            (32, 178, 170),  # Light Sea Green
            (255, 69, 0),    # Red Orange
            (138, 43, 226),  # Blue Violet
            (34, 139, 34),   # Forest Green
            (255, 105, 180), # Hot Pink
            (70, 130, 180),  # Steel Blue
        ]

    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Preprocess input image: resize, quantize colors, and reduce noise.
        
        Args:
            image_path: Path to input image file
            
        Returns:
            Preprocessed image as numpy array
        """
        print(f"Preprocessing image: {image_path}")
        
        # Load and resize image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not load image: {image_path}")
            
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        height, width = img.shape[:2]
        
        if max(height, width) > self.max_size:
            scale = self.max_size / max(height, width)
            new_width = int(width * scale)
            new_height = int(height * scale)
            img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
            print(f"Resized from {width}x{height} to {new_width}x{new_height}")
        
        # Apply color quantization using K-means
        print(f"Applying color quantization with {self.num_quantize_colors} colors")
        pixels = img.reshape(-1, 3)
        kmeans = KMeans(n_clusters=self.num_quantize_colors, random_state=42, n_init=10)
        kmeans.fit(pixels)
        quantized = kmeans.cluster_centers_[kmeans.labels_].reshape(img.shape).astype(np.uint8)
        
        # Apply bilateral filter to reduce noise while preserving edges
        blurred = cv2.bilateralFilter(quantized, d=9, sigmaColor=75, sigmaSpace=75)
        
        return blurred

    def segment_image(self, img: np.ndarray) -> Tuple[np.ndarray, List]:
        """
        Segment image into regions using SLIC superpixels.
        
        Args:
            img: Preprocessed image
            
        Returns:
            Tuple of (labeled regions array, region properties list)
        """
        print(f"Segmenting image into ~{self.num_segments} regions")
        
        # Use SLIC to create superpixels
        segments = slic(img, n_segments=self.num_segments, compactness=10, 
                       sigma=1, start_label=1)
        
        # Remove small regions
        segments_cleaned = remove_small_objects(segments, min_size=self.min_region_size)
        
        # Re-label to ensure consecutive labels
        labeled = label(segments_cleaned)
        regions = regionprops(labeled)
        
        print(f"Created {len(regions)} regions after cleanup")
        return labeled, regions

    def build_adjacency_graph(self, labeled: np.ndarray) -> nx.Graph:
        """
        Build adjacency graph where regions are nodes and edges connect adjacent regions.
        
        Args:
            labeled: Labeled region array
            
        Returns:
            NetworkX graph representing region adjacencies
        """
        print("Building adjacency graph")
        
        G = nx.Graph()
        unique_labels = np.unique(labeled)
        unique_labels = unique_labels[unique_labels > 0]  # Remove background
        
        # Add all regions as nodes
        for label_val in unique_labels:
            G.add_node(label_val)
        
        # Find adjacent regions
        height, width = labeled.shape
        for i in range(height - 1):
            for j in range(width - 1):
                current = labeled[i, j]
                if current == 0:  # Skip background
                    continue
                    
                # Check right and down neighbors
                neighbors = []
                if j < width - 1:
                    neighbors.append(labeled[i, j + 1])
                if i < height - 1:
                    neighbors.append(labeled[i + 1, j])
                
                for neighbor in neighbors:
                    if neighbor != 0 and neighbor != current:
                        G.add_edge(current, neighbor)
        
        print(f"Graph has {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
        return G

    def extract_region_colors(self, original_img: np.ndarray, labeled: np.ndarray, regions: List) -> Dict[int, Tuple[int, int, int]]:
        """
        Extract average color for each region from the original image.
        
        Args:
            original_img: Original preprocessed image
            labeled: Labeled regions array
            regions: List of region properties
            
        Returns:
            Dictionary mapping region IDs to their average RGB colors
        """
        print("Extracting region colors from original image")
        
        region_colors = {}
        for region in regions:
            # Get mask for this region
            mask = (labeled == region.label)
            
            # Extract pixels belonging to this region
            region_pixels = original_img[mask]
            
            # Calculate average color for this region
            if len(region_pixels) > 0:
                avg_color = np.mean(region_pixels, axis=0).astype(int)
                region_colors[region.label] = tuple(avg_color)
            else:
                # Fallback for empty regions
                region_colors[region.label] = (128, 128, 128)
        
        print(f"Extracted colors for {len(region_colors)} regions")
        return region_colors

    def color_graph(self, G: nx.Graph, original_img: np.ndarray, labeled: np.ndarray, regions: List) -> Tuple[Dict[int, int], int, Dict[int, Tuple[int, int, int]], Dict[int, Tuple[int, int, int]]]:
        """
        Apply graph coloring to determine minimum colors needed while preserving visual similarity.
        
        Args:
            G: Adjacency graph of regions
            original_img: Original preprocessed image
            labeled: Labeled regions array
            regions: List of region properties
            
        Returns:
            Tuple of (coloring dict, number of colors, region to palette mapping, region to original colors)
        """
        print("Applying graph coloring algorithm")
        
        # First, extract the actual colors from each region
        original_region_colors = self.extract_region_colors(original_img, labeled, regions)
        
        # Use greedy coloring with largest-first strategy
        coloring = nx.coloring.greedy_color(G, strategy='largest_first')
        num_colors = max(coloring.values()) + 1 if coloring else 0
        
        print(f"Minimum colors needed: {num_colors}")
        
        # Create palette colors (for the puzzle interface)
        palette_colors = {}
        for node, color_idx in coloring.items():
            if color_idx < len(self.base_palette):
                palette_colors[node] = self.base_palette[color_idx]
            else:
                # Generate additional colors if needed
                hue = (color_idx * 137.5) % 360  # Golden angle for color distribution
                rgb = self._hsv_to_rgb(hue, 0.8, 0.9)
                palette_colors[node] = rgb
        
        return coloring, num_colors, palette_colors, original_region_colors

    def _hsv_to_rgb(self, h: float, s: float, v: float) -> Tuple[int, int, int]:
        """Convert HSV to RGB color space."""
        h = h / 60.0
        c = v * s
        x = c * (1 - abs((h % 2) - 1))
        m = v - c
        
        if 0 <= h < 1:
            r, g, b = c, x, 0
        elif 1 <= h < 2:
            r, g, b = x, c, 0
        elif 2 <= h < 3:
            r, g, b = 0, c, x
        elif 3 <= h < 4:
            r, g, b = 0, x, c
        elif 4 <= h < 5:
            r, g, b = x, 0, c
        else:
            r, g, b = c, 0, x
        
        return (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))

    def generate_puzzle_image(self, original_img: np.ndarray, labeled: np.ndarray, 
                            coloring: Dict[int, int], regions: List, 
                            output_path: str) -> None:
        """
        Generate the final puzzle image with outlines and numbers.
        
        Args:
            original_img: Original preprocessed image
            labeled: Labeled regions array
            coloring: Region to color index mapping
            regions: List of region properties
            output_path: Path to save puzzle image
        """
        print("Generating puzzle image")
        
        # Create puzzle image with white background
        puzzle_img = np.ones_like(original_img) * 255
        
        # Add region boundaries
        boundaries = mark_boundaries(puzzle_img, labeled, color=(0, 0, 0), 
                                   mode='thick', background_label=0)
        boundaries = (boundaries * 255).astype(np.uint8)
        
        # Convert to PIL for text rendering
        pil_img = Image.fromarray(boundaries)
        draw = ImageDraw.Draw(pil_img)
        
        # Try to load a font, fall back to default if not available
        try:
            font_size = max(12, min(original_img.shape[:2]) // 50)
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            font = ImageFont.load_default()
        
        # Add numbers to region centroids
        for region in regions:
            if region.label in coloring:
                # Get centroid coordinates
                centroid_y, centroid_x = region.centroid
                centroid_x, centroid_y = int(centroid_x), int(centroid_y)
                
                # Get color number (1-based)
                color_num = coloring[region.label] + 1
                text = str(color_num)
                
                # Calculate text bounding box for centering
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                
                # Center text on region centroid
                text_x = centroid_x - text_width // 2
                text_y = centroid_y - text_height // 2
                
                # Draw text with white outline for visibility
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        if dx != 0 or dy != 0:
                            draw.text((text_x + dx, text_y + dy), text, 
                                    font=font, fill=(255, 255, 255))
                
                # Draw main text in black
                draw.text((text_x, text_y), text, font=font, fill=(0, 0, 0))
        
        # Save puzzle image
        pil_img.save(output_path)
        print(f"Puzzle image saved to: {output_path}")

    def generate_palette_image(self, region_colors: Dict[int, Tuple[int, int, int]], 
                             coloring: Dict[int, int], output_path: str) -> None:
        """
        Generate color palette image showing the colors used.
        
        Args:
            region_colors: Mapping of regions to RGB colors
            coloring: Region to color index mapping
            output_path: Path to save palette image
        """
        print("Generating color palette image")
        
        # Get unique colors
        unique_colors = {}
        for region_id, color_idx in coloring.items():
            if color_idx not in unique_colors:
                unique_colors[color_idx] = region_colors[region_id]
        
        # Create palette image
        num_colors = len(unique_colors)
        palette_width = 400
        color_height = 50
        palette_height = color_height * num_colors
        
        palette_img = Image.new('RGB', (palette_width, palette_height), 'white')
        draw = ImageDraw.Draw(palette_img)
        
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except:
            font = ImageFont.load_default()
        
        for i, (color_idx, rgb_color) in enumerate(sorted(unique_colors.items())):
            y_start = i * color_height
            y_end = (i + 1) * color_height
            
            # Draw color rectangle
            draw.rectangle([0, y_start, palette_width // 2, y_end], fill=rgb_color)
            
            # Draw color number and RGB values
            text = f"{color_idx + 1}: RGB{rgb_color}"
            draw.text((palette_width // 2 + 10, y_start + color_height // 4), 
                     text, font=font, fill=(0, 0, 0))
        
        palette_img.save(output_path)
        print(f"Color palette saved to: {output_path}")

    def generate_solution_images(self, original_img: np.ndarray, labeled: np.ndarray, 
                               original_region_colors: Dict[int, Tuple[int, int, int]], 
                               clean_output_path: str, outlined_output_path: str) -> None:
        """
        Generate two solution images: one clean (without outlines) and one with outlines.
        
        Args:
            original_img: Original preprocessed image
            labeled: Labeled regions array
            original_region_colors: Mapping of regions to their original average RGB colors
            clean_output_path: Path to save clean solution image (without outlines)
            outlined_output_path: Path to save outlined solution image (with boundaries)
        """
        print("Generating solution images with original colors")
        
        # Create solution image with same dimensions as original
        solution_img = np.zeros_like(original_img)
        
        # Fill each region with its original average color
        for region_id, rgb_color in original_region_colors.items():
            mask = (labeled == region_id)
            solution_img[mask] = rgb_color
        
        # Save clean version (without outlines)
        clean_pil = Image.fromarray(solution_img.astype(np.uint8))
        clean_pil.save(clean_output_path)
        print(f"Clean solution image saved to: {clean_output_path}")
        
        # Add region boundaries for outlined version
        boundaries = mark_boundaries(solution_img, labeled, color=(0, 0, 0), 
                                   mode='thick', background_label=0)
        boundaries = (boundaries * 255).astype(np.uint8)
        
        # Save outlined version
        outlined_pil = Image.fromarray(boundaries)
        outlined_pil.save(outlined_output_path)
        print(f"Outlined solution image saved to: {outlined_output_path}")

    def save_metadata(self, coloring: Dict[int, int], num_colors: int, 
                     regions: List, region_colors: Dict[int, Tuple[int, int, int]], 
                     output_path: str) -> None:
        """
        Save puzzle metadata as JSON file.
        
        Args:
            coloring: Region to color mapping
            num_colors: Total number of colors used
            regions: List of region properties
            region_colors: Region to RGB color mapping
            output_path: Path to save JSON file
        """
        print("Saving metadata")
        
        # Create color palette list
        palette = {}
        for region_id, color_idx in coloring.items():
            if color_idx not in palette:
                palette[color_idx + 1] = {  # 1-based indexing
                    "rgb": region_colors[region_id],
                    "hex": "#{:02x}{:02x}{:02x}".format(*region_colors[region_id])
                }
        
        metadata = {
            "puzzle_info": {
                "total_regions": len(regions),
                "colors_used": num_colors,
                "min_region_size": self.min_region_size,
                "segmentation_method": "SLIC superpixels",
                "coloring_algorithm": "Greedy graph coloring"
            },
            "color_palette": palette,
            "region_mappings": {
                str(region_id): {
                    "color_number": color_idx + 1,
                    "rgb_color": region_colors[region_id]
                } for region_id, color_idx in coloring.items()
            }
        }
        
        with open(output_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Metadata saved to: {output_path}")

    def generate_puzzle(self, input_path: str, output_dir: str = "output") -> Dict:
        """
        Main method to generate complete puzzle from input image.
        
        Args:
            input_path: Path to input image
            output_dir: Directory to save output files
            
        Returns:
            Dictionary with paths to generated files and metadata
        """
        print(f"\n=== Starting puzzle generation for: {input_path} ===")
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Get base filename for outputs
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        
        try:
            # Step 1: Preprocess image
            img = self.preprocess_image(input_path)
            
            # Step 2: Segment image
            labeled, regions = self.segment_image(img)
            
            # Step 3: Build adjacency graph
            graph = self.build_adjacency_graph(labeled)
            
            # Step 4: Color graph
            coloring, num_colors, palette_colors, original_region_colors = self.color_graph(graph, img, labeled, regions)
            
            # Step 5: Generate outputs
            puzzle_path = os.path.join(output_dir, f"{base_name}_puzzle.png")
            palette_path = os.path.join(output_dir, f"{base_name}_palette.png")
            solution_clean_path = os.path.join(output_dir, f"{base_name}_solution_clean.png")
            solution_outlined_path = os.path.join(output_dir, f"{base_name}_solution_outlined.png")
            metadata_path = os.path.join(output_dir, f"{base_name}_metadata.json")
            
            self.generate_puzzle_image(img, labeled, coloring, regions, puzzle_path)
            self.generate_palette_image(palette_colors, coloring, palette_path)
            self.generate_solution_images(img, labeled, original_region_colors, solution_clean_path, solution_outlined_path)
            self.save_metadata(coloring, num_colors, regions, palette_colors, metadata_path)
            
            result = {
                "success": True,
                "puzzle_image": puzzle_path,
                "palette_image": palette_path,
                "solution_clean_image": solution_clean_path,
                "solution_outlined_image": solution_outlined_path,
                "metadata_file": metadata_path,
                "stats": {
                    "regions": len(regions),
                    "colors_used": num_colors,
                    "image_size": img.shape[:2]
                }
            }
            
            print(f"\n=== Puzzle generation completed successfully! ===")
            print(f"Regions created: {len(regions)}")
            print(f"Colors used: {num_colors}")
            print(f"Files saved in: {output_dir}")
            
            return result
            
        except Exception as e:
            print(f"Error during puzzle generation: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }


def main():
    """Command line interface for the puzzle generator."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate color-by-number puzzles from images")
    parser.add_argument("input", help="Input image path")
    parser.add_argument("-o", "--output", default="output", help="Output directory")
    parser.add_argument("--max-size", type=int, default=800, help="Maximum image dimension")
    parser.add_argument("--segments", type=int, default=300, help="Target number of segments")
    parser.add_argument("--min-region-size", type=int, default=50, help="Minimum region size")
    parser.add_argument("--colors", type=int, default=15, help="Colors for quantization")
    
    args = parser.parse_args()
    
    # Create generator
    generator = PuzzleGenerator(
        max_size=args.max_size,
        num_segments=args.segments,
        min_region_size=args.min_region_size,
        num_quantize_colors=args.colors
    )
    
    # Generate puzzle
    result = generator.generate_puzzle(args.input, args.output)
    
    if result["success"]:
        print("\nGenerated files:")
        for key, path in result.items():
            if key.endswith("_image") or key.endswith("_file"):
                print(f"  {key}: {path}")
    else:
        print(f"Failed: {result['error']}")


if __name__ == "__main__":
    main()
