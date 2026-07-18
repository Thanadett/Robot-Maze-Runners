"""
game.py
--------
Defines the Game class - the top-level orchestrator that:
  * Initializes Pygame and all game objects (Maze, Mouse, Cheese,
    NavigationAlgorithm, Timer, Renderer).
  * Measures and stores the required performance metrics.
  * Runs the main event/update/render loop.
  * Feeds the mouse's LOCAL observations (never the full maze) to the
    NavigationAlgorithm, applies its chosen action, and advances the
    autonomous exploration one cell at a time.
  * Handles input, win/lose state transitions, and restarting.
"""

import sys
import time

import pygame

from modules.core.maze import Maze
from modules.entities.mouse import Mouse
from modules.entities.cheese import Cheese
from modules.ai.navigation_algorithm import GreedySmellNavigator
from modules.core.timer import Timer
from modules.rendering.renderer import Renderer

# Game states
STATE_PLAYING = "playing"
STATE_WIN = "win"
STATE_GAME_OVER = "game_over"

FPS = 60
TIME_LIMIT_SECONDS = 180
MAZE_ROWS = 30
MAZE_COLS = 30

# How often (in milliseconds) the mouse makes one navigation decision /
# one-cell move. A 30x30 unknown maze can take several thousand local
# exploration steps to solve (unlike a BFS shortest path), so this needs
# to be fast enough to comfortably fit inside the 180-second time limit
# while still being visibly followable on screen.
MOVE_INTERVAL_MS = 200


def manhattan_distance(pos_a, pos_b) -> int:
    """Manhattan (taxicab) distance between two (row, col) positions."""
    return abs(pos_a[0] - pos_b[0]) + abs(pos_a[1] - pos_b[1])


class Game:
    """Top-level game controller."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Maze Mouse - Find the Cheese")

        self.clock = pygame.time.Clock()
        self.state = STATE_PLAYING
        self.ai_running = False  # AI starts paused; SPACE starts/pauses it
        self.move_accumulator_ms = 0.0

        # Timing dict is populated by _initialize_level()
        self.timings = {}
        self._initialize_level()

        self.screen = pygame.display.set_mode((self.renderer.screen_w, self.renderer.screen_h))

    # ------------------------------------------------------------------
    # Initialization (also (re)used by Restart)
    # ------------------------------------------------------------------
    def _initialize_level(self):
        """
        Builds a brand new maze + mouse + cheese + navigator, measuring
        the required timing metrics along the way (all in milliseconds).
        """
        total_start = time.perf_counter()

        # 1) Maze generation time -------------------------------------------------
        t0 = time.perf_counter()
        self.maze = Maze(MAZE_ROWS, MAZE_COLS)
        self.maze.generate()
        t_maze_gen = (time.perf_counter() - t0) * 1000.0

        # 2) Navigation algorithm setup --------------------------------------------
        # (The actual "navigation decision time" metric is measured live,
        # per-move, as the mouse explores - see _step_navigation().)
        self.navigator = GreedySmellNavigator()

        # 3) Rendering initialization time ---------------------------------------
        t0 = time.perf_counter()
        self.renderer = Renderer(self.maze)
        t_render_init = (time.perf_counter() - t0) * 1000.0

        # 4) Collision checking time ----------------------------------------------
        # Benchmark: verify wall/passage consistency for every cell in all four
        # directions (900 cells * 4 directions = 3600 collision checks).
        t0 = time.perf_counter()
        for row in range(self.maze.rows):
            for col in range(self.maze.cols):
                for direction in ("N", "S", "E", "W"):
                    self.maze.can_move(row, col, direction)
        t_collision = (time.perf_counter() - t0) * 1000.0

        # Mouse & Cheese are placed at Start / End respectively.
        self.mouse = Mouse(self.maze.start[0], self.maze.start[1], orientation='E')
        self.cheese = Cheese(self.maze.end[0], self.maze.end[1])

        # Mark the starting cell as the first point of the (brand new,
        # empty) exploration trail so it's visible even before the mouse
        # takes its first step.
        self.renderer.add_explored_step(self.mouse.position(), self.mouse.position())

        self.timer = Timer(TIME_LIMIT_SECONDS)
        self.state = STATE_PLAYING
        self.ai_running = False
        self.move_accumulator_ms = 0.0
        self.success_time = None

        # Live HUD stats updated as the mouse explores.
        self.smell_distance = manhattan_distance(self.mouse.position(), self.cheese.position())
        self.current_action = "-"

        t_total_init = (time.perf_counter() - total_start) * 1000.0

        self.timings = {
            "t_maze_gen": t_maze_gen,
            "t_render_init": t_render_init,
            "t_collision": t_collision,
            "t_total_init": t_total_init,
        }

    def restart(self):
        self._initialize_level()

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS)
            running = self._handle_events()
            self._update(dt)
            self._check_win_lose()
            self._render()
        pygame.quit()
        sys.exit()

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------
    def _handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False

                if event.key == pygame.K_r:
                    self.restart()
                    continue

                if event.key == pygame.K_SPACE:
                    if self.state == STATE_PLAYING:
                        self.ai_running = not self.ai_running
                        if self.ai_running:
                            self.timer.start()
                    continue
        return True

    # ------------------------------------------------------------------
    # Autonomous navigation step
    # ------------------------------------------------------------------
    def _update(self, dt_ms):
        if self.state != STATE_PLAYING or not self.ai_running:
            return

        self.move_accumulator_ms += dt_ms
        while self.move_accumulator_ms >= MOVE_INTERVAL_MS:
            self.move_accumulator_ms -= MOVE_INTERVAL_MS
            self._step_navigation()
            if self.state != STATE_PLAYING:
                break

    def _step_navigation(self):
        """
        One full sense -> decide -> act -> update-memory cycle.

        Only LOCAL information is ever handed to the NavigationAlgorithm:
        the mouse's own position/orientation, the current smell distance,
        and which of the four relative actions are open right now. The
        Maze and Cheese objects themselves are never passed to it.
        """
        position = self.mouse.position()
        self.smell_distance = manhattan_distance(position, self.cheese.position())

        observation = {
            "position": position,
            "orientation": self.mouse.orientation,
            "smell_distance": self.smell_distance,
            "open_actions": self.mouse.sense_actions(self.maze),
        }

        action = self.navigator.decide(observation)
        self.current_action = action

        moved = self.mouse.perform_action(action, self.maze)

        # Extend the debug exploration trail every time the mouse
        # actually moves to a new cell, so the visited path stays
        # visible on screen (purely a visual aid; not used by the AI).
        if moved:
            self.renderer.add_explored_step(position, self.mouse.position())

        new_distance = manhattan_distance(self.mouse.position(), self.cheese.position())
        self.navigator.after_move(observation, action, moved, self.mouse.position(), new_distance)
        self.smell_distance = new_distance

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------
    def _check_win_lose(self):
        if self.state != STATE_PLAYING:
            return

        if self.mouse.position() == self.cheese.position():
            self.state = STATE_WIN
            self.timer.stop()
            self.success_time = TIME_LIMIT_SECONDS - self.timer.remaining_seconds()
        elif self.timer.is_expired():
            self.state = STATE_GAME_OVER

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _render(self):
        self.screen.fill((0, 0, 0))

        maze_surface = self.screen.subsurface(
            pygame.Rect(0, 0, self.renderer.maze_px_w, self.renderer.maze_px_h)
        )
        self.renderer.draw_maze(maze_surface)
        self.renderer.draw_explored_path(maze_surface)
        self.renderer.draw_cheese(maze_surface, self.cheese)
        self.renderer.draw_mouse(maze_surface, self.mouse)

        stats = {
            "time_left": self.timer.remaining_seconds(),
            "time_limit": TIME_LIMIT_SECONDS,
            "timer_stopped": self.timer.is_stopped,
            "direction": self.mouse.orientation,
            "position": self.mouse.position(),
            "steps": self.mouse.steps,
            "smell_distance": self.smell_distance,
            "current_action": self.current_action,
            "algorithm_name": self.navigator.name,
            "ai_running": self.ai_running,
            "t_navigation_avg": self.navigator.average_decision_time_ms,
            **self.timings,
        }
        self.renderer.draw_hud(self.screen, stats)

        if self.state == STATE_WIN:
            subtitle = "Press R to Restart or ESC to Exit"
            if self.success_time is not None:
                subtitle = f"Success in {self.success_time:.1f}s - Press R to Restart or ESC to Exit"
            self.renderer.draw_overlay_message(
                maze_surface,
                "CHEESE FOUND!",
                subtitle,
                (60, 220, 100),
            )
        elif self.state == STATE_GAME_OVER:
            self.renderer.draw_overlay_message(
                maze_surface,
                "GAME OVER",
                "Press R to Restart or ESC to Exit",
                (220, 60, 60),
            )

        pygame.display.flip()