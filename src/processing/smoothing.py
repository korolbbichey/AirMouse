"""
Signal smoothing filters for reducing tracking jitter.

Provides multiple filter implementations:
- Exponential Moving Average (simple, low latency)
- One-Euro Filter (adaptive, good balance)
- Kalman Filter (optimal but more complex)
"""

import numpy as np
from abc import ABC, abstractmethod
from typing import Optional
import time


class SmoothingFilter(ABC):
    """Abstract base class for smoothing filters."""

    @abstractmethod
    def update(self, value: np.ndarray) -> np.ndarray:
        """Process new value and return smoothed result."""
        pass

    @abstractmethod
    def reset(self):
        """Reset filter state."""
        pass


class ExponentialMovingAverage(SmoothingFilter):
    """
    Simple EMA filter.

    Good for: Low computational overhead, predictable behavior
    Trade-off: Fixed smoothing regardless of movement speed
    """

    def __init__(self, alpha: float = 0.3):
        """
        Args:
            alpha: Smoothing factor (0-1). Higher = less smoothing, more responsive
        """
        self.alpha = alpha
        self.value: Optional[np.ndarray] = None

    def update(self, value: np.ndarray) -> np.ndarray:
        if self.value is None:
            self.value = value.copy()
        else:
            self.value = self.alpha * value + (1 - self.alpha) * self.value
        return self.value.copy()

    def reset(self):
        self.value = None


class OneEuroFilter(SmoothingFilter):
    """
    One-Euro Filter - adaptive low-pass filter.

    Adapts smoothing based on movement speed:
    - Slow movements: Heavy smoothing (reduces jitter)
    - Fast movements: Light smoothing (preserves responsiveness)

    Paper: https://hal.inria.fr/hal-00670496/document
    """

    def __init__(
        self,
        min_cutoff: float = 1.0,    # Minimum cutoff frequency
        beta: float = 0.007,         # Speed coefficient
        d_cutoff: float = 1.0        # Derivative cutoff frequency
    ):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff

        self.x_filter: Optional[_LowPassFilter] = None
        self.dx_filter: Optional[_LowPassFilter] = None
        self.last_time: Optional[float] = None

    def update(self, value: np.ndarray) -> np.ndarray:
        current_time = time.time()

        if self.last_time is None:
            # First sample
            self.last_time = current_time
            self.x_filter = _LowPassFilter(value)
            self.dx_filter = _LowPassFilter(np.zeros_like(value))
            return value.copy()

        # Calculate time delta
        dt = current_time - self.last_time
        self.last_time = current_time

        if dt <= 0:
            return self.x_filter.value.copy()

        # Estimate derivative
        dx = (value - self.x_filter.value) / dt

        # Filter derivative
        alpha_d = self._smoothing_factor(dt, self.d_cutoff)
        dx_hat = self.dx_filter.update(dx, alpha_d)

        # Adaptive cutoff based on derivative magnitude
        cutoff = self.min_cutoff + self.beta * np.linalg.norm(dx_hat)

        # Filter position
        alpha = self._smoothing_factor(dt, cutoff)
        return self.x_filter.update(value, alpha)

    def _smoothing_factor(self, dt: float, cutoff: float) -> float:
        """Calculate smoothing factor from cutoff frequency."""
        tau = 1.0 / (2 * np.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def reset(self):
        self.x_filter = None
        self.dx_filter = None
        self.last_time = None


class _LowPassFilter:
    """Internal low-pass filter helper for One-Euro."""

    def __init__(self, initial_value: np.ndarray):
        self.value = initial_value.copy()

    def update(self, value: np.ndarray, alpha: float) -> np.ndarray:
        self.value = alpha * value + (1 - alpha) * self.value
        return self.value.copy()


class KalmanFilter2D(SmoothingFilter):
    """
    2D Kalman filter for position tracking.

    Models position and velocity for predictive smoothing.
    Better for: Highly jittery input, predictive tracking
    More complex: Requires tuning of process/measurement noise
    """

    def __init__(
        self,
        process_noise: float = 0.01,
        measurement_noise: float = 0.1
    ):
        self.process_noise = process_noise
        self.measurement_noise = measurement_noise

        # State: [x, y, vx, vy]
        self.state: Optional[np.ndarray] = None
        self.covariance: Optional[np.ndarray] = None
        self.last_time: Optional[float] = None

        # Measurement matrix (we only observe position)
        self.H = np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0]
        ], dtype=float)

        # Measurement noise covariance
        self.R = np.eye(2) * measurement_noise

    def update(self, value: np.ndarray) -> np.ndarray:
        current_time = time.time()
        measurement = value[:2]  # Only use x, y

        if self.state is None:
            # Initialize state
            self.state = np.array([measurement[0], measurement[1], 0.0, 0.0])
            self.covariance = np.eye(4) * 0.1
            self.last_time = current_time
            return measurement.copy()

        dt = current_time - self.last_time
        self.last_time = current_time

        if dt <= 0:
            return self.state[:2].copy()

        # State transition matrix
        F = np.array([
            [1, 0, dt, 0],
            [0, 1, 0, dt],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ], dtype=float)

        # Process noise covariance
        Q = np.eye(4) * self.process_noise * dt

        # Predict
        state_pred = F @ self.state
        cov_pred = F @ self.covariance @ F.T + Q

        # Update
        y = measurement - self.H @ state_pred  # Innovation
        S = self.H @ cov_pred @ self.H.T + self.R  # Innovation covariance
        K = cov_pred @ self.H.T @ np.linalg.inv(S)  # Kalman gain

        self.state = state_pred + K @ y
        self.covariance = (np.eye(4) - K @ self.H) @ cov_pred

        return self.state[:2].copy()

    def reset(self):
        self.state = None
        self.covariance = None
        self.last_time = None


def create_filter(filter_type: str, **kwargs) -> SmoothingFilter:
    """Factory function to create smoothing filters."""
    filters = {
        "ema": ExponentialMovingAverage,
        "one_euro": OneEuroFilter,
        "kalman": KalmanFilter2D
    }

    if filter_type not in filters:
        raise ValueError(f"Unknown filter type: {filter_type}. Choose from {list(filters.keys())}")

    return filters[filter_type](**kwargs)
