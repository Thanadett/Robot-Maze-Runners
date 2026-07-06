# Maze Mouse: Find the Cheese

A 2D maze-navigation game built with **Python + Pygame**, in which an autonomous mouse explores an **unknown** randomly generated maze using only local wall sensing and a smell (Manhattan-distance) sensor, trying to find the cheese before a 3-minute timer runs out. Built as a university-project-style deliverable, demonstrating clean modular OOP design.

![alt text](image-1.png)

## Objective

Watch (and configure) an autonomous mouse as it explores a randomly generated 30x30 maze, trying to reach the **Cheese** at the **End** cell before the 180-second timer expires. Unlike a simple shortest-path demo, the mouse does **not** know the maze layout, the cheese's coordinates, or the shortest path; it only knows its own position, orientation, which of its four possible moves are currently blocked by a wall, and how far away the cheese smells (Manhattan distance from its current cell).

## Project Structure

```
/
├── main.py                    # Entry point: run this file
├── game.py                    # Game class: main loop, state machine
├── requirements.txt
├── README.md
├── modules/
│   ├── core/
│   │   ├── maze.py            # Maze class: grid + generation
│   │   ├── cell.py            # Cell class: single cell with 4 walls
│   │   ├── timer.py           # Timer class: 180-second countdown
│   ├── entities/
│   │   ├── mouse.py           # Mouse class: pos, orientation, local sensing
│   │   ├── cheese.py          # Cheese class: goal marker
│   ├── ai/
│   │   ├── navigation_algorithm.py # NavigationAlgorithm base + strategies
│   ├── rendering/
│   │   ├── renderer.py        # Renderer class: Pygame drawing
│   ├── utils/
└── tests/
    ├── test_sim.py            # Headless verification script
```

## Installation

Requires **Python 3.8+**.

```bash
pip install -r requirements.txt
```

## Running the Game

```bash
python main.py
```

A new random maze is generated every time the game starts (or is restarted).

## Controls

| Key     | Action                                            |
| ------- | ------------------------------------------------- |
| SPACE   | Start / Pause the autonomous mouse AI             |
| R       | Restart (generate a brand new random maze)        |
| ESC     | Quit                                              |

## Game Rules

- The maze is **30x30 cells**, each representing a 16cm x 16cm tile.
- The maze is generated fresh every run using **Randomized Depth-First Search (Recursive Backtracking)**, guaranteeing:
    - Exactly one Start cell (top-left, green) and one End cell (bottom-right, red).
    - At least one valid path from Start to End (a "perfect maze"), with realistic walls and dead ends.
- You have **180 seconds (3 minutes)** for the mouse to reach the cheese.
- If time runs out before the cheese is reached: **Game Over** screen.
- If the mouse reaches the cheese in time: **"Cheese Found!"** win screen.

## Navigation Algorithms

`modules/ai/navigation_algorithm.py` defines an abstract `NavigationAlgorithm` base class so new strategies can be added without touching `Game`, `Mouse`, or `Renderer`. Two are included:

- **`GreedySmellNavigator`** *(active by default)*: A chemotaxis-style hill climber.
- **`WallFollowerNavigator`**: A classic right-hand-rule wall follower, included to prove the design is pluggable.

## HUD

The right-hand panel shows info the mouse itself could know, plus the required performance metrics:
- Timer, AI status, Mouse stats, current smell distance, last action taken.
- Performance metrics in milliseconds: Maze generation time, Navigation decision time, Collision checking time, Rendering init time, Total game init time.

## Notes

- Built entirely with Python standard library and Pygame.
- `tests/test_sim.py` is a headless verification script that drives navigation algorithms through several 30x30 mazes to confirm they reliably reach the cheese using only local sensing.
