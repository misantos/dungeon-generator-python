# SPDX-FileCopyrightText: Copyright (c) 2023 Adrian Kulawik
# SPDX-License-Identifier: MIT
"""
This module contains declarations of all public variables,
functions and structures. To use dgen library, import
this module in your project.

For implementation, check dgen_implc.py file.
"""

from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class Point:
    """Represents a 2D point with x and y coordinates."""
    x: int = 0
    y: int = 0


@dataclass
class Rect:
    """Represents a rectangle with position (x, y) and dimensions (w, h)."""
    x: int = 0
    y: int = 0
    w: int = 0
    h: int = 0


# Vec is an alias for Point
Vec = Point


@dataclass
class Input:
    """Structure containing the input data for the generator."""
    
    m_seed: int = 0
    m_width: int = 0
    m_height: int = 0
    m_minDepth: int = 0
    m_maxDepth: int = 0
    m_spaceInterdistance: int = 0
    m_spaceSizeRandomness: float = 0.0
    m_sparseAreaDepth: int = 0
    m_sparseAreaDens: float = 0.0
    m_sparseAreaProb: float = 0.0
    m_minRoomSize: float = 0.0
    m_maxRoomSize: float = 0.0
    m_doubleRoomProb: float = 0.0
    m_heuristicFactor: float = 0.0
    m_pathCostFactor: float = 0.0
    m_extraPathCount: int = 0
    m_extraPathDepth: int = 0
    m_generateFewerPaths: bool = False


@dataclass
class Output:
    """Structure containing the output data of the generator."""
    
    m_rooms: List[Rect] = None
    m_entrances: List[Point] = None
    m_paths: List[Tuple[Point, Vec]] = None
    
    def __init__(self):
        self.m_rooms = []
        self.m_entrances = []
        self.m_paths = []


def get_example_input() -> Input:
    """
    Function returns example input data, useful for testing.
    
    Returns:
        Input: Object that holds input data for the generator.
    """
    from .dgen_implc import get_example_input_impl
    return get_example_input_impl()


def generate(input_data: Input, output: Output) -> None:
    """
    Generates a dungeon.
    
    Args:
        input_data: Input structure containing input information.
        output: Output structure where generated data about dungeon will be stored.
    """
    from .dgen_implc import generate_impl
    generate_impl(input_data, output)