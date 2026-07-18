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