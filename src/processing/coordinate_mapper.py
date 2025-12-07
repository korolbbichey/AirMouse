"""
Maps camera coordinates to screen coordinates.

Responsibilities:
- Convert normalized camera coords (0-1) to screen pixels
- Handle multi-monitor setups
- Apply sensitivity/acceleration curves
- Manage dead zones and boundaries
"""

import numpy as np
from dataclasses import dataclass
from typing import Tuple, Optional
from screeninfo import get_monitors


@dataclass
class ZoneConfig:
    """Configuration for tracking zones."""
    center: Tuple[float, float] = (0.5, 0.5)  # Normalized center point
    dead_zone_radius: float = 0.05             # No movement within this radius
    active_zone_radius: float = 0.4            # Full movement range


@dataclass
class ScreenBounds:
    """Screen boundary information."""
    x: int
    y: int
    width: int
    height: int

    @classmethod
    def from_primary_monitor(cls) -> "ScreenBounds":
        """Get bounds of primary monitor."""
        for m in get_monitors():
            if m.is_primary:
                return cls(x=m.x, y=m.y, width=m.width, height=m.height)
        # Fallback to first monitor
        m = get_monitors()[0]
        return cls(x=m.x, y=m.y, width=m.width, height=m.height)

    @classmethod
    def from_all_monitors(cls) -> "ScreenBounds":
        """Get combined bounds of all monitors."""
        monitors = get_monitors()
        min_x = min(m.x for m in monitors)
        min_y = min(m.y for m in monitors)
        max_x = max(m.x + m.width for m in monitors)
        max_y = max(m.y + m.height for m in monitors)
        return cls(x=min_x, y=min_y, width=max_x - min_x, height=max_y - min_y)


class CoordinateMapper:
    def __init__(
        self,
        zone_config: Optional[ZoneConfig] = None,
        screen_bounds: Optional[ScreenBounds] = None,
        sensitivity: float = 1.5,
        acceleration: float = 1.0,        # 1.0 = linear, >1 = accelerated
        invert_x: bool = False,
        invert_y: bool = False
    ):
        self.zone = zone_config or ZoneConfig()
        self.screen = screen_bounds or ScreenBounds.from_primary_monitor()
        self.sensitivity = sensitivity
        self.acceleration = acceleration
        self.invert_x = invert_x
        self.invert_y = invert_y

        # Current absolute position (for relative mapping mode)
        self.current_pos: Optional[Tuple[int, int]] = None

    def set_center(self, x: float, y: float):
        """Update the center/neutral point."""
        self.zone.center = (x, y)

    def map_absolute(self, normalized_pos: np.ndarray) -> Tuple[int, int]:
        """
        Map normalized camera position directly to screen position.

        Simple 1:1 mapping where camera frame maps to entire screen.
        """
        x, y = normalized_pos[0], normalized_pos[1]

        if self.invert_x:
            x = 1.0 - x
        if self.invert_y:
            y = 1.0 - y

        screen_x = int(self.screen.x + x * self.screen.width)
        screen_y = int(self.screen.y + y * self.screen.height)

        return self._clamp_to_screen(screen_x, screen_y)

    def map_relative(self, normalized_pos: np.ndarray) -> Tuple[int, int]:
        """
        Map position relative to center point with zones.

        This is the recommended mode for natural control:
        - Inside dead zone: No movement
        - Between dead zone and active zone: Proportional movement
        - Outside active zone: Maximum speed movement
        """
        # Calculate offset from center
        offset_x = normalized_pos[0] - self.zone.center[0]
        offset_y = normalized_pos[1] - self.zone.center[1]

        if self.invert_x:
            offset_x = -offset_x
        if self.invert_y:
            offset_y = -offset_y

        # Calculate distance from center
        distance = np.sqrt(offset_x**2 + offset_y**2)

        # Inside dead zone - no movement
        if distance < self.zone.dead_zone_radius:
            if self.current_pos is None:
                self.current_pos = (
                    self.screen.x + self.screen.width // 2,
                    self.screen.y + self.screen.height // 2
                )
            return self.current_pos

        # Calculate movement magnitude
        if distance < self.zone.active_zone_radius:
            # Proportional zone - scale linearly
            effective_distance = distance - self.zone.dead_zone_radius
            max_distance = self.zone.active_zone_radius - self.zone.dead_zone_radius
            magnitude = effective_distance / max_distance
        else:
            # Outside active zone - maximum speed
            magnitude = 1.0

        # Apply acceleration curve
        magnitude = magnitude ** self.acceleration

        # Calculate movement direction (normalized)
        if distance > 0:
            dir_x = offset_x / distance
            dir_y = offset_y / distance
        else:
            dir_x, dir_y = 0, 0

        # Calculate pixel movement
        max_speed = 30 * self.sensitivity  # Max pixels per frame
        move_x = dir_x * magnitude * max_speed
        move_y = dir_y * magnitude * max_speed

        # Initialize position if needed
        if self.current_pos is None:
            self.current_pos = (
                self.screen.x + self.screen.width // 2,
                self.screen.y + self.screen.height // 2
            )

        # Update position
        new_x = int(self.current_pos[0] + move_x)
        new_y = int(self.current_pos[1] + move_y)

        self.current_pos = self._clamp_to_screen(new_x, new_y)
        return self.current_pos

    def _clamp_to_screen(self, x: int, y: int) -> Tuple[int, int]:
        """Clamp coordinates to screen boundaries."""
        x = max(self.screen.x, min(x, self.screen.x + self.screen.width - 1))
        y = max(self.screen.y, min(y, self.screen.y + self.screen.height - 1))
        return (x, y)

    def reset_position(self, x: Optional[int] = None, y: Optional[int] = None):
        """Reset current position (for relative mapping)."""
        if x is None or y is None:
            self.current_pos = None
        else:
            self.current_pos = (x, y)
