### Introduction to Algorithms Tutorial ###

# Attendance: bonus points

class Pos:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __add__(self, other):
        return Pos(self.x + other.x, self.y + other.y)
        # Why not self.x += other.x?

    def __eq__(self, other):
        return isinstance(other, Pos) and self.x == other.x and self.y == other.y
        # Pos(1, 2) == None is False, program won't raise an exception

    def __hash__(self):
        return hash((self.x, self.y))
        # Allows us to put Pos into sets and dicts

    def __repr__(self):
        return f'<{self.x}, {self.y}>'

import collections
from enum import Enum

class Tile(Enum):
    EMPTY = 0
    WALL = 1

class Maze:
    def __init__(self, desc):
        self.start = None
        self.goal = None

        def process_tile(c, pos):
            if c == 'S':
                self.start = pos
            if c == 'G':
                self.goal = pos
            return Tile.WALL if c == '#' else Tile.EMPTY

        self.tiles = [[process_tile(c, Pos(x, y)) for x, c in enumerate(line)] for y, line in enumerate(desc)]
        assert self.start is not None and self.goal is not None, 'maze w/o start and goal'

    def at(self, pos):
        return self.tiles[pos.y][pos.x]

    def print(self, path=None):
        if path is None:
            path = set()

        def tile(t, pos):
            if t == Tile.WALL:
                return '█'
            if pos in path:
                return '.'
            return ' '

        for y, row in enumerate(self.tiles):
            print(''.join(tile(t, Pos(x, y)) for x, t in enumerate(row)))

    def neighbors(self, pos):
        dirs = [Pos(0, -1), Pos(-1, 0), Pos(0, 1), Pos(1, 0)] # up, left, down, right
        result = []
        for d in dirs:
            n = pos + d
            if self.at(n) == Tile.EMPTY:
                result.append(n)
        return result

    def find_dfs_simple(self, vis=None):
        stack = collections.deque()
        stack.append([self.start]) # For simplicity, we store the entire path

        while stack:
            path = stack.pop()
            cur = path[-1]
            if vis: vis.step(stack, path)
            if cur == self.goal:
                return path
            # We don't go back to the previous position; we need
            # to handle the first position which doesn't have a predecessor
            prev = path[-2] if len(path) > 1 else None
            for n in self.neighbors(cur):
                if n != prev: # Works even for None thanks to __eq__
                    stack.append(path + [n])

        return None # No path found

    def find_bfs_simple(self, vis=None):
        queue = collections.deque()
        queue.append([self.start])

        while queue:
            path = queue.popleft() # The only change!
            cur = path[-1]
            if vis: vis.step(queue, path)
            if cur == self.goal:
                return path
            prev = path[-2] if len(path) > 1 else None
            for n in self.neighbors(cur):
                if n != prev:
                    queue.append(path + [n])

        return None

    def find_path(self, vis=None):
        to_explore = collections.deque()
        to_explore.append([self.start])
        visited = set()

        while to_explore:
            path = to_explore.pop() # popleft() for BFS
            cur = path[-1]
            if cur in visited:
                continue # Already arrived here via a different path
            visited.add(cur)
            if vis: vis.step(to_explore, path, visited)
            if cur == self.goal:
                return path
            # Skip already visited tiles
            for n in self.neighbors(cur):
                if n not in visited:
                    to_explore.append(path + [n])

        return None

MAZE1 = [
    '###########',
    '#S#  ##   #',
    '# # ##  # #',
    '# #    ## #',
    '#   ####  #',
    '# # ## # ##',
    '# #    #  #',
    '# ####### #',
    '# #   # # #',
    '#   #   #G#',
    '###########',
]

MAZE2 = [
    '###########',
    '#S#  ##   #',
    '# # ##  # #',
    '# #    ## #',
    '#   ## #  #',
    '###### # ##',
    '#      #  #',
    '# ### ### #', # <-- loop
    '# #   # # #',
    '#   #   #G#',
    '###########',
]

MAZE3 = [
    '###########',
    '#S#  ##   #',
    '# # ##  # #',
    '# #    ## #',
    '#   ## #  #', # <-- loop
    '# #### # ##',
    '#      #  #',
    '# ### ### #', # <-- loop
    '# #   # # #',
    '#   #   #G#',
    '###########',
]

## State Space Solver ##

# Write a function solve(start, goal, f) that can search any state space. solve()
# should take three arguments: a start state, a goal state, and a function f that
# computes the neighbors of any state. solve() should find the shortest possible path
# from the start state to the goal state, and should print out the sequence of states
# along this path, with one state per line. If no solution is possible, it should print
# 'no path'.


import collections

def bfs_list(start, goal, f):
    queue = collections.deque()
    queue.append([start])
    visited = {start}

    while queue:
        l = queue.popleft()
        if l[-1] == goal:
            return l
        for new_state in f(l[-1]):
            if new_state not in visited:
                queue.append(l + [new_state])
                visited.add(new_state)

    return None

class Node:
    def __init__(self, state, prev=None):
        self.state = state
        self.prev = prev

def bfs(start, goal, f):
    queue = collections.deque()
    queue.append(Node(start))
    visited = {start}

    while queue:
        node = queue.popleft()
        if node.state == goal:
            return node
        for new_state in f(node.state):
            if new_state not in visited:
                queue.append(Node(new_state, node))
                visited.add(new_state)

    return None
    # Other possible solution: turn the visited
    # set into a dictionary. The values are the previous
    # states. Use that dictionary to reconstruct the path
    # at the end.

def solve(start, goal, f):
    node = bfs(start, goal, f)
    if node is None:
        print('no path')
        return
    path = []
    while node is not None:
        path.append(node.state)
        node = node.prev
    for s in reversed(path):
        print(s)

## Water Jugs ##

# We have three jugs with capacity 8, 5, and 3 liters. Initially the first
# jug is full of water, and the others are empty.

# We can pour water between the jugs, but they have no markings of any sort,
# so we can pour between two jars only until one of them becomes full or empty.

# What sequence of moves can we make so that the jugs will hold 4, 4, and 0
# liters of water, respectively?

# Write a program that can find the shortest possible sequence.

capacities = (8, 5, 3)
initial_state = (8, 0, 0)
final_state = (4, 4, 0)

def next_states(state):
    new_states = set()
    for start in range(len(state)):
        for end in range(len(state)):
            if start == end:
                continue
            amount = min(capacities[end] - state[end], state[start])
            if amount == 0:
                continue
            new_state = list(state)
            new_state[start] -= amount
            new_state[end] += amount
            new_states.add(tuple(new_state))
    return new_states
