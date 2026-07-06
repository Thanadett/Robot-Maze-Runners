"""
renderer.py
------------
Defines the Renderer class, responsible for ALL drawing operations:
the maze grid & walls, the mouse, the cheese, the mouse's growing
exploration trail, and the side HUD panel showing the timer / live
sensor stats / controls.

Only information the mouse itself is allowed to know (position,
orientation, smell distance, current action, etc.) is shown - there is
no shortest-path overlay, since the mouse has no access to the full
maze or the cheese's coordinates. The exploration trail is different
from a shortest-path overlay: it is simply a visual record of every
cell the mouse has physically visited, in the order it visited them -
it never shows a computed route to the cheese.

Keeping all drawing code in one class keeps Game.py focused on logic
and input handling (separation of concerns).
"""

import pygame

# ----------------------------------------------------------------------
# Layout constants
# ----------------------------------------------------------------------
CELL_SIZE = 20           # pixels per maze cell (on screen)
WALL_THICKNESS = 2
PANEL_WIDTH = 340        # width of the right-hand HUD panel
CARD_RADIUS = 10         # corner rounding used for HUD cards / badges

# ----------------------------------------------------------------------
# Color palette
# ----------------------------------------------------------------------
COLOR_WALL = (28, 28, 36)              # Soft near-black (less harsh than pure black)
COLOR_FLOOR = (248, 248, 251)          # Warm off-white
COLOR_GRID = (232, 233, 240)           # Faint cell grid on the floor
COLOR_START = (52, 199, 123)           # Green
COLOR_END = (235, 64, 82)              # Red
COLOR_CHEESE = (255, 159, 28)          # Orange
COLOR_CHEESE_OUTLINE = (196, 110, 0)
COLOR_MOUSE = (99, 110, 130)           # Slate gray
COLOR_EXPLORED = (72, 149, 239, 100)   # Translucent blue - exploration trail

# HUD panel
COLOR_PANEL_BG = (19, 21, 32)
COLOR_PANEL_BG_LO = (14, 15, 24)       # Darker shade used for a subtle vertical gradient
COLOR_CARD_BG = (28, 31, 46)
COLOR_CARD_BORDER = (44, 48, 68)
COLOR_TEXT = (235, 236, 242)
COLOR_TEXT_DIM = (140, 144, 165)
COLOR_ACCENT = (255, 197, 61)          # Warm gold accent
COLOR_ACCENT_SOFT = (255, 197, 61, 40)
COLOR_GOOD = (88, 214, 141)
COLOR_WARN = (255, 176, 59)
COLOR_BAD = (235, 87, 87)
COLOR_INFO = (94, 158, 245)


class Renderer:
    """Handles all Pygame drawing for the maze game."""

    def __init__(self, maze):
        self.maze = maze
        self.maze_px_w = maze.cols * CELL_SIZE
        self.maze_px_h = maze.rows * CELL_SIZE
        self.screen_w = self.maze_px_w + PANEL_WIDTH
        self.screen_h = max(self.maze_px_h, 640)

        # Font creation is part of "rendering initialization" and is
        # timed by the Game class (see game.py -> rendering_init_time).
        self.font_small = pygame.font.SysFont("consolas", 16)
        self.font_medium = pygame.font.SysFont("consolas", 20, bold=True)
        self.font_large = pygame.font.SysFont("consolas", 40, bold=True)

        # Persistent exploration-trail surface. Rather than redrawing the
        # mouse's entire visited history every single frame (which would
        # get slower and slower as the trail grows into the thousands of
        # cells), we draw onto this surface ONCE per actual move (see
        # `add_explored_step`) and simply blit the accumulated result
        # every frame. It lives exactly as long as this Renderer/maze
        # does, so it naturally persists until the game ends or a new
        # maze (and therefore a new Renderer) is created on Restart.
        self.explored_surface = pygame.Surface((self.maze_px_w, self.maze_px_h), pygame.SRCALPHA)

    # ------------------------------------------------------------------
    # Coordinate helpers
    # ------------------------------------------------------------------
    @staticmethod
    def cell_center(row, col):
        x = col * CELL_SIZE + CELL_SIZE // 2
        y = row * CELL_SIZE + CELL_SIZE // 2
        return x, y

    @staticmethod
    def cell_topleft(row, col):
        return col * CELL_SIZE, row * CELL_SIZE

    # ------------------------------------------------------------------
    # Maze / entities
    # ------------------------------------------------------------------
    def draw_maze(self, surface):
        """Draw the floor, faint grid, Start/End highlights, and all walls."""
        surface.fill(COLOR_FLOOR, rect=pygame.Rect(0, 0, self.maze_px_w, self.maze_px_h))

        # Faint grid so the floor doesn't look like a flat blank slab.
        for col in range(self.maze.cols + 1):
            x = col * CELL_SIZE
            pygame.draw.line(surface, COLOR_GRID, (x, 0), (x, self.maze_px_h), 1)
        for row in range(self.maze.rows + 1):
            y = row * CELL_SIZE
            pygame.draw.line(surface, COLOR_GRID, (0, y), (self.maze_px_w, y), 1)

        # Highlight Start and End cells before drawing wall lines on top.
        sx, sy = self.cell_topleft(*self.maze.start)
        pygame.draw.rect(surface, COLOR_START, (sx + 1, sy + 1, CELL_SIZE - 2, CELL_SIZE - 2), border_radius=4)

        ex, ey = self.cell_topleft(*self.maze.end)
        pygame.draw.rect(surface, COLOR_END, (ex + 1, ey + 1, CELL_SIZE - 2, CELL_SIZE - 2), border_radius=4)

        for row in self.maze.grid:
            for cell in row:
                x, y = self.cell_topleft(cell.row, cell.col)
                if cell.walls['N']:
                    pygame.draw.line(surface, COLOR_WALL, (x, y), (x + CELL_SIZE, y), WALL_THICKNESS)
                if cell.walls['S']:
                    pygame.draw.line(surface, COLOR_WALL, (x, y + CELL_SIZE), (x + CELL_SIZE, y + CELL_SIZE), WALL_THICKNESS)
                if cell.walls['W']:
                    pygame.draw.line(surface, COLOR_WALL, (x, y), (x, y + CELL_SIZE), WALL_THICKNESS)
                if cell.walls['E']:
                    pygame.draw.line(surface, COLOR_WALL, (x + CELL_SIZE, y), (x + CELL_SIZE, y + CELL_SIZE), WALL_THICKNESS)

        # Border around the whole maze for a clean edge.
        pygame.draw.rect(surface, COLOR_WALL, (0, 0, self.maze_px_w, self.maze_px_h), WALL_THICKNESS)

    # ------------------------------------------------------------------
    # Exploration trail (visited-cell visualization, NOT a shortest path)
    # ------------------------------------------------------------------
    def add_explored_step(self, from_position, to_position):
        """
        Incrementally extend the persistent exploration trail by one
        step. Called once per ACTUAL mouse move (never once per frame),
        so the drawing cost stays flat no matter how long the mouse has
        been exploring. Draws a small dot on the newly visited cell and,
        if it moved from a different cell, a thin connecting line
        between the two - exactly the "visited cells stay visible" /
        "thin line between consecutive visited cells" behaviour asked
        for, growing continuously as the mouse moves.
        """
        to_x, to_y = self.cell_center(*to_position)

        if from_position != to_position:
            from_x, from_y = self.cell_center(*from_position)
            pygame.draw.line(self.explored_surface, COLOR_EXPLORED, (from_x, from_y), (to_x, to_y), 3)

        pygame.draw.circle(self.explored_surface, COLOR_EXPLORED, (to_x, to_y), max(2, CELL_SIZE // 7))

    def draw_explored_path(self, surface):
        """Blit the accumulated exploration trail onto the maze surface."""
        surface.blit(self.explored_surface, (0, 0))

    def draw_cheese(self, surface, cheese):
        cx, cy = self.cell_center(cheese.row, cheese.col)
        radius = CELL_SIZE // 3
        pygame.draw.circle(surface, COLOR_CHEESE, (cx, cy), radius)
        pygame.draw.circle(surface, COLOR_CHEESE_OUTLINE, (cx, cy), radius, 2)

    def draw_mouse(self, surface, mouse):
        cx, cy = self.cell_center(mouse.row, mouse.col)
        radius = CELL_SIZE // 3
        pygame.draw.circle(surface, COLOR_MOUSE, (cx, cy), radius)

        # Small triangular "nose" indicating current facing direction.
        offsets = {
            'N': [(0, -radius - 4), (-4, -radius + 2), (4, -radius + 2)],
            'S': [(0, radius + 4), (-4, radius - 2), (4, radius - 2)],
            'E': [(radius + 4, 0), (radius - 2, -4), (radius - 2, 4)],
            'W': [(-radius - 4, 0), (-radius + 2, -4), (-radius + 2, 4)],
        }
        points = [(cx + dx, cy + dy) for dx, dy in offsets[mouse.orientation]]
        pygame.draw.polygon(surface, COLOR_ACCENT, points)

    # ------------------------------------------------------------------
    # HUD panel
    # ------------------------------------------------------------------
    def _panel_gradient(self, surface, panel_rect):
        """Subtle vertical gradient so the panel doesn't look like one flat slab."""
        top, bottom = COLOR_PANEL_BG, COLOR_PANEL_BG_LO
        h = panel_rect.height
        for i in range(h):
            t = i / max(1, h - 1)
            color = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
            pygame.draw.line(
                surface, color,
                (panel_rect.left, panel_rect.top + i),
                (panel_rect.right, panel_rect.top + i),
            )

    def _card(self, surface, rect, pad=14):
        """Draw a rounded card background and return the (x, y) text cursor inside it."""
        pygame.draw.rect(surface, COLOR_CARD_BG, rect, border_radius=CARD_RADIUS)
        pygame.draw.rect(surface, COLOR_CARD_BORDER, rect, width=1, border_radius=CARD_RADIUS)
        return rect.x + pad, rect.y + pad

    def draw_hud(self, surface, stats: dict):
        """
        Draw the right-hand side HUD panel as a set of rounded cards:
        a header, a big timer with a colored progress bar, an AI status
        badge, and grouped stat sections. `stats` is a dictionary of
        pre-formatted display values supplied by the Game class (keeps
        Renderer decoupled from Game internals).
        """
        panel_rect = pygame.Rect(self.maze_px_w, 0, PANEL_WIDTH, self.screen_h)
        self._panel_gradient(surface, panel_rect)

        margin = 14
        card_w = PANEL_WIDTH - 2 * margin
        x0 = self.maze_px_w + margin
        y = 14

        # ---------------------------------------------------------- header
        title_surf = self.font_medium.render("MAZE MOUSE", True, COLOR_ACCENT)
        surface.blit(title_surf, (x0, y))
        subtitle_surf = self.font_small.render("Autonomous exploration debug view", True, COLOR_TEXT_DIM)
        surface.blit(subtitle_surf, (x0, y + 24))
        y += 24 + 20
        pygame.draw.line(surface, COLOR_CARD_BORDER, (x0, y), (x0 + card_w, y), 1)
        y += 12

        # ---------------------------------------------------------- timer card
        time_left = stats["time_left"]
        time_ratio = max(0.0, min(1.0, time_left / max(1e-6, stats.get("time_limit", 180))))
        if stats.get("timer_stopped"):
            timer_color = COLOR_GOOD
        elif time_left <= 20:
            timer_color = COLOR_BAD
        elif time_left <= 60:
            timer_color = COLOR_WARN
        else:
            timer_color = COLOR_TEXT

        timer_card = pygame.Rect(x0, y, card_w, 78)
        tx, ty = self._card(surface, timer_card)

        label = "TIME (stopped)" if stats.get("timer_stopped") else "TIME LEFT"
        label_surf = self.font_small.render(label, True, COLOR_TEXT_DIM)
        surface.blit(label_surf, (tx, ty))

        time_surf = self.font_large.render(f"{time_left:5.1f}s", True, timer_color)
        surface.blit(time_surf, (tx, ty + 16))

        # Progress bar showing remaining time as a fraction of the limit.
        bar_rect = pygame.Rect(tx, ty + 56, card_w - 2 * 14, 8)
        pygame.draw.rect(surface, COLOR_PANEL_BG_LO, bar_rect, border_radius=4)
        fill_w = max(0, int(bar_rect.width * time_ratio))
        if fill_w > 0:
            pygame.draw.rect(surface, timer_color, (bar_rect.x, bar_rect.y, fill_w, bar_rect.height), border_radius=4)
        y += 78 + 10

        # ---------------------------------------------------------- AI status badge
        ai_running = stats["ai_running"]
        badge_text = "AI RUNNING" if ai_running else "AI PAUSED (SPACE)"
        badge_color = COLOR_GOOD if ai_running else COLOR_WARN
        badge_surf = self.font_small.render(badge_text, True, (15, 16, 22))
        badge_rect = pygame.Rect(x0, y, badge_surf.get_width() + 24, 26)
        pygame.draw.rect(surface, badge_color, badge_rect, border_radius=13)
        surface.blit(badge_surf, (badge_rect.x + 12, badge_rect.y + 5))
        y += 26 + 14

        # ---------------------------------------------------------- helper for section cards
        def section(header, rows, row_h=21, extra_pad=6):
            nonlocal y
            height = extra_pad * 2 + 18 + row_h * len(rows)
            rect = pygame.Rect(x0, y, card_w, height)
            cx, cy = self._card(surface, rect)
            head_surf = self.font_small.render(header, True, COLOR_ACCENT)
            surface.blit(head_surf, (cx, cy))
            cy += 22
            for text, color in rows:
                row_surf = self.font_small.render(text, True, color)
                surface.blit(row_surf, (cx, cy))
                cy += row_h
            y += height + 10

        # --- Core stats (only what the mouse itself could know) ---
        section("MOUSE STATUS", [
            (f"Position    : {stats['position']}", COLOR_TEXT),
            (f"Direction   : {stats['direction']}", COLOR_TEXT),
            (f"Moves made  : {stats['steps']}", COLOR_TEXT),
            (f"Smell dist. : {stats['smell_distance']}", COLOR_TEXT),
            (f"Last action : {stats['current_action']}", COLOR_TEXT),
        ])

        # --- Controls ---
        section("CONTROLS", [
            ("SPACE : Start / Pause AI", COLOR_TEXT_DIM),
            ("R     : Restart", COLOR_TEXT_DIM),
            ("ESC   : Quit", COLOR_TEXT_DIM),
        ])

    def draw_overlay_message(self, surface, title, subtitle, title_color):
        """Semi-transparent overlay with a rounded message card, used for
        the Win / Game Over screens."""
        overlay = pygame.Surface((self.maze_px_w, self.maze_px_h), pygame.SRCALPHA)
        overlay.fill((10, 10, 16, 180))
        surface.blit(overlay, (0, 0))

        card_w, card_h = min(420, self.maze_px_w - 40), 150
        card_rect = pygame.Rect(0, 0, card_w, card_h)
        card_rect.center = (self.maze_px_w // 2, self.maze_px_h // 2)

        card_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        pygame.draw.rect(card_surf, (24, 26, 38, 235), (0, 0, card_w, card_h), border_radius=16)
        pygame.draw.rect(card_surf, title_color, (0, 0, card_w, card_h), width=2, border_radius=16)
        surface.blit(card_surf, card_rect.topleft)

        title_surf = self.font_large.render(title, True, title_color)
        title_rect = title_surf.get_rect(center=(card_rect.centerx, card_rect.centery - 24))
        surface.blit(title_surf, title_rect)

        sub_surf = self.font_medium.render(subtitle, True, COLOR_TEXT)
        sub_rect = sub_surf.get_rect(center=(card_rect.centerx, card_rect.centery + 28))
        surface.blit(sub_surf, sub_rect)