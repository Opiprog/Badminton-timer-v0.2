"""Platform-neutral timer state machine for the Badminton Court Timer."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math


class Phase(str, Enum):
    IDLE = "idle"
    GAME = "game"
    CHANGEOVER = "changeover"
    COMPLETE = "complete"


@dataclass
class TimerEvent:
    name: str
    game: int
    value: int | None = None


@dataclass
class TimerEngine:
    total_games: int = 20
    game_seconds: int = 210
    changeover_seconds: int = 60
    current_game: int = 1
    phase: Phase = Phase.IDLE
    remaining: float = field(init=False)
    running: bool = False
    _last_warning_second: int | None = None

    def __post_init__(self) -> None:
        self._validate_settings(self.total_games, self.game_seconds, self.changeover_seconds)
        self.remaining = float(self.game_seconds)

    @staticmethod
    def _validate_settings(total_games: int, game_seconds: int, changeover_seconds: int) -> None:
        if not 1 <= int(total_games) <= 999:
            raise ValueError("Total games must be between 1 and 999.")
        if not 1 <= int(game_seconds) <= 24 * 60 * 60:
            raise ValueError("Game duration must be between 1 second and 24 hours.")
        if not 0 <= int(changeover_seconds) <= 24 * 60 * 60:
            raise ValueError("Changeover must be between 0 seconds and 24 hours.")

    def apply_settings(self, total_games: int, game_seconds: int, changeover_seconds: int) -> None:
        self._validate_settings(total_games, game_seconds, changeover_seconds)
        self.total_games = int(total_games)
        self.game_seconds = int(game_seconds)
        self.changeover_seconds = int(changeover_seconds)
        self.reset()

    def start_or_resume(self) -> list[TimerEvent]:
        if self.phase == Phase.COMPLETE:
            return []
        if self.phase == Phase.IDLE:
            self.phase = Phase.GAME
            self.remaining = float(self.game_seconds)
            self.running = True
            self._last_warning_second = None
            return [TimerEvent("game_started", self.current_game)]
        if not self.running:
            self.running = True
            return [TimerEvent("resumed", self.current_game)]
        return []

    def pause(self) -> list[TimerEvent]:
        if self.running:
            self.running = False
            return [TimerEvent("paused", self.current_game)]
        return []

    def reset(self) -> list[TimerEvent]:
        self.current_game = 1
        self.phase = Phase.IDLE
        self.remaining = float(self.game_seconds)
        self.running = False
        self._last_warning_second = None
        return [TimerEvent("reset", self.current_game)]

    def previous_game(self) -> list[TimerEvent]:
        self.current_game = max(1, self.current_game - 1)
        self.phase = Phase.IDLE
        self.remaining = float(self.game_seconds)
        self.running = False
        self._last_warning_second = None
        return [TimerEvent("navigated", self.current_game)]

    def next_game(self) -> list[TimerEvent]:
        self.current_game = min(self.total_games, self.current_game + 1)
        self.phase = Phase.IDLE
        self.remaining = float(self.game_seconds)
        self.running = False
        self._last_warning_second = None
        return [TimerEvent("navigated", self.current_game)]

    def tick(self, delta: float) -> list[TimerEvent]:
        if not self.running or delta <= 0:
            return []

        events: list[TimerEvent] = []
        self.remaining -= float(delta)

        if self.remaining > 0:
            warning_second = int(math.ceil(self.remaining))
            if 1 <= warning_second <= 10 and warning_second != self._last_warning_second:
                self._last_warning_second = warning_second
                events.append(TimerEvent("warning", self.current_game, warning_second))
            return events

        # Carry scheduling overshoot into the next phase so long sessions stay accurate.
        while self.running and self.remaining <= 0:
            if self.phase == Phase.GAME:
                events.append(TimerEvent("game_ended", self.current_game))
                if self.current_game >= self.total_games:
                    self.phase = Phase.COMPLETE
                    self.remaining = 0.0
                    self.running = False
                    events.append(TimerEvent("session_complete", self.current_game))
                    break
                self.phase = Phase.CHANGEOVER
                self.remaining += float(self.changeover_seconds)
                self._last_warning_second = None
                events.append(TimerEvent("changeover_started", self.current_game))
                if self.changeover_seconds == 0:
                    continue
            elif self.phase == Phase.CHANGEOVER:
                self.current_game += 1
                self.phase = Phase.GAME
                self.remaining += float(self.game_seconds)
                self._last_warning_second = None
                events.append(TimerEvent("game_started", self.current_game))
            else:
                self.running = False
                break

        return events

    @property
    def seconds_display(self) -> int:
        return max(0, int(math.ceil(self.remaining)))

    @property
    def time_text(self) -> str:
        minutes, seconds = divmod(self.seconds_display, 60)
        return f"{minutes:02d}:{seconds:02d}"
