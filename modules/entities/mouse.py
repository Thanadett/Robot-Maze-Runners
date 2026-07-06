"""
mouse.py
---------
Defines the Mouse class - the autonomous robot-mouse exploring the maze.

The mouse occupies exactly one maze cell (16cm x 16cm, matching the
maze's cell size) and always faces one of four compass directions:
North, East, South or West.

Per the updated specification every one of the four allowed actions
moves the mouse exactly one cell:

  * Forward  -> step one cell in the direction the mouse currently faces.
  * Backward -> step one cell opposite to the direction it faces
                (the mouse "reverses" without spinning around).
  * Left     -> rotate 90 degrees counter-clockwise AND step one cell in
                that new facing direction (turn-and-step, like a real
                micromouse robot).
  * Right    -> rotate 90 degrees clockwise AND step one cell in that
                new facing direction.

Turning happens instantly (it is not itself blocked by walls); only the
one-cell step afterwards can be blocked. If the step is blocked, the
mouse still ends up facing the new direction (for Left/Right) so the
NavigationAlgorithm gets useful feedback, but it does not change cell.
"""


class Mouse:
    """The autonomous mouse navigating the maze one cell at a time."""

    OPPOSITE = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
    LEFT_OF = {'N': 'W', 'W': 'S', 'S': 'E', 'E': 'N'}
    RIGHT_OF = {'N': 'E', 'E': 'S', 'S': 'W', 'W': 'N'}

    def __init__(self, row: int, col: int, orientation: str = 'E'):
        self.row = row
        self.col = col
        self.orientation = orientation  # one of 'N', 'E', 'S', 'W'
        self.steps = 0  # total successful cell-to-cell moves

    # ------------------------------------------------------------------
    # Direction helpers
    # ------------------------------------------------------------------
    def direction_for_action(self, action: str) -> str:
        """
        Translate a relative action ('F', 'L', 'R', 'B') into the absolute
        compass direction it would move toward, given the mouse's CURRENT
        orientation. Does not mutate any state - safe to use for sensing.
        """
        if action == 'F':
            return self.orientation
        if action == 'B':
            return self.OPPOSITE[self.orientation]
        if action == 'L':
            return self.LEFT_OF[self.orientation]
        if action == 'R':
            return self.RIGHT_OF[self.orientation]
        raise ValueError(f"Unknown action: {action}")

    def sense_actions(self, maze) -> dict:
        """
        Return which of the four relative actions are currently legal
        (i.e. not blocked by a wall), WITHOUT moving or turning the
        mouse. This is the mouse's only window into its immediate
        surroundings - exactly the "local wall information" the
        NavigationAlgorithm is allowed to use.
        """
        result = {}
        for action in ('F', 'L', 'R', 'B'):
            direction = self.direction_for_action(action)
            result[action] = maze.can_move(self.row, self.col, direction)
        return result

    # ------------------------------------------------------------------
    # Movement
    # ------------------------------------------------------------------
    def perform_action(self, action: str, maze) -> bool:
        """
        Execute one of the four allowed actions ('F', 'L', 'R', 'B').
        Turning (for L/R) is instantaneous and always succeeds; the
        one-cell step is what can be blocked by a wall.
        Returns True if the mouse actually moved to a new cell.
        """
        direction = self.direction_for_action(action)

        moved = self._attempt_move(maze, direction)

        # Left/Right permanently change facing, whether or not the step
        # itself succeeded (a robot can always turn in place).
        if action in ('L', 'R'):
            self.orientation = direction

        return moved

    def _attempt_move(self, maze, direction: str) -> bool:
        if maze.can_move(self.row, self.col, direction):
            dr, dc, _opposite = maze.DIRS[direction]
            self.row += dr
            self.col += dc
            self.steps += 1
            return True
        return False  # blocked by a wall or maze boundary

    def position(self):
        return (self.row, self.col)
