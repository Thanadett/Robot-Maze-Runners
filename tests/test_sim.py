import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
pygame.init()
pygame.display.set_mode((10, 10))

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.maze import Maze
from modules.entities.mouse import Mouse
from modules.entities.cheese import Cheese
from modules.ai.navigation_algorithm import GreedySmellNavigator, WallFollowerNavigator


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def run_one(algo_cls, rows=30, cols=30, max_steps=20000, seed=None):
    if seed is not None:
        import random
        random.seed(seed)
    maze = Maze(rows, cols)
    maze.generate()
    mouse = Mouse(maze.start[0], maze.start[1], orientation='E')
    cheese = Cheese(maze.end[0], maze.end[1])
    nav = algo_cls()

    for step in range(max_steps):
        pos = mouse.position()
        dist = manhattan(pos, cheese.position())
        if pos == cheese.position():
            return step, nav.average_decision_time_ms
        obs = {
            "position": pos,
            "orientation": mouse.orientation,
            "smell_distance": dist,
            "open_actions": mouse.sense_actions(maze),
        }
        action = nav.decide(obs)
        moved = mouse.perform_action(action, maze)
        new_dist = manhattan(mouse.position(), cheese.position())
        nav.after_move(obs, action, moved, mouse.position(), new_dist)

    return None, nav.average_decision_time_ms


for algo_name, algo_cls in [("GreedySmellNavigator", GreedySmellNavigator),
                            ("WallFollowerNavigator", WallFollowerNavigator)]:
    results = []
    for seed in range(5):
        steps, avg_ms = run_one(algo_cls, seed=seed)
        results.append(steps)
        print(f"{algo_name} seed={seed}: steps={steps} avg_decision_ms={avg_ms:.5f}")
    solved = sum(1 for r in results if r is not None)
    print(f"{algo_name}: solved {solved}/{len(results)}")
    print("---")
