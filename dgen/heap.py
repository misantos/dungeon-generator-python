# SPDX-FileCopyrightText: Copyright (c) 2023 Adrian Kulawik
# SPDX-License-Identifier: MIT

from typing import Generic, TypeVar, List, Tuple, Optional


KeyType = TypeVar('KeyType')
ObjType = TypeVar('ObjType')


class Heap(Generic[KeyType, ObjType]):
    """
    Binary heap implementation supporting both min-heap and max-heap.
    
    Attributes:
        m_data: List of (key, object) pairs
        m_size: Current number of elements
        m_capacity: Maximum capacity before reallocation
        max_heap: If True, acts as max-heap; if False, acts as min-heap
    """
    
    def __init__(self, max_heap: bool = False):
        """
        Initialize heap.
        
        Args:
            max_heap: If True, create max-heap; if False, create min-heap
        """
        self.m_data: List[Tuple[KeyType, ObjType]] = []
        self.m_size: int = 0
        self.m_capacity: int = 0
        self.max_heap: bool = max_heap
    
    def __del__(self):
        """Destructor - cleanup."""
        self.reset()
    
    def clear(self) -> None:
        """Clear all elements but keep capacity."""
        self.m_data = self.m_data[:0]  # Clear but keep capacity
        self.m_size = 0
    
    def reset(self) -> None:
        """Reset heap, freeing all memory."""
        self.m_data = []
        self.m_size = 0
        self.m_capacity = 0
    
    def expand(self) -> None:
        """Expand heap capacity."""
        self.m_capacity = (self.m_capacity << 1) if self.m_capacity > 0 else 1
        # Python lists handle reallocation automatically
    
    def reserve(self, new_capacity: int) -> None:
        """
        Reserve capacity for heap.
        
        Args:
            new_capacity: New capacity to reserve
        """
        self.m_capacity = max(new_capacity, self.m_size)
        if self.m_capacity == 0:
            self.reset()
    
    def pop(self) -> None:
        """Remove the top element from the heap."""
        if self.m_size < 2:
            if self.m_size > 0:
                self.m_data.pop()
            self.m_size = 0
            return
        
        # Move last element to top
        self.m_size -= 1
        self.m_data[0] = self.m_data[self.m_size]
        self.m_data.pop()
        
        # Heapify down
        crr_index = 0
        while True:
            chd_index = (crr_index << 1) + 1
            if chd_index >= self.m_size:
                break
            
            # Check if right child exists and is better
            r_index = chd_index + 1
            if r_index < self.m_size:
                if self.max_heap:
                    if self.m_data[r_index][0] > self.m_data[chd_index][0]:
                        chd_index = r_index
                else:
                    if self.m_data[r_index][0] < self.m_data[chd_index][0]:
                        chd_index = r_index
            
            crr_pair = self.m_data[crr_index]
            chd_pair = self.m_data[chd_index]
            
            # Check if heap property is satisfied
            if self.max_heap:
                if crr_pair[0] >= chd_pair[0]:
                    break
            else:
                if crr_pair[0] <= chd_pair[0]:
                    break
            
            # Swap
            self.m_data[crr_index], self.m_data[chd_index] = chd_pair, crr_pair
            crr_index = chd_index
    
    def push(self, key: KeyType, obj: ObjType) -> None:
        """
        Push a new element onto the heap.
        
        Args:
            key: Key for heap ordering
            obj: Object to store
        """
        if self.m_size >= self.m_capacity:
            self.expand()
        
        # Add new element at end
        self.m_data.append((key, obj))
        crr_index = self.m_size
        self.m_size += 1
        
        # Heapify up
        while crr_index > 0:
            par_index = (crr_index - 1) >> 1
            
            par_pair = self.m_data[par_index]
            crr_pair = self.m_data[crr_index]
            
            # Check if heap property is satisfied
            if self.max_heap:
                if par_pair[0] >= crr_pair[0]:
                    break
            else:
                if par_pair[0] <= crr_pair[0]:
                    break
            
            # Swap
            self.m_data[crr_index], self.m_data[par_index] = par_pair, crr_pair
            crr_index = par_index
    
    def size(self) -> int:
        """
        Get current size of heap.
        
        Returns:
            int: Number of elements in heap
        """
        return self.m_size
    
    def capacity(self) -> int:
        """
        Get current capacity of heap.
        
        Returns:
            int: Current capacity
        """
        return self.m_capacity
    
    def data(self) -> List[Tuple[KeyType, ObjType]]:
        """
        Get underlying data structure.
        
        Returns:
            List: List of (key, object) tuples
        """
        return self.m_data
    
    def top_key(self) -> KeyType:
        """
        Get key of top element.
        
        Returns:
            KeyType: Key of top element
        """
        return self.m_data[0][0]
    
    def top_object(self) -> ObjType:
        """
        Get object of top element.
        
        Returns:
            ObjType: Object of top element
        """
        return self.m_data[0][1]
    
    def __len__(self) -> int:
        """Return size of heap."""
        return self.m_size
    
    def __bool__(self) -> bool:
        """Return True if heap is not empty."""
        return self.m_size > 0


class MinHeap(Heap[KeyType, ObjType]):
    """Min-heap implementation."""
    
    def __init__(self):
        """Initialize min-heap."""
        super().__init__(max_heap=False)


class MaxHeap(Heap[KeyType, ObjType]):
    """Max-heap implementation."""
    
    def __init__(self):
        """Initialize max-heap."""
        super().__init__(max_heap=True)