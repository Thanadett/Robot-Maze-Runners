"""
maze.py
--------
Defines the Maze class responsible for:
  * Holding the 2D grid of Cell objects.
  * Generating a random, fully-connected maze using the Randomized
    Depth-First Search (a.k.a. Recursive Backtracking) algorithm.
  * Providing helper methods used by the Mouse (movement / collision
    checks) and the PathFinder (neighbor lookups).

The algorithm is implemented ITERATIVELY (using an explicit stack)
rather than recursively, because a 30x30 grid (900 cells) could easily
exceed Python's default recursion limit if implemented recursively.
"""

import random
from modules.core.cell import Cell


class Maze:
    """A rectangular grid-based maze with guaranteed Start -> End connectivity."""

    # Direction vectors: (delta_row, delta_col, opposite_direction)
    DIRS = {
        'N': (-1, 0, 'S'),
        'S': (1, 0, 'N'),
        'E': (0, 1, 'W'),
        'W': (0, -1, 'E'),
    }

    def __init__(self, rows: int = 30, cols: int = 30):
        self.rows = rows
        self.cols = cols
        self.grid = [[Cell(r, c) for c in range(cols)] for r in range(rows)]

        # Exactly one Start cell and one End cell, as required by the spec.
        self.start = (0, 0)
        self.end = (rows - 1, cols - 1)

    # ------------------------------------------------------------------
    # Grid helpers
    # ------------------------------------------------------------------
    def get_cell(self, row: int, col: int):
        """Safely fetch a cell, returning None if out of bounds."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col]
        return None

    # ------------------------------------------------------------------
    # Maze generation: Randomized DFS / Recursive Backtracking (iterative)
    # ------------------------------------------------------------------
    def generate(self):
        """
        Carve a perfect maze (exactly one path between any two cells)
        starting from the Start cell. A perfect maze automatically
        guarantees that a valid Start -> End path always exists, and
        naturally produces dead ends and twisting corridors similar to
        a real maze (i.e. it is NOT completely open).
        """
        stack = []
        start_cell = self.grid[self.start[0]][self.start[1]]
        start_cell.visited = True
        stack.append(start_cell)

        while stack:
            current = stack[-1]
            neighbors = self._unvisited_neighbors(current)

            if neighbors:
                direction, next_cell = random.choice(neighbors)

                # Knock down the wall between current and next_cell
                current.walls[direction] = False
                opposite = self.DIRS[direction][2]
                next_cell.walls[opposite] = False

                next_cell.visited = True
                stack.append(next_cell)
            else:
                # Dead end reached -> backtrack
                stack.pop()

        # Reset the 'visited' flag; it was only needed for generation.
        for row in self.grid:
            for cell in row:
                cell.visited = False

    def _unvisited_neighbors(self, cell: Cell):
        """Return a list of (direction, neighbor_cell) for unvisited neighbors."""
        result = []
        for direction, (dr, dc, _opposite) in self.DIRS.items():
            neighbor = self.get_cell(cell.row + dr, cell.col + dc)
            if neighbor is not None and not neighbor.visited:
                result.append((direction, neighbor))
        return result

    # ------------------------------------------------------------------
    # Movement / collision helpers (used by Mouse and by the collision
    # checking benchmark in Game)
    # ------------------------------------------------------------------
    def can_move(self, row: int, col: int, direction: str) -> bool:
        """True if there is an open passage from (row, col) toward `direction`."""
        cell = self.get_cell(row, col)
        if cell is None:
            return False
        if cell.walls.get(direction, True):
            return False  # wall is blocking that direction

        dr, dc, _opposite = self.DIRS[direction]
        neighbor = self.get_cell(row + dr, col + dc)
        return neighbor is not None

    def get_open_neighbors(self, row: int, col: int):
        """
        Return every neighboring cell reachable from (row, col) without
        crossing a wall. Used by the BFS PathFinder.
        Returns a list of (direction, (n_row, n_col)) tuples.
        """
        result = []
        cell = self.get_cell(row, col)
        if cell is None:
            return result

        for direction, (dr, dc, _opposite) in self.DIRS.items():
            if not cell.walls[direction]:
                nr, nc = row + dr, col + dc
                if self.get_cell(nr, nc) is not None:
                    result.append((direction, (nr, nc)))
        return result
