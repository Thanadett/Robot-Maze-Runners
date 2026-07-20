# **Algorithm 1** Mouse Navigation Procedure

**Input:** Maze *M*, Start position *S*, Cheese position *G*, Time limit *T* = 180 s  
**Output:** Success or Time Limit Exceeded

1. Initialize the mouse at the Start position *S*.
2. Initialize the visited list, movement history, and computation counter.
3. Start the timer.
4. **while** the Cheese has not been reached **do**
5. &emsp;**if** elapsed time > *T* **then**
6. &emsp;&emsp;**return** “Time Limit Exceeded”
7. &emsp;**end if**
8. &emsp;Sense the surrounding cells.
9. &emsp;Determine all feasible actions {Forward, Left, Right, Backward}.
10. &emsp;Discard actions blocked by walls.
11. &emsp;Evaluate each feasible action using the navigation policy:
12. &emsp;&emsp;Compare the number of previous visits to each candidate cell.
13. &emsp;&emsp;Estimate the smell distance from each candidate cell to the Cheese.
14. &emsp;&emsp;Use the movement history to reduce repeated exploration.
15. &emsp;*selected_action* ← action with the highest priority score
16. &emsp;**if** multiple actions have the same priority **then**
17. &emsp;&emsp;*selected_action* ← randomly selected tied action
18. &emsp;**end if**
19. &emsp;Execute *selected_action* and move exactly one cell.
20. &emsp;Update the current position, visited list, movement history, and smell information.
21. &emsp;*computation_counter* ← *computation_counter* + 1
22. **end while**
23. Display “Success”.
24. Display the completion time.
25. Display the total number of computations.

## Notes

- The maze is `30 x 30` cells, each `16 cm x 16 cm`.
- The mouse begins at the Start cell and the Cheese is placed at the Exit cell.
- The mouse only sees local wall information and the Manhattan smell distance.
- It cannot plan a full path in advance; it decides one step at a time.
- The navigation algorithm is implemented in `modules/ai/navigation_algorithm.py`.
- The current strategy is `GreedySmellNavigator`, which uses local exploration with smell-gradient tie-breaking.
