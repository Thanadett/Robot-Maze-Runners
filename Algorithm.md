# Algorithm 1  Mouse Navigation Procedure

Input:
    Maze M
    Start position S
    Cheese position G
    Time limit T = 180 s

Output:
    Success or Time Limit Exceeded

1.  Initialize the mouse at the Start position S.
2.  Initialize the visited list, movement history, and computation counter.
3.  Start the timer.
4.  while the Cheese has not been reached do
5.      if elapsed time > T then
6.          return "Time Limit Exceeded"
7.      end if
8.
9.      Sense the surrounding cells.
10.     Determine all feasible actions
        {Forward, Left, Right, Backward}.
11.     Discard actions blocked by walls.
12.     Evaluate each feasible action using the navigation policy:
13.         • Number of previous visits.
14.         • Estimated smell distance to the Cheese.
15.         • Movement history to reduce repeated exploration.
16.     Select the action with the highest priority score.
17.     If multiple actions have the same priority, randomly select one.
18.     Execute the selected action and move exactly one cell.
19.     Update the current position, visited list,
        movement history, and smell information.
20.     computation_counter ← computation_counter + 1
21. end while
22.
23. Display "Success".
24. Display the completion time.
25. Display the total number of computations.

## Notes

- The maze is `30 x 30` cells, each `16 cm x 16 cm`.
- The mouse begins at the Start cell and the Cheese is placed at the Exit cell.
- The mouse only sees local wall information and the Manhattan smell distance.
- It cannot plan a full path in advance; it decides one step at a time.
- The navigation algorithm is implemented in `modules/ai/navigation_algorithm.py`.
- The current strategy is `GreedySmellNavigator`, which uses local exploration with smell-gradient tie-breaking.