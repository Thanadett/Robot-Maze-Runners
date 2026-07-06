"""
timer.py
---------
Defines the Timer class implementing the 3-minute (180 second)
countdown. Uses pygame's millisecond tick counter so the countdown is
unaffected by frame-rate fluctuations.
"""

import pygame


class Timer:
    """A simple countdown timer measured in real (wall-clock) time."""

    def __init__(self, limit_seconds: int = 180):
        self.limit_ms = limit_seconds * 1000
        # Countdown does not begin at construction time anymore - it
        # stays None (not started) until start() is called for the
        # first time (i.e. when the player presses SPACE to begin).
        self.start_ticks = None
        # When set, the countdown is frozen and always reports this
        # value instead of continuing to tick down (used once the
        # mouse reaches the finish, so the HUD shows the exact time
        # left at the moment of victory instead of drifting to 0).
        self._frozen_remaining_ms = None

    def start(self):
        """
        Begin the countdown. Safe to call multiple times (e.g. every
        time AI is un-paused) - only the FIRST call actually starts the
        clock, so pausing/resuming afterwards does not reset it.
        """
        if self.start_ticks is None:
            self.start_ticks = pygame.time.get_ticks()

    @property
    def is_started(self) -> bool:
        return self.start_ticks is not None

    def reset(self):
        """Restart the countdown from the full time limit (not started)."""
        self.start_ticks = None
        self._frozen_remaining_ms = None

    def stop(self):
        """
        Freeze the countdown at its current remaining value. Safe to
        call multiple times - only the first call actually captures
        the freeze point.
        """
        if self._frozen_remaining_ms is None:
            self._frozen_remaining_ms = self._live_remaining_ms()

    @property
    def is_stopped(self) -> bool:
        return self._frozen_remaining_ms is not None

    def _live_remaining_ms(self) -> float:
        if self.start_ticks is None:
            return self.limit_ms
        elapsed = pygame.time.get_ticks() - self.start_ticks
        return max(0, self.limit_ms - elapsed)

    def remaining_seconds(self) -> float:
        remaining_ms = (
            self._frozen_remaining_ms
            if self._frozen_remaining_ms is not None
            else self._live_remaining_ms()
        )
        return remaining_ms / 1000.0

    def is_expired(self) -> bool:
        return self.remaining_seconds() <= 0