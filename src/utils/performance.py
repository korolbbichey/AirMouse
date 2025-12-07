"""
Performance monitoring utilities.
"""

import time
from collections import deque
from typing import Optional


class FPSCounter:
    """Rolling FPS counter."""

    def __init__(self, window_size: int = 30):
        self.window_size = window_size
        self.timestamps: deque = deque(maxlen=window_size)
        self.last_fps: float = 0.0

    def update(self) -> float:
        """Record a frame and return current FPS."""
        now = time.perf_counter()
        self.timestamps.append(now)

        if len(self.timestamps) < 2:
            return 0.0

        elapsed = self.timestamps[-1] - self.timestamps[0]
        if elapsed > 0:
            self.last_fps = (len(self.timestamps) - 1) / elapsed

        return self.last_fps

    def get_fps(self) -> float:
        """Get most recent FPS without updating."""
        return self.last_fps


class LatencyMeasure:
    """Measure and track latency between events."""

    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.latencies: deque = deque(maxlen=window_size)
        self.start_time: Optional[float] = None

    def start(self):
        """Mark the start of an operation."""
        self.start_time = time.perf_counter()

    def stop(self) -> float:
        """Mark the end of an operation and return latency in ms."""
        if self.start_time is None:
            return 0.0

        latency = (time.perf_counter() - self.start_time) * 1000
        self.latencies.append(latency)
        self.start_time = None
        return latency

    def get_average(self) -> float:
        """Get average latency in ms."""
        if not self.latencies:
            return 0.0
        return sum(self.latencies) / len(self.latencies)

    def get_percentile(self, p: float) -> float:
        """Get p-th percentile latency in ms."""
        if not self.latencies:
            return 0.0
        sorted_latencies = sorted(self.latencies)
        index = int(len(sorted_latencies) * p / 100)
        return sorted_latencies[min(index, len(sorted_latencies) - 1)]
