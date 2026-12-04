"""Spaced repetition scheduling (SM-2 variant).

Kept as a pure function so that other algorithms (e.g. FSRS) can be swapped in.
Grades: 0-5 (UI maps: もう一度=1, 難しい=3, 良い=4, 簡単=5).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class SrsState:
    repetitions: int
    ease_factor: float
    interval_days: float


def sm2(state: SrsState, grade: int) -> SrsState:
    if not 0 <= grade <= 5:
        raise ValueError("grade must be 0..5")
    ef = state.ease_factor + (0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02))
    ef = max(1.3, round(ef, 3))
    if grade < 3:
        return SrsState(0, ef, 10 / (24 * 60))  # relearn in 10 minutes
    reps = state.repetitions + 1
    if reps == 1:
        interval = 1.0
    elif reps == 2:
        interval = 6.0
    else:
        interval = round(state.interval_days * ef, 2)
    if grade == 5:
        interval = round(interval * 1.3, 2)
    return SrsState(reps, ef, interval)


def next_due(now: datetime, interval_days: float) -> datetime:
    return now + timedelta(days=interval_days)


def proficiency(state: SrsState) -> int:
    """0..5 coarse mastery level for display."""
    if state.repetitions == 0:
        return 0
    if state.interval_days < 2:
        return 1
    if state.interval_days < 7:
        return 2
    if state.interval_days < 21:
        return 3
    if state.interval_days < 60:
        return 4
    return 5
