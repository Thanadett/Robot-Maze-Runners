"""
cell.py
--------
Defines the Cell class, the atomic building block of the Maze.

Each Cell knows about the four walls (North, South, East, West) that
surround it. During maze generation, walls are removed (carved) to create
passages between adjacent cells.
"""


class Cell:
    """Represents a single 16cm x 16cm cell inside the maze grid."""

    def __init__(self, row: int, col: int):
        self.row = row
        self.col = col

        # All four walls start "up" (present). Maze generation carves
        # passages by setting the relevant wall(s) to False.
        self.walls = {'N': True, 'S': True, 'E': True, 'W': True}

        # Used only internally during maze generation (Randomized DFS)
        # to track which cells have already been carved.
        self.visited = False

    def __repr__(self):
        return f"Cell(row={self.row}, col={self.col}, walls={self.walls})"
