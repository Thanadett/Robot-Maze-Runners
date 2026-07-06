"""
cheese.py
----------
Defines the Cheese class - a simple data holder representing the goal
object placed at the maze's End cell.
"""


class Cheese:
    """The goal item. Reaching its cell wins the game."""

    def __init__(self, row: int, col: int):
        self.row = row
        self.col = col

    def position(self):
        return (self.row, self.col)
