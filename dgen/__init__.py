# SPDX-FileCopyrightText: Copyright (c) 2023 Adrian Kulawik
# SPDX-License-Identifier: MIT

"""
BSP-based procedural 2D dungeon generator.
"""

from .dgen import Point, Rect, Vec, Input, Output, generate, get_example_input

__version__ = "1.0.0"

__all__ = [
    'Point',
    'Rect',
    'Vec',
    'Input',
    'Output',
    'generate',
    'get_example_input'
]