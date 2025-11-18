# SPDX-FileCopyrightText: Copyright (c) 2023 Adrian Kulawik
# SPDX-License-Identifier: MIT

from typing import List, Optional
from enum import IntEnum
import sys


class Dir(IntEnum):
    """Direction enumeration."""
    NORTH = 0
    EAST = 1
    SOUTH = 2
    WEST = 3


class Cell:
    """Cell structure for BSP tree nodes."""
    
    # Flag constants
    RANDOM_PATH = 0
    SPARSE_AREA = 1
    GENERATE_ROOMS = 2
    CONNECT_ROOMS = 3
    
    def __init__(self, w: int = 0, h: int = 0):
        self.m_flags: int = 0
        self.m_space = None  # Will be set to Rect
        if w > 0 or h > 0:
            from .dgen import Rect
            self.m_space = Rect(0, 0, w, h)
        self.m_roomOffset: int = sys.maxsize
        self.m_roomCount: int = 0


class Vertex:
    """Base vertex class for pathfinding."""
    
    s_sentinel: Optional['Vertex'] = None  # Will be initialized later
    
    def __init__(self, status: int = 0):
        self.m_gcost: float = 0.0
        self.m_hcost: float = 0.0
        self.m_path: int = 0
        self.m_origin: int = 0
        self.m_status: int = status
        self.m_pos = None  # Will be set to Point
        self.m_links: List['Vertex'] = [None, None, None, None]
    
    def unlink(self) -> None:
        """Unlink this vertex from the graph."""
        for i in range(4):
            if self.m_links[i] and self.m_links[i] != Vertex.s_sentinel:
                self.m_links[i].m_links[i ^ 0b10] = Vertex.s_sentinel
            self.m_links[i] = Vertex.s_sentinel
    
    def to_room(self) -> Optional['Room']:
        """Convert to Room if applicable."""
        return None


class Tag:
    """Tag structure for sorting and indexing."""
    
    class Data:
        """Inner data structure for tag information."""
        def __init__(self):
            self.m_index: int = 0
            self.m_origin: int = 0
            self.m_linkBits: int = 0
            self.m_hasIndex: int = 0
    
    def __init__(self, high: int = 0, low: int = 0, 
                 link_bits: int = 0, origin: int = 0, index: int = 0):
        self.m_pos: int = 0
        self.m_data: Tag.Data = Tag.Data()
        self.m_vertex: Optional[Vertex] = None
        
        # Simple constructor
        self.m_pos = ((high & 0xFFFFFFFF) << 32) | (low & 0xFFFFFFFF)
        
        # Full parameters if provided
        if link_bits or origin or index:
            self.m_data.m_index = index & 0x1FFFFFFFFFFFFFF
            self.m_data.m_origin = origin & 0x3
            self.m_data.m_linkBits = link_bits & 0xF
            self.m_data.m_hasIndex = 1 if index or link_bits or origin else 0


class RadixSort:
    """Radix sort implementation for tags."""
    
    def __init__(self, max_size: int):
        self.m_memory: bytearray = bytearray(max_size * 16)
    
    def sort(self, arr: List[Tag], size: int) -> None:
        """Sort an array of tags using radix sort."""
        if size == 0:
            return
        
        count = [0] * 256
        temp = [None] * size
        
        for bits in range(0, 64, 8):
            # Reset count
            for i in range(256):
                count[i] = 0
            
            # Count occurrences
            for i in range(size):
                count[(arr[i].m_pos >> bits) & 0xFF] += 1
            
            # Cumulative count
            prev = count[0]
            for i in range(1, 256):
                prev += count[i]
                count[i] = prev
            
            # Place in sorted order
            for i in range(size - 1, -1, -1):
                idx = (arr[i].m_pos >> bits) & 0xFF
                count[idx] -= 1
                temp[count[idx]] = arr[i]
            
            # Swap
            arr[:] = temp[:]


class Room(Vertex):
    """Room vertex - represents an actual room in the dungeon."""
    
    def __init__(self, node):
        super().__init__()
        from .dgen import Point
        self.m_node = node
        self.m_entrances: List = [Point(), Point(), Point(), Point()]
        self.m_rectBegin: int = 0
        self.m_rectEnd: int = 0
    
    def to_room(self) -> 'Room':
        """Convert to Room (returns self)."""
        return self


class Generator:
    """Main generator class for dungeon creation."""
    
    s_roomSizeLimit: int = 4
    
    def __init__(self):
        self.m_spaceOffset: int = 0  # Space offset for room placement
        self.m_spaceShrink: int = 0  # Space shrink factor
        self.m_deltaDepth: int = 0  # Depth change for room placement
        self.m_targetDepth: int = 0  # Target depth for room placement
        self.m_minSpaceSize: int = 0  # Minimum space size for room placement
        self.m_randPathDepth: int = 0  # Random path depth
        self.m_minSpaceRand: float = 0.0
        self.m_totalRoomCount: int = 0
        self.m_partialPathCount: int = 0
        self.m_statusCounter: int = 1
        
        self.m_output = None
        self.m_input = None
        
        self.m_tags: List[Tag] = []
        self.m_rooms: List[Room] = []
        self.m_vertices: List[Vertex] = []
        
        from .rand import Random
        from .heap import MinHeap
        self.m_random: Random = Random()
        self.m_rootNode = None
        self.m_vertexHeap: MinHeap = MinHeap()


# Initialize sentinel after Vertex class is defined
Vertex.s_sentinel = Vertex(0xFFFFFFFF)