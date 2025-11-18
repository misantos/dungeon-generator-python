"""
Test the real BSP dungeon generator with image visualization.
"""

from dgen import generate, get_example_input, Output

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    print("Warning: PIL/Pillow not installed. Install with: pip install Pillow")


def create_dungeon_image(output: Output, width: int, height: int, scale: int = 10):
    """
    Create a PNG image of the dungeon.
    
    Args:
        output: Generated dungeon output
        width: Map width
        height: Map height
        scale: Pixels per grid cell (default: 10)
    
    Returns:
        PIL Image object
    """
    if not HAS_PIL:
        return None
    
    # Create image
    img_width = width * scale
    img_height = height * scale
    img = Image.new('RGB', (img_width, img_height), color='black')
    draw = ImageDraw.Draw(img)
    
    # Colors
    FLOOR = (200, 200, 200)      # Light gray
    WALL = (50, 50, 50)          # Dark gray
    ENTRANCE = (255, 100, 100)   # Red
    CORRIDOR = (150, 150, 200)   # Blue-gray
    
    # Draw rooms
    for room in output.m_rooms:
        # Draw floor
        x1 = room.x * scale
        y1 = room.y * scale
        x2 = (room.x + room.w) * scale
        y2 = (room.y + room.h) * scale
        draw.rectangle([x1, y1, x2, y2], fill=FLOOR)
        
        # Draw walls (borders)
        draw.rectangle([x1, y1, x2, y1 + scale], fill=WALL)  # Top
        draw.rectangle([x1, y2 - scale, x2, y2], fill=WALL)  # Bottom
        draw.rectangle([x1, y1, x1 + scale, y2], fill=WALL)  # Left
        draw.rectangle([x2 - scale, y1, x2, y2], fill=WALL)  # Right
    
    # Draw corridors
    for start, vec in output.m_paths:
        x, y = start.x, start.y
        dx = 1 if vec.x > 0 else (-1 if vec.x < 0 else 0)
        dy = 1 if vec.y > 0 else (-1 if vec.y < 0 else 0)
        
        steps = max(abs(vec.x), abs(vec.y))
        for _ in range(steps + 1):
            if 0 <= x < width and 0 <= y < height:
                x1 = x * scale
                y1 = y * scale
                draw.rectangle([x1, y1, x1 + scale, y1 + scale], fill=CORRIDOR)
            x += dx
            y += dy
    
    # Draw entrances
    for entrance in output.m_entrances:
        if 0 <= entrance.x < width and 0 <= entrance.y < height:
            x1 = entrance.x * scale
            y1 = entrance.y * scale
            draw.rectangle([x1, y1, x1 + scale, y1 + scale], fill=ENTRANCE)
    
    return img


def visualize_dungeon_ascii(output: Output, width: int, height: int):
    """Visualize the generated dungeon as ASCII art."""
    grid = [[' ' for _ in range(width)] for _ in range(height)]
    
    # Draw rooms
    for room in output.m_rooms:
        for y in range(room.y, min(room.y + room.h, height)):
            for x in range(room.x, min(room.x + room.w, width)):
                if 0 <= y < height and 0 <= x < width:
                    grid[y][x] = '.'
        
        # Draw room borders
        for x in range(room.x, min(room.x + room.w, width)):
            if 0 <= room.y < height and 0 <= x < width:
                grid[room.y][x] = '#'
            if 0 <= room.y + room.h - 1 < height and 0 <= x < width:
                grid[room.y + room.h - 1][x] = '#'
        
        for y in range(room.y, min(room.y + room.h, height)):
            if 0 <= y < height and 0 <= room.x < width:
                grid[y][room.x] = '#'
            if 0 <= y < height and 0 <= room.x + room.w - 1 < width:
                grid[y][room.x + room.w - 1] = '#'
    
    # Draw entrances
    for entrance in output.m_entrances:
        if 0 <= entrance.y < height and 0 <= entrance.x < width:
            grid[entrance.y][entrance.x] = '+'
    
    # Draw paths (corridors)
    for start, vec in output.m_paths:
        x, y = start.x, start.y
        dx = 1 if vec.x > 0 else (-1 if vec.x < 0 else 0)
        dy = 1 if vec.y > 0 else (-1 if vec.y < 0 else 0)
        
        steps = max(abs(vec.x), abs(vec.y))
        for _ in range(steps + 1):
            if 0 <= y < height and 0 <= x < width:
                if grid[y][x] == ' ':
                    grid[y][x] = '=' if dx != 0 else '|'
            x += dx
            y += dy
    
    # Print grid
    print("\n+" + "-" * width + "+")
    for row in grid:
        print("|" + "".join(row) + "|")
    print("+" + "-" * width + "+")


def print_dungeon_stats(output: Output):
    """Print statistics about the generated dungeon."""
    print("\n=== Dungeon Statistics ===")
    print(f"Rooms: {len(output.m_rooms)}")
    print(f"Entrances: {len(output.m_entrances)}")
    print(f"Paths: {len(output.m_paths)}")
    
    if output.m_rooms:
        total_area = sum(room.w * room.h for room in output.m_rooms)
        avg_area = total_area / len(output.m_rooms)
        print(f"Total room area: {total_area}")
        print(f"Average room size: {avg_area:.1f}")
        
        print("\nFirst 5 rooms:")
        for i, room in enumerate(output.m_rooms[:5], 1):
            print(f"  Room {i}: pos=({room.x:2d},{room.y:2d}), size={room.w}x{room.h}")


def main():
    print("=" * 60)
    print("  BSP-Based Procedural 2D Dungeon Generator")
    print("  Full Implementation: BSP Tree + A* Pathfinding")
    print("=" * 60)
    
    # Get example input
    input_data = get_example_input()
    
    print("\nInput Parameters:")
    print(f"  Seed: {input_data.m_seed}")
    print(f"  Map Size: {input_data.m_width}x{input_data.m_height}")
    print(f"  BSP Depth: {input_data.m_minDepth}-{input_data.m_maxDepth}")
    print(f"  Room Size: {input_data.m_minRoomSize:.2f}-{input_data.m_maxRoomSize:.2f}")
    print(f"  Double Room Probability: {input_data.m_doubleRoomProb:.2f}")
    print(f"  Space Interdistance: {input_data.m_spaceInterdistance}")
    print(f"  Extra Paths: {input_data.m_extraPathCount} (depth: {input_data.m_extraPathDepth})")
    
    # Create output
    output = Output()
    
    # Generate dungeon
    print("\n" + "=" * 60)
    print("Generating dungeon...")
    print("=" * 60)
    
    try:
        generate(input_data, output)
        
        print("\n✓ Generation complete!")
        
        # Show results
        print_dungeon_stats(output)
        
        # ASCII visualization
        print("\n=== ASCII Visualization ===")
        visualize_dungeon_ascii(output, input_data.m_width, input_data.m_height)
        
        print("\nLegend:")
        print("  # = wall")
        print("  . = floor")
        print("  + = entrance")
        print("  = = horizontal corridor")
        print("  | = vertical corridor")
        
        # Image visualization
        if HAS_PIL:
            print("\n" + "=" * 60)
            print("Creating PNG image...")
            img = create_dungeon_image(output, input_data.m_width, input_data.m_height, scale=8)
            
            if img:
                filename = "dungeon_output.png"
                img.save(filename)
                print(f"✓ Image saved as '{filename}'")
                
                # Try to open the image
                try:
                    img.show()
                    print("✓ Image opened in default viewer")
                except Exception as e:
                    print(f"Could not auto-open image: {e}")
                    print(f"Please open '{filename}' manually")
        else:
            print("\nTo generate PNG images, install Pillow:")
            print("  pip install Pillow")
        
        print("\n" + "=" * 60)
        print("SUCCESS: Dungeon generated successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error during generation: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()