# SPDX-FileCopyrightText: Copyright (c) 2023 Adrian Kulawik
# SPDX-License-Identifier: MIT

import math
import sys
from typing import List, Optional

from .dgen import Point, Rect, Vec, Input, Output
from .bin_tree import Node
from .heap import MinHeap
from .rand import Random
from .dgen_impl import Cell, Vertex, Tag, RadixSort, Room, Generator, Dir


class GeneratorImpl:
    """Implementation of the dungeon generator with full BSP + A* pathfinding."""
    
    def __init__(self):
        self.gen = Generator()
    
    def clear(self) -> None:
        """Clear all internal data structures."""
        self.gen.m_tags = []
        self.gen.m_rooms = []
        self.gen.m_vertices = []
        self.gen.m_vertexHeap.clear()
        
        if self.gen.m_rootNode is not None:
            self.delete_tree(self.gen.m_rootNode)
            self.gen.m_rootNode = None
    
    def verify(self) -> None:
        """Verify input parameters."""
        if self.gen.m_input is None:
            raise RuntimeError("Pointer to the Input object was null")
        
        if self.gen.m_output is None:
            raise RuntimeError("Pointer to the Output object was null")
        
        inp = self.gen.m_input
        valid = True
        
        valid &= inp.m_width > 0
        valid &= inp.m_height > 0
        valid &= inp.m_minDepth > 0
        valid &= inp.m_maxDepth > 0
        valid &= inp.m_minDepth <= inp.m_maxDepth
        valid &= inp.m_spaceInterdistance >= 0
        valid &= 0.0 <= inp.m_spaceSizeRandomness <= 1.0
        valid &= inp.m_sparseAreaDepth >= 0
        valid &= inp.m_sparseAreaDepth <= inp.m_maxDepth
        valid &= 0.0 <= inp.m_sparseAreaDens <= 1.0
        valid &= 0.0 <= inp.m_sparseAreaProb <= 1.0
        valid &= 0.0 < inp.m_minRoomSize <= 1.0
        valid &= 0.0 < inp.m_maxRoomSize <= 1.0
        valid &= inp.m_minRoomSize <= inp.m_maxRoomSize
        valid &= 0.0 <= inp.m_doubleRoomProb <= 1.0
        valid &= 0.0 <= inp.m_heuristicFactor <= 1.0
        valid &= 0.0 <= inp.m_pathCostFactor <= 1.0
        valid &= inp.m_extraPathCount >= 0
        valid &= inp.m_extraPathDepth >= 0
        valid &= inp.m_extraPathDepth <= inp.m_maxDepth
        
        if not valid:
            raise RuntimeError("Invalid input data")
    
    def prepare(self) -> None:
        """Prepare generator for dungeon creation."""
        inp = self.gen.m_input
        
        self.gen.m_output.m_rooms = []
        self.gen.m_output.m_entrances = []
        self.gen.m_output.m_paths = []
        
        self.gen.m_random.seed(inp.m_seed)
        
        self.gen.m_spaceOffset = inp.m_spaceInterdistance + 1
        self.gen.m_spaceShrink = (self.gen.m_spaceOffset << 1) - 1
        
        self.gen.m_minSpaceSize = int(Generator.s_roomSizeLimit / inp.m_maxRoomSize) + self.gen.m_spaceShrink
        self.gen.m_minSpaceRand = (1.0 - inp.m_spaceSizeRandomness) * 0.5
        
        if inp.m_width <= self.gen.m_minSpaceSize or inp.m_height <= self.gen.m_minSpaceSize:
            raise RuntimeError("Root node is too small")
        
        self.gen.m_rootNode = Node(None, Cell(inp.m_width - 1, inp.m_height - 1))
        
        self.gen.m_targetDepth = 0
        self.gen.m_statusCounter = 1
        self.gen.m_totalRoomCount = 0
        self.gen.m_partialPathCount = 0
        
        self.gen.m_deltaDepth = inp.m_maxDepth - inp.m_minDepth
        self.gen.m_randPathDepth = inp.m_maxDepth - inp.m_extraPathDepth
    
    def generate_tree(self, node: Node, left: int) -> int:
        """Generate BSP tree recursively."""
        inp = self.gen.m_input
        
        node.m_flags |= int(left <= self.gen.m_randPathDepth) << Cell.RANDOM_PATH
        
        if left <= inp.m_sparseAreaDepth:
            node.m_flags |= int(self.gen.m_random.get_fp32() < inp.m_sparseAreaProb) << Cell.SPARSE_AREA
        
        if left == self.gen.m_deltaDepth and self.gen.m_deltaDepth > 0:
            self.gen.m_targetDepth = self.gen.m_random.get32() % (self.gen.m_deltaDepth + 1)
        
        if left <= self.gen.m_targetDepth:
            return self.make_leaf_cell(node)
        
        if node.m_space.w >= node.m_space.h:
            xy_attr, wh_attr = 'x', 'w'
        else:
            xy_attr, wh_attr = 'y', 'h'
        
        c = self.gen.m_random.get_fp32() * inp.m_spaceSizeRandomness + self.gen.m_minSpaceRand
        total_size = getattr(node.m_space, wh_attr)
        rand_size = int(total_size * c)
        
        if rand_size < self.gen.m_minSpaceSize or total_size - rand_size < self.gen.m_minSpaceSize:
            return self.make_leaf_cell(node)
        
        node.m_left = Node(node, Cell())
        node.m_right = Node(node, Cell())
        
        node.m_left.m_space = Rect(node.m_space.x, node.m_space.y, node.m_space.w, node.m_space.h)
        node.m_right.m_space = Rect(node.m_space.x, node.m_space.y, node.m_space.w, node.m_space.h)
        
        setattr(node.m_left.m_space, wh_attr, rand_size)
        setattr(node.m_right.m_space, xy_attr, getattr(node.m_right.m_space, xy_attr) + rand_size)
        setattr(node.m_right.m_space, wh_attr, getattr(node.m_right.m_space, wh_attr) - rand_size)
        
        left -= 1
        l = self.generate_tree(node.m_left, left)
        r = self.generate_tree(node.m_right, left)
        
        node.m_roomOffset = min(node.m_left.m_roomOffset, node.m_right.m_roomOffset)
        node.m_roomCount = node.m_left.m_roomCount + node.m_right.m_roomCount
        node.m_flags |= l & r
        
        return l | r
    
    def make_leaf_cell(self, node: Node) -> int:
        """Create a leaf cell in the BSP tree."""
        space = node.m_space
        
        space.x += self.gen.m_spaceOffset
        space.y += self.gen.m_spaceOffset
        space.w -= self.gen.m_spaceShrink
        space.h -= self.gen.m_spaceShrink
        
        d1 = self.gen.m_spaceOffset - 1
        
        x_min = space.x - self.gen.m_spaceOffset
        y_min = space.y - self.gen.m_spaceOffset
        x_max = space.x + space.w + d1
        y_max = space.y + space.h + d1
        
        tag = Tag(x_max, y_max)
        tag.m_data.m_linkBits = (1 << Dir.NORTH) | (1 << Dir.WEST)
        self.gen.m_tags.append(tag)
        
        tag = Tag(x_min, y_max)
        tag.m_data.m_linkBits = 1 << Dir.NORTH
        self.gen.m_tags.append(tag)
        
        tag = Tag(x_max, y_min)
        tag.m_data.m_linkBits = 1 << Dir.WEST
        self.gen.m_tags.append(tag)
        
        self.gen.m_tags.append(Tag(x_min, y_min))
        
        flags_to_return = 0
        if (node.m_flags & (1 << Cell.SPARSE_AREA)) == 0 or self.gen.m_random.get_fp32() < self.gen.m_input.m_sparseAreaDens:
            flags_to_return = 1 << Cell.CONNECT_ROOMS
            node.m_flags |= 1 << Cell.GENERATE_ROOMS
            node.m_roomOffset = self.gen.m_totalRoomCount
            self.gen.m_totalRoomCount += 1
            node.m_roomCount = 1
        
        return flags_to_return
    
    def generate_rooms(self) -> None:
        """Generate rooms in leaf cells."""
        inp = self.gen.m_input
        
        min_room_size = inp.m_minRoomSize
        diff_room_size = inp.m_maxRoomSize - inp.m_minRoomSize
        
        for node in self.gen.m_rootNode.postorder():
            if (node.m_flags & (1 << Cell.GENERATE_ROOMS)) == 0:
                continue
            
            a = self.gen.m_random.get_fp32() * diff_room_size + min_room_size
            b = self.gen.m_random.get_fp32() * diff_room_size + min_room_size
            
            pri_size = Vec(int(node.m_space.w * a), int(node.m_space.h * b))
            
            if pri_size.x < Generator.s_roomSizeLimit:
                pri_size.x = Generator.s_roomSizeLimit
            if pri_size.y < Generator.s_roomSizeLimit:
                pri_size.y = Generator.s_roomSizeLimit
            
            pri_pos = Vec(node.m_space.x, node.m_space.y)
            rem_size = Vec(node.m_space.w - pri_size.x, node.m_space.h - pri_size.y)
            
            sec_pos = Vec(-1, 0)
            sec_size = Vec(0, 0)
            
            if self.gen.m_random.get_fp32() < inp.m_doubleRoomProb:
                if rem_size.x > rem_size.y:
                    inc_axis, dec_axis = 'x', 'y'
                else:
                    inc_axis, dec_axis = 'y', 'x'
                
                setattr(sec_size, dec_axis, getattr(pri_size, dec_axis) >> 1)
                
                if getattr(sec_size, dec_axis) >= Generator.s_roomSizeLimit:
                    extra = int(getattr(rem_size, inc_axis) * (self.gen.m_random.get_fp32() * diff_room_size + min_room_size))
                    if extra > 0:
                        setattr(sec_size, inc_axis, getattr(pri_size, inc_axis) + extra)
                        setattr(rem_size, inc_axis, getattr(rem_size, inc_axis) - extra)
                        sec_pos = Vec(pri_pos.x, pri_pos.y)
                        
                        c, d = self.gen.m_random.get32p()
                        c %= 3
                        if c < 2:
                            setattr(pri_pos, inc_axis, getattr(pri_pos, inc_axis) + (extra >> c))
                        
                        d %= 3
                        if d < 2:
                            diff_val = (getattr(pri_size, dec_axis) - getattr(sec_size, dec_axis)) >> d
                            setattr(sec_pos, dec_axis, getattr(sec_pos, dec_axis) + diff_val)
            
            c, d = self.gen.m_random.get32p()
            offset = Vec(c % (rem_size.x + 1), d % (rem_size.y + 1))
            
            pos = [Point(), Point()]
            room = Room(node)
            
            room.m_rectBegin = len(self.gen.m_output.m_rooms)
            self.gen.m_output.m_rooms.append(
                Rect(pri_pos.x + offset.x, pri_pos.y + offset.y, pri_size.x, pri_size.y)
            )
            
            room.m_rectEnd = len(self.gen.m_output.m_rooms)
            room.m_pos = Point(
                pri_pos.x + offset.x + (pri_size.x >> 1),
                pri_pos.y + offset.y + (pri_size.y >> 1)
            )
            
            if sec_pos.x == -1:
                rect = self.gen.m_output.m_rooms[room.m_rectBegin]
                e, f = self.gen.m_random.get32p()
                g, h = self.gen.m_random.get32p()
                
                pos[0].x = rect.x + 1 + (e % (rect.w - 2))
                pos[0].y = rect.y + 1 + (f % (rect.h - 2))
                pos[1].x = rect.x + 1 + (g % (rect.w - 2))
                pos[1].y = rect.y + 1 + (h % (rect.h - 2))
            else:
                self.gen.m_output.m_rooms.append(
                    Rect(sec_pos.x + offset.x, sec_pos.y + offset.y, sec_size.x, sec_size.y)
                )
                room.m_rectEnd = len(self.gen.m_output.m_rooms)
                
                rand_bool = self.gen.m_random.get_bit()
                pri_rect = self.gen.m_output.m_rooms[room.m_rectBegin + (1 if rand_bool else 0)]
                sec_rect = self.gen.m_output.m_rooms[room.m_rectBegin + (0 if rand_bool else 1)]
                
                def calculate_pos(p: Point) -> None:
                    e, f = self.gen.m_random.get32p()
                    p.x = pri_rect.x + 1
                    p.y = pri_rect.y + 1
                    
                    if pri_rect.w > sec_rect.w:
                        flag1 = int(sec_rect.x > pri_rect.x)
                        flag2 = int(sec_rect.x + sec_rect.w < pri_rect.x + pri_rect.w)
                        p.x += e % (pri_rect.w - 2 - flag1 - flag2)
                        p.y += f % (pri_rect.h - 2)
                        if p.x >= sec_rect.x:
                            p.x += flag1
                            p.x += int(p.x >= sec_rect.x + sec_rect.w - 1)
                    else:
                        flag1 = int(sec_rect.y > pri_rect.y)
                        flag2 = int(sec_rect.y + sec_rect.h < pri_rect.y + pri_rect.h)
                        p.x += e % (pri_rect.w - 2)
                        p.y += f % (pri_rect.h - 2 - flag1 - flag2)
                        if p.y >= sec_rect.y:
                            p.y += flag1
                            p.y += int(p.y >= sec_rect.y + sec_rect.h - 1)
                
                calculate_pos(pos[0])
                calculate_pos(pos[1])
            
            ent = room.m_entrances
            ent[Dir.NORTH] = Point(pos[0].x, sys.maxsize)
            ent[Dir.EAST] = Point(0, pos[0].y)
            ent[Dir.SOUTH] = Point(pos[1].x, 0)
            ent[Dir.WEST] = Point(sys.maxsize, pos[1].y)
            
            for i in range(room.m_rectBegin, room.m_rectEnd):
                rect = self.gen.m_output.m_rooms[i]
                x_plus_w = rect.x + rect.w
                y_plus_h = rect.y + rect.h
                
                if rect.x <= pos[0].x < x_plus_w and ent[Dir.NORTH].y > rect.y:
                    ent[Dir.NORTH].y = rect.y
                if rect.y <= pos[0].y < y_plus_h and ent[Dir.EAST].x < x_plus_w:
                    ent[Dir.EAST].x = x_plus_w
                if rect.x <= pos[1].x < x_plus_w and ent[Dir.SOUTH].y < y_plus_h:
                    ent[Dir.SOUTH].y = y_plus_h
                if rect.y <= pos[1].y < y_plus_h and ent[Dir.WEST].x > rect.x:
                    ent[Dir.WEST].x = rect.x
            
            room.m_entrances[Dir.EAST].x -= 1
            room.m_entrances[Dir.SOUTH].y -= 1
            
            d0 = self.gen.m_spaceOffset
            d1 = self.gen.m_spaceOffset - 1
            
            x_s, y_s, w_s, h_s = node.m_space.x, node.m_space.y, node.m_space.w, node.m_space.h
            index = node.m_roomOffset
            
            self.gen.m_tags.append(Tag(pos[0].x, y_s - d0, 1 << Dir.WEST, Dir.SOUTH, index))
            self.gen.m_tags.append(Tag(x_s + w_s + d1, pos[0].y, 1 << Dir.NORTH, Dir.WEST, index))
            self.gen.m_tags.append(Tag(pos[1].x, y_s + h_s + d1, 1 << Dir.WEST, Dir.NORTH, index))
            self.gen.m_tags.append(Tag(x_s - d0, pos[1].y, 1 << Dir.NORTH, Dir.EAST, index))
            
            self.gen.m_rooms.append(room)
    
    def create_vertices(self) -> None:
        """Create vertices for pathfinding graph."""
        rs = RadixSort(len(self.gen.m_tags))
        rs.sort(self.gen.m_tags, len(self.gen.m_tags))
        
        count = 0
        pos = sys.maxsize
        
        for tag in self.gen.m_tags:
            count += (pos != tag.m_pos)
            pos = tag.m_pos
        
        rev_tags = [None] * count
        self.gen.m_vertices = [Vertex() for _ in range(count)]
        
        # Initialize vertices with Point
        for v in self.gen.m_vertices:
            v.m_pos = Point()
            v.m_links = [Vertex.s_sentinel] * 4
        
        rev_tag_idx = -1
        vertex_idx = -1
        
        pri = [Vertex.s_sentinel, Vertex.s_sentinel]
        sec = [Vertex.s_sentinel, Vertex.s_sentinel]
        
        pos = sys.maxsize
        for tag in self.gen.m_tags:
            diff = (pos != tag.m_pos)
            
            pos = tag.m_pos
            vertex_idx += diff
            rev_tag_idx += diff
            
            x_pos = pos >> 32
            
            rev_tags[rev_tag_idx] = Tag(0, 0)
            rev_tags[rev_tag_idx].m_pos = (pos << 32) | x_pos
            rev_tags[rev_tag_idx].m_vertex = self.gen.m_vertices[vertex_idx]
            
            vertex = self.gen.m_vertices[vertex_idx]
            vertex.m_pos.x = int(x_pos)
            vertex.m_pos.y = int(pos & 0xFFFFFFFF)
            vertex.m_path |= tag.m_data.m_linkBits
            
            pri[1] = vertex
            sec[1] = self.gen.m_rooms[tag.m_data.m_index] if tag.m_data.m_hasIndex else Vertex.s_sentinel
            
            exists = tag.m_data.m_hasIndex
            
            pri[exists].m_links[tag.m_data.m_origin] = sec[exists]
            sec[exists].m_links[tag.m_data.m_origin ^ 0b10] = pri[exists]
        
        self.gen.m_tags = []
        
        for crr in self.gen.m_vertices:
            exists = (crr.m_path >> Dir.NORTH) & 1
            
            pri[1] = crr
            pri[exists].m_links[Dir.NORTH] = sec[exists]
            sec[exists].m_links[Dir.SOUTH] = pri[exists]
            sec[1] = pri[1]
        
        rs.sort(rev_tags, len(rev_tags))
        
        for tag in rev_tags:
            crr = tag.m_vertex
            exists = (crr.m_path >> Dir.WEST) & 1
            
            pri[1] = crr
            pri[exists].m_links[Dir.WEST] = sec[exists]
            sec[exists].m_links[Dir.EAST] = pri[exists]
            sec[1] = pri[1]
            
            crr.m_path = 0
    
    def find_paths(self) -> None:
        """Find paths between rooms using A* algorithm."""
        inp = self.gen.m_input
        
        for node in self.gen.m_rootNode.postorder():
            if (node.m_flags & (1 << Cell.CONNECT_ROOMS)) == 0:
                continue
            
            if node.m_flags & (1 << Cell.RANDOM_PATH):
                left_index = node.m_left.m_roomOffset
                left_count = node.m_left.m_roomCount
                
                right_index = node.m_right.m_roomOffset
                right_count = node.m_right.m_roomCount
                
                if left_count > 1:
                    left_index += self.gen.m_random.get32() % left_count
                if right_count > 1:
                    right_index += self.gen.m_random.get32() % right_count
                
                self.find_path(self.gen.m_rooms[left_index], self.gen.m_rooms[right_index])
            else:
                n = inp.m_extraPathCount + 1
                d = inp.m_extraPathCount + 2
                
                x_l, y_l, w_l, h_l = (node.m_left.m_space.x, node.m_left.m_space.y,
                                      node.m_left.m_space.w, node.m_left.m_space.h)
                x_r, y_r, w_r, h_r = (node.m_right.m_space.x, node.m_right.m_space.y,
                                      node.m_right.m_space.w, node.m_right.m_space.h)
                
                while n > 0:
                    if x_l + w_l <= x_r:
                        center = Point(x_r, y_r + n * h_r // d)
                    else:
                        center = Point(x_r + n * w_r // d, y_r)
                    
                    left_index = self.get_nearest_room_to(center, node.m_left)
                    right_index = self.get_nearest_room_to(center, node.m_right)
                    
                    self.find_path(self.gen.m_rooms[left_index], self.gen.m_rooms[right_index])
                    n -= 1
    
    def find_path(self, start: Room, stop: Room) -> None:
        """Find a single path between two rooms using A* algorithm."""
        inp = self.gen.m_input
        
        factors = [1.0, inp.m_pathCostFactor]
        vertex = start
        start.m_gcost = 0
        
        while True:
            vertex.m_status = self.gen.m_statusCounter + 1
            room = vertex.to_room()
            
            for i in range(4):
                adjacent = vertex.m_links[i]
                if adjacent.m_status > self.gen.m_statusCounter:
                    continue
                
                if room is None:
                    adj_room = adjacent.to_room()
                    p1 = vertex.m_pos
                    p2 = adj_room.m_entrances[i ^ 0b10] if adj_room is not None else adjacent.m_pos
                else:
                    p1 = adjacent.m_pos
                    p2 = room.m_entrances[i]
                
                diff = float(abs(p1.x - p2.x) + abs(p1.y - p2.y))
                new_g_cost = vertex.m_gcost + diff * factors[(vertex.m_path >> i) & 1]
                
                if adjacent.m_status < self.gen.m_statusCounter:
                    dx = stop.m_pos.x - adjacent.m_pos.x
                    dy = stop.m_pos.y - adjacent.m_pos.y
                    dist = math.sqrt(float(dx * dx + dy * dy))
                    
                    adjacent.m_hcost = dist * inp.m_heuristicFactor
                    adjacent.m_status = self.gen.m_statusCounter
                    adjacent.m_origin = i
                    adjacent.m_gcost = new_g_cost
                    
                    self.gen.m_vertexHeap.push(new_g_cost + adjacent.m_hcost, adjacent)
                elif new_g_cost < adjacent.m_gcost:
                    adjacent.m_origin = i
                    adjacent.m_gcost = new_g_cost
                    self.gen.m_vertexHeap.push(new_g_cost + adjacent.m_hcost, adjacent)
            
            while True:
                vertex = self.gen.m_vertexHeap.top_object()
                self.gen.m_vertexHeap.pop()
                if vertex.m_status <= self.gen.m_statusCounter:
                    break
            
            if vertex == stop:
                break
        
        self.gen.m_statusCounter += 2
        self.gen.m_vertexHeap.clear()
        
        while True:
            origin = vertex.m_origin
            real_origin = origin ^ 0b10
            
            vertex.m_path |= 1 << real_origin
            vertex = vertex.m_links[real_origin]
            vertex.m_path |= 1 << origin
            
            if vertex == start:
                break
    
    def optimize_vertices(self) -> None:
        """Optimize vertex placement by removing unnecessary vertices."""
        inp = self.gen.m_input
        
        mask_ew = 0b1010 if inp.m_generateFewerPaths else 0b1111
        mask_ns = 0b0101 if inp.m_generateFewerPaths else 0b1111
        
        for vertex in self.gen.m_vertices:
            path = vertex.m_path
            links = vertex.m_links
            
            if path == 0:
                vertex.unlink()
                continue
            
            if (path & mask_ew) == 0b1010:
                east = links[Dir.EAST]
                west = links[Dir.WEST]
                
                if east.to_room() is None or west.to_room() is None:
                    east.m_links[Dir.WEST] = west
                    west.m_links[Dir.EAST] = east
                    links[Dir.EAST] = Vertex.s_sentinel
                    links[Dir.WEST] = Vertex.s_sentinel
                    path &= ~0b1010
                    vertex.m_path = path
                    if path == 0:
                        vertex.unlink()
                        continue
            
            if (path & mask_ns) == 0b0101:
                north = links[Dir.NORTH]
                south = links[Dir.SOUTH]
                
                if north.to_room() is None or south.to_room() is None:
                    north.m_links[Dir.SOUTH] = south
                    south.m_links[Dir.NORTH] = north
                    links[Dir.NORTH] = Vertex.s_sentinel
                    links[Dir.SOUTH] = Vertex.s_sentinel
                    path &= ~0b0101
                    vertex.m_path = path
                    if path == 0:
                        vertex.unlink()
                        continue
            
            self.gen.m_partialPathCount += ((path >> Dir.NORTH) & 1) + ((path >> Dir.EAST) & 1)
    
    def generate_output(self) -> None:
        """Generate final output data."""
        for room in self.gen.m_rooms:
            if room.m_path & (1 << Dir.NORTH):
                ent = room.m_entrances[Dir.NORTH]
                ext = room.m_links[Dir.NORTH].m_pos
                self.gen.m_output.m_entrances.append(Point(ent.x, ent.y))
                self.gen.m_output.m_paths.append((Point(ext.x, ext.y), Vec(0, ent.y - ext.y)))
            
            if room.m_path & (1 << Dir.EAST):
                ent = room.m_entrances[Dir.EAST]
                ext = room.m_links[Dir.EAST].m_pos
                self.gen.m_output.m_entrances.append(Point(ent.x, ent.y))
                self.gen.m_output.m_paths.append((Point(ext.x, ext.y), Vec(ent.x - ext.x, 0)))
            
            if room.m_path & (1 << Dir.SOUTH):
                ent = room.m_entrances[Dir.SOUTH]
                ext = room.m_links[Dir.SOUTH].m_pos
                self.gen.m_output.m_entrances.append(Point(ent.x, ent.y))
                self.gen.m_output.m_paths.append((Point(ext.x, ext.y), Vec(0, ent.y - ext.y)))
                room.m_links[Dir.SOUTH].m_path &= ~(1 << Dir.NORTH)
            
            if room.m_path & (1 << Dir.WEST):
                ent = room.m_entrances[Dir.WEST]
                ext = room.m_links[Dir.WEST].m_pos
                self.gen.m_output.m_entrances.append(Point(ent.x, ent.y))
                self.gen.m_output.m_paths.append((Point(ext.x, ext.y), Vec(ent.x - ext.x, 0)))
                room.m_links[Dir.WEST].m_path &= ~(1 << Dir.EAST)
        
        for vertex in self.gen.m_vertices:
            x_crr, y_crr = vertex.m_pos.x, vertex.m_pos.y
            
            if vertex.m_path & (1 << Dir.NORTH):
                x_adj = vertex.m_links[Dir.NORTH].m_pos.x
                y_adj = vertex.m_links[Dir.NORTH].m_pos.y
                self.gen.m_output.m_paths.append((Point(x_crr, y_crr), Vec(x_adj - x_crr, y_adj - y_crr)))
            
            if vertex.m_path & (1 << Dir.EAST):
                x_adj = vertex.m_links[Dir.EAST].m_pos.x
                y_adj = vertex.m_links[Dir.EAST].m_pos.y
                self.gen.m_output.m_paths.append((Point(x_crr, y_crr), Vec(x_adj - x_crr, y_adj - y_crr)))
    
    @staticmethod
    def delete_tree(node: Optional[Node]) -> None:
        """Recursively delete a BSP tree."""
        if node is None or node.m_left is None:
            return
        
        GeneratorImpl.delete_tree(node.m_right)
        GeneratorImpl.delete_tree(node.m_left)
        
        node.m_left = None
        node.m_right = None
    
    @staticmethod
    def get_nearest_room_to(point: Point, node: Optional[Node]) -> int:
        """Get the index of the nearest room to a given point."""
        if node is None or node.m_left is None:
            return node.m_roomOffset
        
        x_l, y_l, w_l, h_l = node.m_left.m_space.x, node.m_left.m_space.y, node.m_left.m_space.w, node.m_left.m_space.h
        x_r, y_r, w_r, h_r = node.m_right.m_space.x, node.m_right.m_space.y, node.m_right.m_space.w, node.m_right.m_space.h
        
        l = abs(x_l + (w_l >> 1) - point.x) + abs(y_l + (h_l >> 1) - point.y)
        r = abs(x_r + (w_r >> 1) - point.x) + abs(y_r + (h_r >> 1) - point.y)
        
        s_max_offset = sys.maxsize
        next_nodes = [node.m_left, node.m_right]
        
        offset = GeneratorImpl.get_nearest_room_to(point, next_nodes[l > r])
        return offset if offset != s_max_offset else GeneratorImpl.get_nearest_room_to(point, next_nodes[l <= r])
    
    def generate(self, input_data: Input, output: Output) -> None:
        """Main generation function - executes full BSP + A* pathfinding pipeline."""
        self.gen.m_input = input_data
        self.gen.m_output = output
        
        self.clear()
        self.verify()
        self.prepare()
        self.generate_tree(self.gen.m_rootNode, self.gen.m_input.m_maxDepth)
        self.generate_rooms()
        self.create_vertices()
        self.find_paths()
        self.optimize_vertices()
        self.generate_output()


def get_example_input_impl() -> Input:
    """Returns example input data, useful for testing."""
    inp = Input()
    
    inp.m_seed = 0
    inp.m_width = 80
    inp.m_height = 60
    inp.m_minDepth = 3
    inp.m_maxDepth = 4
    inp.m_spaceInterdistance = 1
    inp.m_spaceSizeRandomness = 0.35
    inp.m_sparseAreaDepth = 1
    inp.m_sparseAreaDens = 0.4
    inp.m_sparseAreaProb = 0.2
    inp.m_minRoomSize = 0.45
    inp.m_maxRoomSize = 0.75
    inp.m_doubleRoomProb = 0.35
    inp.m_heuristicFactor = 0.4
    inp.m_pathCostFactor = 0.4
    inp.m_extraPathCount = 2
    inp.m_extraPathDepth = 2
    inp.m_generateFewerPaths = True
    
    return inp


def generate_impl(input_data: Input, output: Output) -> None:
    """Generates a dungeon using full BSP + A* algorithm."""
    generator = GeneratorImpl()
    generator.generate(input_data, output)