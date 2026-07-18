# Algorithm 1: Mouse Navigation Decision Procedure

1. Place the mouse at the Start cell and initialize its memory.
2. Set the elapsed time to zero.
3. Repeat until the mouse reaches the Cheese or the time limit expires.
4.     Observe the surrounding environment using local sensing.
5.     Identify all valid movement actions
       (Forward, Left, Right, Backward).
6.     Remove actions that are blocked by walls.
7.     If multiple actions remain, avoid immediately returning to the
       previously visited cell whenever possible.
8.     Prefer actions leading to cells that have been visited fewer times.
9.     If two or more actions have the same priority,
       compare their smell information and choose the direction that is
       expected to reduce the smell distance.
10.    If a tie still exists, randomly select one of the remaining actions.
11.    Execute the selected action and move exactly one cell.
12.    Update the visited record, movement history, and smell belief.
13.    Increase the computation counter by one.
14. End Repeat.

15. If the mouse reaches the Cheese then
16.     Display "Success" together with the completion time.
17. Else
18.     Display "Time Limit Exceeded".
19. End If.

## Notes

- The maze is `30 x 30` cells, each `16 cm x 16 cm`.
- The mouse begins at the Start cell and the Cheese is placed at the Exit cell.
- The mouse only sees local wall information and the Manhattan smell distance.
- It cannot plan a full path in advance; it decides one step at a time.
- The navigation algorithm is implemented in `modules/ai/navigation_algorithm.py`.
- The current strategy is `GreedySmellNavigator`, which uses local exploration with smell-gradient tie-breaking.

## Comparison to Provided Algorithms

### Provided Algorithm 1: Maze Generation Procedure
- The provided version repeats maze carving until the BFS shortest path length from start to exit is at least 5.
- The current project also uses randomized recursive backtracking to generate a perfect maze in `modules/core/maze.py`.
- However, the current code does not explicitly rerun generation for a minimum shortest-path threshold; it generates once and relies on the perfect maze guarantee that Start and Exit are connected.

### Provided Algorithm 2: Scent Field Construction (Flood Fill)
- The provided pseudocode constructs a global distance field from the cheese using BFS.
- In this project, there is no global flood-fill scent field computed at startup.
- The mouse only receives the current Manhattan smell distance at its own position, not the distance of every neighbor cell.

### Provided Algorithm 3: Mouse Single-Move Decision Procedure
- The provided algorithm chooses the neighbor with minimum distance from the precomputed scent field and converts that into an action.
- The current implementation does not have access to neighbor distances or a global distance map.
- Instead, it chooses actions based on:
  1. available open moves,
  2. immediate backtracking avoidance,
  3. less-visited target cells,
  4. smell-gradient belief as a tie-breaker,
  5. random tie-breaking if needed.
- This makes the implemented strategy more exploration-oriented than the provided shortest-path greedy policy.

### Provided Algorithm 4: Game Loop with Computation-Time Limit
- Both versions share the same high-level structure: initialize maze and mouse, then loop until the cheese is reached or time expires.
- The current game measures decision time per move in `NavigationAlgorithm.decide()` and enforces a 180-second timer in `modules/core/timer.py`.
- Unlike the provided version, the current game does not run a global preprocessing phase for the scent field before entering the loop.
- It also uses a frame-based Pygame render loop and starts AI execution when the player presses SPACE.

## Summary of Differences

- The current code uses recursive backtracking maze generation like Algorithm 1, but does not enforce a minimum shortest-path length via BFS.
- It does not implement the global flood-fill scent field of Algorithm 2.
- Its single-move decision logic is not a direct greedy shortest-path step; it is a local, memory-aware exploration strategy with smell information used only as a tie-breaker.
- The game loop is similar in concept to Algorithm 4, but the current implementation is more interactive and does not precompute a global path field.
