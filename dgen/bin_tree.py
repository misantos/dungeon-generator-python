# SPDX-FileCopyrightText: Copyright (c) 2023 Adrian Kulawik
# SPDX-License-Identifier: MIT

from typing import Generic, TypeVar, Optional, Iterator as TypingIterator


T = TypeVar('T')


class Node(Generic[T]):
    """
    Binary tree node that inherits from a generic type.
    Supports preorder, inorder, and postorder traversal.
    """
    
    class Iterator:
        """Iterator for tree traversal."""
        
        def __init__(self, ptr: Optional['Node'], break_at: int = 0):
            """
            Initialize iterator.
            
            Args:
                ptr: Starting node pointer
                break_at: Traversal mode (0=preorder, 1=inorder, 2=postorder)
            """
            self.m_crr: Optional[Node] = ptr
            self.m_counter: int = 0
            self.break_at: int = break_at
            
            if self.m_crr is not None and break_at != 0:
                self._advance(0)
        
        def _advance(self, state: int) -> None:
            """
            Advance iterator to next node based on traversal mode.
            
            Args:
                state: Current state in traversal (0, 1, or 2)
            """
            while True:
                if state == 0:
                    # Try to go left
                    temp = self.m_crr.m_left
                    if temp is not None:
                        self.m_crr = temp
                        self.m_counter += 1
                        if self.break_at == 0:  # Preorder
                            return
                        else:
                            continue
                    
                    if self.break_at == 1:  # Inorder
                        return
                    state = 1
                
                if state == 1:
                    # Try to go right
                    temp = self.m_crr.m_right
                    if temp is not None:
                        self.m_crr = temp
                        self.m_counter += 1
                        if self.break_at == 0:  # Preorder
                            return
                        else:
                            state = 0
                            continue
                    
                    if self.break_at == 2:  # Postorder
                        return
                    state = 2
                
                if state == 2:
                    # Go back up
                    temp = self.m_crr
                    self.m_crr = self.m_crr.m_parent
                    self.m_counter -= 1
                    
                    if self.m_crr is None:
                        return
                    
                    if self.m_crr.m_right == temp:
                        if self.break_at == 2:  # Postorder
                            return
                        else:
                            state = 2
                            continue
                    else:
                        if self.break_at == 1:  # Inorder
                            return
                        else:
                            state = 1
                            continue
        
        def __iter__(self) -> 'Node.Iterator':
            """Return self as iterator."""
            return self
        
        def __next__(self) -> 'Node':
            """Get next node in traversal."""
            if self.m_crr is None:
                raise StopIteration
            
            current = self.m_crr
            self._advance(self.break_at)
            return current
        
        def __eq__(self, other: 'Node.Iterator') -> bool:
            """Check equality with another iterator."""
            return self.m_crr == other.m_crr
        
        def __ne__(self, other: 'Node.Iterator') -> bool:
            """Check inequality with another iterator."""
            return self.m_crr != other.m_crr
    
    class Range:
        """Range object for iteration."""
        
        def __init__(self, ptr: Optional['Node'], break_at: int):
            """
            Initialize range.
            
            Args:
                ptr: Starting node
                break_at: Traversal mode (0=preorder, 1=inorder, 2=postorder)
            """
            self.m_ptr: Optional[Node] = ptr
            self.break_at: int = break_at
        
        def __iter__(self) -> TypingIterator['Node']:
            """Return iterator for this range."""
            return Node.Iterator(self.m_ptr, self.break_at)
    
    def __init__(self, parent: Optional['Node'], data: T):
        """
        Initialize a tree node.
        
        Args:
            parent: Parent node (None for root)
            data: Data to store in this node (will be copied/inherited)
        """
        self.m_parent: Optional[Node] = parent
        self.m_left: Optional[Node] = None
        self.m_right: Optional[Node] = None
        
        # Copy attributes from data object if it has them
        if hasattr(data, '__dict__'):
            for key, value in data.__dict__.items():
                setattr(self, key, value)
        else:
            # If data is a simple type, store it
            self._data = data
    
    def preorder(self) -> Range:
        """
        Get preorder traversal range.
        
        Returns:
            Range: Iterable range for preorder traversal
        """
        return Node.Range(self, break_at=0)
    
    def inorder(self) -> Range:
        """
        Get inorder traversal range.
        
        Returns:
            Range: Iterable range for inorder traversal
        """
        return Node.Range(self, break_at=1)
    
    def postorder(self) -> Range:
        """
        Get postorder traversal range.
        
        Returns:
            Range: Iterable range for postorder traversal
        """
        return Node.Range(self, break_at=2)
    
    def __repr__(self) -> str:
        """String representation of node."""
        return f"Node(left={self.m_left is not None}, right={self.m_right is not None})"