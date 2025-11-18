# SPDX-FileCopyrightText: Copyright (c) 2023 Adrian Kulawik
# SPDX-License-Identifier: MIT

import struct
from typing import Tuple


class Random:
    """
    Pseudorandom number generator using xoshiro256+ algorithm.
    Seeded with SplitMix64 algorithm.
    """
    
    def __init__(self, seed: int = 0):
        """
        Initialize random number generator.
        
        Args:
            seed: Initial seed value (default: 0)
        """
        self.m_state: list[int] = [0, 0, 0, 0]
        self.seed(seed)
    
    def seed(self, seed: int = 0) -> None:
        """
        Seed the random number generator using SplitMix64 algorithm.
        
        Args:
            seed: Seed value
        
        Source: https://prng.di.unimi.it/splitmix64.c
        """
        for i in range(4):
            # SplitMix64 algorithm
            seed = (seed + 0x9e3779b97f4a7c15) & 0xFFFFFFFFFFFFFFFF
            z = seed
            z = ((z ^ (z >> 30)) * 0xbf58476d1ce4e5b9) & 0xFFFFFFFFFFFFFFFF
            z = ((z ^ (z >> 27)) * 0x94d049bb133111eb) & 0xFFFFFFFFFFFFFFFF
            self.m_state[i] = (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF
    
    def get_bit(self) -> bool:
        """
        Generate a random bit (True or False).
        
        Returns:
            bool: Random boolean value
        """
        a, b = self.get32p()
        return a < b
    
    def get_fp32(self) -> float:
        """
        Generate a random float in range [0.0, 1.0).
        
        Returns:
            float: Random float value
        """
        # Generate random uint32 and convert to float [1.0, 2.0), then subtract 1
        i = (self.get32() >> 9) | 0x3F800000
        # Use struct to reinterpret bits as float
        f = struct.unpack('f', struct.pack('I', i))[0]
        return f - 1.0
    
    def get_fp64(self) -> float:
        """
        Generate a random double in range [0.0, 1.0).
        
        Returns:
            float: Random double value
        """
        # Generate random uint64 and convert to double [1.0, 2.0), then subtract 1
        i = (self.get64() >> 12) | 0x3FF0000000000000
        # Use struct to reinterpret bits as double
        d = struct.unpack('d', struct.pack('Q', i))[0]
        return d - 1.0
    
    def get32(self) -> int:
        """
        Generate a random 32-bit unsigned integer.
        
        Returns:
            int: Random 32-bit integer
        """
        return self.get64() & 0xFFFFFFFF
    
    def get64(self) -> int:
        """
        Generate a random 64-bit unsigned integer using xoshiro256+ algorithm.
        
        Returns:
            int: Random 64-bit integer
        
        Source: https://prng.di.unimi.it/xoshiro256plus.c
        """
        # xoshiro256+ algorithm
        result = (self.m_state[0] + self.m_state[3]) & 0xFFFFFFFFFFFFFFFF
        
        t = (self.m_state[1] << 17) & 0xFFFFFFFFFFFFFFFF
        
        self.m_state[2] ^= self.m_state[0]
        self.m_state[3] ^= self.m_state[1]
        self.m_state[1] ^= self.m_state[2]
        self.m_state[0] ^= self.m_state[3]
        
        self.m_state[2] ^= t
        
        # Rotate left by 45 bits
        self.m_state[3] = (((self.m_state[3] << 45) | (self.m_state[3] >> (64 - 45))) 
                          & 0xFFFFFFFFFFFFFFFF)
        
        return result
    
    def get32p(self) -> Tuple[int, int]:
        """
        Generate a pair of random 32-bit unsigned integers.
        
        Returns:
            Tuple[int, int]: Pair of random 32-bit integers
        """
        r = self.get64()
        return ((r >> 32) & 0xFFFFFFFF, r & 0xFFFFFFFF)