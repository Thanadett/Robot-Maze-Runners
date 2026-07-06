"""
navigation_algorithm.py
------------------------
Replaces pathfinder.py.

Defines NavigationAlgorithm - an abstract base class for autonomous,
purely-local maze exploration - plus two concrete implementations:

  * GreedySmellNavigator : "chemotaxis" style hill-climbing that
    estimates the compass direction of the cheese purely from how the
    smell (Manhattan) distance changes after each step, while treating
    exploration (visit counts + a short-term tabu window) as the
    primary driver and the smell gradient as a tie-breaker, so the
    mouse actively favors unexplored cells over repeating small loops.

  * WallFollowerNavigator : classic right-hand-rule wall follower,
    included to demonstrate that new algorithms can be dropped in
    without touching Game/Mouse/Renderer.

CRITICAL DESIGN CONSTRAINT
---------------------------
A NavigationAlgorithm never receives the Maze or Cheese objects. It only
ever sees a small "observation" dictionary built by the caller (Game),
containing exactly what a real robot mouse could sense:

    {
        "position":        (row, col),      # its own location
        "orientation":      'N'/'E'/'S'/'W', # its own facing
        "smell_distance":   int,             # Manhattan distance NOW
        "open_actions":     {"F": bool, "L": bool, "R": bool, "B": bool},
    }

It has no access to the maze grid, no access to cheese coordinates, and
never computes a global shortest path. All it may keep is its own
lightweight memory (visited cells, movement history, previous smell
distance, and a belief about which compass directions are promising).
"""

import time
import random
from collections import deque

ACTIONS = ('F', 'L', 'R', 'B')

# Compass helpers (kept local to this module so NavigationAlgorithm never
# needs to import Mouse/Maze internals - it only reasons about directions
# as plain strings).
OPPOSITE = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
DELTA = {'N': (-1, 0), 'S': (1, 0), 'E': (0, 1), 'W': (0, -1)}


class NavigationAlgorithm:
    """
    Abstract base class for all autonomous navigation strategies.

    Subclasses implement `decide(observation)` and may override
    `after_move(...)` to update their own memory. The base class
    provides the shared memory structures (visited cells, movement
    history, previous smell distance) and the decision-time bookkeeping
    used for the HUD's "computation time" metric, so new algorithms
    (Bug Algorithm, Hill Climbing variants, etc.) can be added by only
    writing the decision logic itself.
    """

    name = "Base Navigation Algorithm"

    def __init__(self):
        self.reset()

    # ------------------------------------------------------------------
    # Memory management
    # ------------------------------------------------------------------
    def reset(self):
        """Clear all memory - called at the start of every new maze/run."""
        self.visited = {}            # (row, col) -> visit count (unbounded, full memory)
        self.history = deque(maxlen=30)  # last N positions - short-term "tabu" window
        self.last_distance = None    # smell distance before the last move
        self.previous_position = None  # the cell occupied just before the current one
        self._decision_times_ms = []  # for the average computation-time HUD stat

    @property
    def average_decision_time_ms(self) -> float:
        if not self._decision_times_ms:
            return 0.0
        return sum(self._decision_times_ms) / len(self._decision_times_ms)

    # ------------------------------------------------------------------
    # Public API used by Game
    # ------------------------------------------------------------------
    def decide(self, observation: dict) -> str:
        """
        Time-boxed wrapper around `_choose_action`. Returns one of
        'F', 'L', 'R', 'B'. Subclasses should implement `_choose_action`
        rather than overriding this method directly.
        """
        t0 = time.perf_counter()
        action = self._choose_action(observation)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self._decision_times_ms.append(elapsed_ms)
        return action

    def after_move(self, observation: dict, action: str, moved: bool,
                    new_position: tuple, new_distance: int):
        """
        Called by Game right after the chosen action has been applied to
        the mouse, so the algorithm can update its memory. `observation`
        is the observation that was passed to `decide()` (i.e. the state
        BEFORE the move); `new_position`/`new_distance` describe the
        state AFTER the move.
        """
        if moved:
            self.previous_position = observation["position"]  # the cell we just left
            self.visited[new_position] = self.visited.get(new_position, 0) + 1
            self.history.append(new_position)
        self.last_distance = new_distance

    # ------------------------------------------------------------------
    # Subclass hook
    # ------------------------------------------------------------------
    def _choose_action(self, observation: dict) -> str:
        raise NotImplementedError


class GreedySmellNavigator(NavigationAlgorithm):
    """
    Chemotaxis-inspired greedy / hill-climbing navigator with strong
    exploration behaviour.

    The mouse cannot ask "how far is the cheese from each neighboring
    cell" - the smell sensor only ever reports the distance from the
    cell the mouse is CURRENTLY standing on. However, because moving one
    cell always changes exactly one coordinate (row XOR col) by exactly
    one unit, the Manhattan distance always changes by exactly +1 or -1
    after a real (successful) move. By comparing the distance before and
    after a step in a known compass direction, the mouse can infer,
    without ever learning the cheese's coordinates, whether that
    compass direction is "toward" or "away from" the cheese along that
    axis. Two such probes (one row-axis move, one col-axis move) are
    enough to fully determine a productive heading, similar to gradient
    estimation / hill climbing on the smell field.

    Decision policy, applied in this order, every step:

      1. Never take an action that only leads BACK to the cell the
         mouse just came from ("unnecessary immediate backtracking"),
         unless it is the only option available.
      2. Among what is left, strongly prefer cells that are NOT among
         the last 30 visited positions (a short-term "tabu" window).
         This is what actually breaks small cycles: a cell's raw
         lifetime visit count can stay tied between two loop members
         forever, but a recency-based tabu forces the mouse out of the
         loop as soon as ANY non-recent option exists.
      3. Among the surviving candidates, sort primarily by the
         destination cell's total visit count (fewer visits = more
         exploration value) - this is the "prefer less-visited cells
         even if the smell distance is temporarily slightly worse"
         requirement.
      4. Only as a tie-breaker between equally-(un)explored options do
         we fall back on the smell-gradient belief, then a small random
         term so ties aren't always resolved identically.
    """

    name = "Greedy Smell-Gradient Hill Climbing"

    def reset(self):
        super().reset()
        # Belief about which compass direction reduces distance along
        # each axis. None means "not yet observed".
        self.belief = {'row': None, 'col': None}  # e.g. {'row': 'N', 'col': 'E'}

    def _choose_action(self, observation: dict) -> str:
        position = observation["position"]
        orientation = observation["orientation"]
        open_actions = observation["open_actions"]

        candidates = [a for a in ACTIONS if open_actions.get(a)]
        if not candidates:
            # Should not happen in a perfect maze (the direction the
            # mouse just arrived from is always open), but fall back
            # to Forward defensively.
            return 'F'

        def absolute_direction(action):
            return self._direction_for_action(orientation, action)

        def target_cell(action):
            dr, dc = DELTA[absolute_direction(action)]
            return (position[0] + dr, position[1] + dc)

        # --- Step 1: no unnecessary immediate backtracking ---------------
        # Avoid trivially bouncing straight back into the cell we just
        # came from (this is what caused an infinite loop at dead ends,
        # since stepping Backward does not rotate the mouse). Only allow
        # it when there is genuinely no other option.
        non_backtrack = [a for a in candidates if target_cell(a) != self.previous_position]
        if non_backtrack:
            candidates = non_backtrack

        # --- Step 2: short-term tabu window to break small cycles --------
        # A cell's lifetime visit count alone is not enough to escape a
        # tight loop (counts can rise together, in lock-step, for every
        # cell in the cycle). Recency is what breaks it: prefer any
        # candidate that is not among the last 30 visited cells.
        not_recent = [a for a in candidates if target_cell(a) not in self.history]
        if not_recent:
            candidates = not_recent

        # --- Step 3 & 4: fewest visits first, then smell gradient ---------
        def score(action):
            direction = absolute_direction(action)
            axis = 'row' if direction in ('N', 'S') else 'col'
            belief_dir = self.belief[axis]

            if belief_dir is None:
                gradient_score = 0          # unknown axis - neutral
            elif belief_dir == direction:
                gradient_score = 1          # matches believed-good direction
            else:
                gradient_score = -1         # opposite of believed-good direction

            visit_count = self.visited.get(target_cell(action), 0)

            # Lexicographic on purpose here (unlike the earlier blended
            # version): exploration value (visit_count) must always
            # dominate the smell gradient, per spec - a less-visited
            # cell is preferred even if the gradient temporarily favors
            # a different, already-explored direction. The gradient only
            # breaks ties between equally-unexplored options, and a tiny
            # random term breaks any remaining exact ties.
            return (visit_count, -gradient_score, random.random())

        candidates.sort(key=score)
        return candidates[0]

    def after_move(self, observation, action, moved, new_position, new_distance):
        if moved:
            direction = self._direction_for_action(observation["orientation"], action)
            axis = 'row' if direction in ('N', 'S') else 'col'
            old_distance = observation["smell_distance"]
            delta = new_distance - old_distance  # always exactly +1 or -1

            if delta < 0:
                # This compass direction reduced the distance -> good.
                self.belief[axis] = direction
            elif delta > 0:
                # This compass direction increased the distance -> the
                # cheese must be the other way along this axis.
                self.belief[axis] = OPPOSITE[direction]

        super().after_move(observation, action, moved, new_position, new_distance)

    @staticmethod
    def _direction_for_action(orientation, action):
        left_of = {'N': 'W', 'W': 'S', 'S': 'E', 'E': 'N'}
        right_of = {'N': 'E', 'E': 'S', 'S': 'W', 'W': 'N'}
        if action == 'F':
            return orientation
        if action == 'B':
            return OPPOSITE[orientation]
        if action == 'L':
            return left_of[orientation]
        if action == 'R':
            return right_of[orientation]
        raise ValueError(f"Unknown action: {action}")


class WallFollowerNavigator(NavigationAlgorithm):
    """
    Classic right-hand-rule wall follower: always try to turn toward
    the wall on the mouse's right first, then Forward, then Left, then
    Backward as a last resort. Guaranteed to eventually reach any cell
    reachable in a perfect (loop-free) maze, at the cost of not being
    distance-aware. Included mainly to demonstrate that additional
    NavigationAlgorithm subclasses plug in with zero changes elsewhere.

    Note on Backward: stepping Backward reverses the mouse without
    spinning its chassis around (see mouse.py), so the mouse's reported
    `orientation` does NOT flip after a Backward step. A right-hand-rule
    follower that blindly used that raw orientation would walk straight
    back into the dead end it just backed out of, forever. To stay
    faithful to "only local information", this class keeps its own
    lightweight `belief_orientation` - the compass direction it last
    travelled in - and reasons about "right/forward/left" relative to
    that travel direction instead of the chassis orientation.
    """

    name = "Right-Hand Wall Follower"

    LEFT_OF = {'N': 'W', 'W': 'S', 'S': 'E', 'E': 'N'}
    RIGHT_OF = {'N': 'E', 'E': 'S', 'S': 'W', 'W': 'N'}

    def reset(self):
        super().reset()
        self.belief_orientation = None  # compass direction of last travel

    def _choose_action(self, observation: dict) -> str:
        true_orientation = observation["orientation"]
        open_actions = observation["open_actions"]

        if self.belief_orientation is None:
            self.belief_orientation = true_orientation

        # Right-hand-rule preference, expressed as absolute compass
        # directions relative to the believed travel direction.
        preferred_directions = [
            self.RIGHT_OF[self.belief_orientation],
            self.belief_orientation,
            self.LEFT_OF[self.belief_orientation],
            OPPOSITE[self.belief_orientation],
        ]

        for direction in preferred_directions:
            action = self._action_for_direction(true_orientation, direction)
            if open_actions.get(action):
                self.belief_orientation = direction
                return action

        return 'F'  # unreachable in a perfect maze, kept as a safe default

    @staticmethod
    def _action_for_direction(true_orientation, target_direction):
        """Inverse of Mouse.direction_for_action: which relative action
        moves the mouse toward `target_direction`, given its TRUE
        current chassis orientation."""
        left_of = {'N': 'W', 'W': 'S', 'S': 'E', 'E': 'N'}
        right_of = {'N': 'E', 'E': 'S', 'S': 'W', 'W': 'N'}
        if target_direction == true_orientation:
            return 'F'
        if target_direction == OPPOSITE[true_orientation]:
            return 'B'
        if target_direction == left_of[true_orientation]:
            return 'L'
        if target_direction == right_of[true_orientation]:
            return 'R'
        raise ValueError("Unreachable direction mapping")