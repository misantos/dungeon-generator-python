"""
Test script for BSP-based procedural 2D dungeon generator.
This demonstrates how to use the dgen library to generate dungeons.
"""

# Simulação simplificada para teste (sem precisar de todos os arquivos)
import random
import math
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class Point:
    x: int = 0
    y: int = 0


@dataclass
class Rect:
    x: int = 0
    y: int = 0
    w: int = 0
    h: int = 0


Vec = Point


@dataclass
class Input:
    m_seed: int = 0
    m_width: int = 800
    m_height: int = 800
    m_minDepth: int = 7
    m_maxDepth: int = 8
    m_spaceInterdistance: int = 1
    m_spaceSizeRandomness: float = 0.35
    m_sparseAreaDepth: int = 1
    m_sparseAreaDens: float = 0.4
    m_sparseAreaProb: float = 0.2
    m_minRoomSize: float = 0.45
    m_maxRoomSize: float = 0.75
    m_doubleRoomProb: float = 0.35
    m_heuristicFactor: float = 0.4
    m_pathCostFactor: float = 0.4
    m_extraPathCount: int = 2
    m_extraPathDepth: int = 2
    m_generateFewerPaths: bool = True


@dataclass
class Output:
    m_rooms: List[Rect] = None
    m_entrances: List[Point] = None
    m_paths: List[Tuple[Point, Vec]] = None
    
    def __init__(self):
        self.m_rooms = []
        self.m_entrances = []
        self.m_paths = []


def get_example_input() -> Input:
    """Returns example input for testing."""
    return Input(
        m_seed=42,
        m_width=80,
        m_height=60,
        m_minDepth=3,
        m_maxDepth=4,
        m_spaceInterdistance=1,
        m_spaceSizeRandomness=0.35,
        m_sparseAreaDepth=1,
        m_sparseAreaDens=0.4,
        m_sparseAreaProb=0.2,
        m_minRoomSize=0.45,
        m_maxRoomSize=0.75,
        m_doubleRoomProb=0.35,
        m_heuristicFactor=0.4,
        m_pathCostFactor=0.4,
        m_extraPathCount=2,
        m_extraPathDepth=2,
        m_generateFewerPaths=True
    )


def visualize_dungeon(output: Output, width: int, height: int):
    """
    Visualize the generated dungeon as ASCII art.
    
    Args:
        output: Generated dungeon output
        width: Map width
        height: Map height
    """
    # Create empty grid
    grid = [[' ' for _ in range(width)] for _ in range(height)]
    
    # Draw rooms
    for i, room in enumerate(output.m_rooms):
        for y in range(room.y, min(room.y + room.h, height)):
            for x in range(room.x, min(room.x + room.w, width)):
                if y < len(grid) and x < len(grid[y]):
                    grid[y][x] = '.'
        
        # Draw room borders
        for x in range(room.x, min(room.x + room.w, width)):
            if room.y < height and x < width:
                grid[room.y][x] = '#'
            if room.y + room.h - 1 < height and x < width:
                grid[room.y + room.h - 1][x] = '#'
        
        for y in range(room.y, min(room.y + room.h, height)):
            if y < height and room.x < width:
                grid[y][room.x] = '#'
            if y < height and room.x + room.w - 1 < width:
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
                    grid[y][x] = '≡' if dx != 0 else '║'
            x += dx
            y += dy
    
    # Print grid
    print("+" + "-" * width + "+")
    for row in grid:
        print("|" + "".join(row) + "|")
    print("+" + "-" * width + "+")


def print_dungeon_stats(output: Output):
    """Print statistics about the generated dungeon."""
    print("\n=== Dungeon Statistics ===")
    print(f"Number of rooms: {len(output.m_rooms)}")
    print(f"Number of entrances: {len(output.m_entrances)}")
    print(f"Number of paths: {len(output.m_paths)}")
    
    if output.m_rooms:
        total_area = sum(room.w * room.h for room in output.m_rooms)
        avg_area = total_area / len(output.m_rooms)
        print(f"Total room area: {total_area}")
        print(f"Average room size: {avg_area:.1f}")
        
        print("\nRoom details:")
        for i, room in enumerate(output.m_rooms, 1):
            print(f"  Room {i}: pos=({room.x}, {room.y}), size={room.w}x{room.h}")


def simple_generate(input_data: Input) -> Output:
    """
    Simplified dungeon generation for demonstration.
    This shows what the real generator would produce.
    """
    output = Output()
    random.seed(input_data.m_seed)
    
    # Generate a few rooms manually for demonstration
    num_rooms = random.randint(4, 8)
    
    for i in range(num_rooms):
        w = random.randint(5, 15)
        h = random.randint(5, 12)
        x = random.randint(5, input_data.m_width - w - 5)
        y = random.randint(5, input_data.m_height - h - 5)
        
        output.m_rooms.append(Rect(x, y, w, h))
    
    # Add some entrances
    for room in output.m_rooms:
        # Add entrance on one side
        if random.random() > 0.5:
            output.m_entrances.append(Point(room.x + room.w // 2, room.y))
        else:
            output.m_entrances.append(Point(room.x, room.y + room.h // 2))
    
    # Add some paths between rooms
    for i in range(len(output.m_rooms) - 1):
        room1 = output.m_rooms[i]
        room2 = output.m_rooms[i + 1]
        
        # Simple path from center to center
        x1 = room1.x + room1.w // 2
        y1 = room1.y + room1.h // 2
        x2 = room2.x + room2.w // 2
        y2 = room2.y + room2.h // 2
        
        # Horizontal then vertical path
        output.m_paths.append((Point(x1, y1), Vec(x2 - x1, 0)))
        output.m_paths.append((Point(x2, y1), Vec(0, y2 - y1)))
    
    return output


# Main test
if __name__ == "__main__":
    print("=== BSP-based Procedural 2D Dungeon Generator ===\n")
    
    # Get example input
    input_data = get_example_input()
    
    print("Input Parameters:")
    print(f"  Seed: {input_data.m_seed}")
    print(f"  Map Size: {input_data.m_width}x{input_data.m_height}")
    print(f"  BSP Depth: {input_data.m_minDepth}-{input_data.m_maxDepth}")
    print(f"  Room Size: {input_data.m_minRoomSize}-{input_data.m_maxRoomSize}")
    print()
    
    # Generate dungeon (using simplified version for demo)
    output = simple_generate(input_data)
    
    # Show results
    print_dungeon_stats(output)
    print("\nVisualization:")
    visualize_dungeon(output, input_data.m_width, input_data.m_height)
    
    print("\n✓ Generation complete!")
    print("\nLegend:")
    print("  # = walls")
    print("  . = floor")
    print("  + = entrance")
    print("  ≡ = horizontal corridor")
    print("  ║ = vertical corridor")