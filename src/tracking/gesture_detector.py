"""
Gesture detection from hand landmarks.

Responsibilities:
- Detect pinch gesture (thumb-index proximity)
- Detect dwell (hand stationary for duration)
- Track gesture state transitions
- Provide debouncing to prevent false triggers
"""

import numpy as np
from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional
import time


class GestureType(Enum):
    NONE = auto()
    PINCH = auto()
    DWELL = auto()
    FIST = auto()
    OPEN_PALM = auto()


@dataclass
class GestureState:
    gesture: GestureType
    confidence: float
    duration: float  # How long gesture has been held


class GestureDetector:
    def __init__(
        self,
        pinch_threshold: float = 0.05,      # Normalized distance threshold
        dwell_threshold: float = 0.02,       # Movement threshold for dwell
        dwell_time: float = 0.5,             # Seconds to trigger dwell click
        debounce_time: float = 0.1           # Minimum time between clicks
    ):
        self.pinch_threshold = pinch_threshold
        self.dwell_threshold = dwell_threshold
        self.dwell_time = dwell_time
        self.debounce_time = debounce_time

        # State tracking
        self.last_position: Optional[np.ndarray] = None
        self.dwell_start: Optional[float] = None
        self.last_click_time: float = 0
        self.pinch_active = False
        self.pinch_start_time: Optional[float] = None

    def detect_pinch(self, thumb_tip: np.ndarray, index_tip: np.ndarray) -> bool:
        """Check if thumb and index finger are close enough for pinch."""
        distance = np.linalg.norm(thumb_tip[:2] - index_tip[:2])
        return distance < self.pinch_threshold

    def detect_dwell(self, current_position: np.ndarray) -> bool:
        """Check if hand has been stationary long enough for dwell click."""
        current_time = time.time()

        if self.last_position is None:
            self.last_position = current_position
            self.dwell_start = current_time
            return False

        movement = np.linalg.norm(current_position[:2] - self.last_position[:2])

        if movement > self.dwell_threshold:
            # Hand moved, reset dwell timer
            self.last_position = current_position
            self.dwell_start = current_time
            return False

        # Check if dwell time exceeded
        if current_time - self.dwell_start >= self.dwell_time:
            self.dwell_start = current_time  # Reset for next dwell
            return True

        return False

    def update(
        self,
        thumb_tip: np.ndarray,
        index_tip: np.ndarray,
        tracking_point: np.ndarray
    ) -> GestureState:
        """
        Update gesture detection state.

        Returns:
            GestureState with current gesture and metadata
        """
        current_time = time.time()

        # Pinch detection with state tracking
        is_pinching = self.detect_pinch(thumb_tip, index_tip)

        if is_pinching and not self.pinch_active:
            # Pinch just started
            self.pinch_active = True
            self.pinch_start_time = current_time

            # Check debounce
            if current_time - self.last_click_time >= self.debounce_time:
                self.last_click_time = current_time
                return GestureState(
                    gesture=GestureType.PINCH,
                    confidence=1.0,
                    duration=0.0
                )

        elif not is_pinching and self.pinch_active:
            # Pinch released
            self.pinch_active = False
            self.pinch_start_time = None

        elif is_pinching and self.pinch_active:
            # Pinch held
            duration = current_time - self.pinch_start_time
            return GestureState(
                gesture=GestureType.PINCH,
                confidence=1.0,
                duration=duration
            )

        # Dwell detection (only if not pinching)
        if not is_pinching and self.detect_dwell(tracking_point):
            if current_time - self.last_click_time >= self.debounce_time:
                self.last_click_time = current_time
                return GestureState(
                    gesture=GestureType.DWELL,
                    confidence=0.8,
                    duration=self.dwell_time
                )

        return GestureState(
            gesture=GestureType.NONE,
            confidence=0.0,
            duration=0.0
        )

    def reset(self):
        """Reset all state (call when hand is lost)."""
        self.last_position = None
        self.dwell_start = None
        self.pinch_active = False
        self.pinch_start_time = None
