"""
Enhanced gesture detection from hand landmarks.

New features:
- Right-click (peace sign / two-finger spread)
- Middle-click (three-finger pinch)
- Scroll (vertical hand movement with open hand)
- Drag-and-drop (hold pinch)
- Gesture confidence filtering
- Hand stability check
"""

import numpy as np
from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional, Deque
from collections import deque
import time


class GestureType(Enum):
    NONE = auto()
    PINCH = auto()  # Left click
    DWELL = auto()  # Alternative left click
    PEACE_SIGN = auto()  # Right click
    THREE_FINGER = auto()  # Middle click
    DRAG_START = auto()  # Drag operation start
    DRAG_HOLD = auto()  # Drag in progress
    DRAG_END = auto()  # Drag operation end
    SCROLL_UP = auto()  # Scroll up
    SCROLL_DOWN = auto()  # Scroll down
    FIST = auto()
    OPEN_PALM = auto()


@dataclass
class GestureState:
    gesture: GestureType
    confidence: float
    duration: float  # How long gesture has been held
    metadata: dict = None  # Additional gesture data (e.g., scroll amount)

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class EnhancedGestureDetector:
    def __init__(
        self,
        pinch_threshold: float = 0.05,
        dwell_threshold: float = 0.02,
        dwell_time: float = 0.5,
        debounce_time: float = 0.1,
        drag_hold_time: float = 0.5,  # Hold pinch this long to start drag
        scroll_threshold: float = 0.03,  # Vertical movement to trigger scroll
        min_confidence: float = 0.6,  # Minimum gesture confidence (fallback)
        stability_frames: int = 3,  # Frames hand must be stable before gesture
        stability_bypass_confidence: float = 0.7,  # Confidence to bypass stability check
        # Per-gesture confidence thresholds
        pinch_confidence: float = 0.4,
        peace_sign_confidence: float = 0.55,
        three_finger_confidence: float = 0.5,
        dwell_confidence: float = 0.45,
        # Flexion detection thresholds (Phase 2)
        extended_flexion_max: float = 0.3,  # Max flexion to be considered "extended"
        folded_flexion_min: float = 0.6,  # Min flexion to be considered "folded"
        use_flexion_detection: bool = True,  # Enable flexion-based detection
        z_axis_weight: float = 0.5,  # Weight for z-axis in 3D distance (0-1)
    ):
        self.pinch_threshold = pinch_threshold
        self.dwell_threshold = dwell_threshold
        self.dwell_time = dwell_time
        self.debounce_time = debounce_time
        self.drag_hold_time = drag_hold_time
        self.scroll_threshold = scroll_threshold
        self.min_confidence = min_confidence  # Global fallback
        self.stability_frames = stability_frames
        self.stability_bypass_confidence = stability_bypass_confidence

        # Per-gesture confidence thresholds
        self.confidence_thresholds = {
            GestureType.PINCH: pinch_confidence,
            GestureType.PEACE_SIGN: peace_sign_confidence,
            GestureType.THREE_FINGER: three_finger_confidence,
            GestureType.DWELL: dwell_confidence,
            GestureType.DRAG_START: pinch_confidence,  # Same as pinch
            GestureType.DRAG_HOLD: pinch_confidence * 0.8,  # More lenient while dragging
            GestureType.DRAG_END: pinch_confidence * 0.7,
            GestureType.SCROLL_UP: 0.3,  # Very lenient for scroll
            GestureType.SCROLL_DOWN: 0.3,
        }

        # State tracking
        self.last_position: Optional[np.ndarray] = None
        self.dwell_start: Optional[float] = None
        self.last_click_time: float = 0
        self.pinch_active = False
        self.pinch_start_time: Optional[float] = None
        self.drag_active = False

        # Stability tracking
        self.position_history: Deque[np.ndarray] = deque(maxlen=stability_frames)
        self.landmark_history: Deque[np.ndarray] = deque(maxlen=stability_frames)

        # Scroll tracking
        self.last_scroll_y: Optional[float] = None
        self.last_scroll_time: float = 0
        self.scroll_accumulator: float = 0.0

        # Hand scale caching
        self.current_hand_scale: float = 0.12  # Default palm length

        # Flexion detection parameters (Phase 2)
        self.extended_flexion_max = extended_flexion_max
        self.folded_flexion_min = folded_flexion_min
        self.use_flexion_detection = use_flexion_detection
        self.z_axis_weight = z_axis_weight

    def _calculate_confidence(self, landmarks: np.ndarray) -> float:
        """
        Calculate gesture confidence based on hand stability.

        Returns:
            Confidence score 0.0-1.0
        """
        if len(self.landmark_history) < 2:
            return 0.5

        # Calculate variance in landmark positions over recent frames
        landmarks_array = np.array(list(self.landmark_history))
        variance = np.var(landmarks_array, axis=0).mean()

        # Lower variance = higher confidence
        # Typical variance range: 0.0001 (very stable) to 0.01 (very jittery)
        confidence = 1.0 / (1.0 + variance * 1000)
        return np.clip(confidence, 0.0, 1.0)

    def _is_hand_stable(self) -> bool:
        """
        Check if hand has been stable for enough frames.

        Returns:
            True if hand is stable
        """
        if len(self.position_history) < self.stability_frames:
            return False

        # Calculate movement over stability window
        positions = np.array(list(self.position_history))
        movement = np.std(positions, axis=0).mean()

        # Stable if movement is small
        return movement < 0.01

    def _get_hand_scale(self, landmarks: np.ndarray) -> float:
        """
        Calculate hand size using palm length (wrist to middle finger MCP).

        This provides a scale factor for normalizing distance thresholds
        to work with different hand sizes and camera distances.

        Args:
            landmarks: Full hand landmarks (21, 3)

        Returns:
            Palm length in normalized coordinates (typically 0.08-0.16)
        """
        wrist = landmarks[0]  # Landmark 0: WRIST
        middle_mcp = landmarks[9]  # Landmark 9: Middle finger MCP (knuckle)

        # Calculate 2D distance (x, y) - more stable than 3D
        palm_length = np.linalg.norm(middle_mcp[:2] - wrist[:2])

        # Clamp to reasonable range (prevent division by zero or extreme values)
        palm_length = np.clip(palm_length, 0.05, 0.25)

        # Cache for this frame
        self.current_hand_scale = palm_length

        return palm_length

    def _angle_between(self, v1: np.ndarray, v2: np.ndarray) -> float:
        """
        Calculate angle between two 2D vectors in degrees.

        Args:
            v1: First vector (2D)
            v2: Second vector (2D)

        Returns:
            Angle in degrees (0-180)
        """
        # Normalize vectors
        v1_norm = np.linalg.norm(v1)
        v2_norm = np.linalg.norm(v2)

        # Prevent division by zero
        if v1_norm < 1e-6 or v2_norm < 1e-6:
            return 0.0

        # Calculate cosine of angle
        cos_angle = np.dot(v1, v2) / (v1_norm * v2_norm)

        # Clamp to valid range for arccos
        cos_angle = np.clip(cos_angle, -1.0, 1.0)

        # Convert to degrees
        angle_rad = np.arccos(cos_angle)
        angle_deg = np.degrees(angle_rad)

        return angle_deg

    def _calculate_finger_flexion(self, finger_landmarks: np.ndarray) -> float:
        """
        Calculate finger flexion (curl) from joint angles.

        This is more robust than distance-based detection as it measures
        actual finger curl regardless of hand orientation.

        Args:
            finger_landmarks: 4 landmarks for finger (MCP, PIP, DIP, TIP)
                              Shape: (4, 3) - 4 points with x,y,z coords

        Returns:
            Flexion score:
            - 0.0 = fully extended (straight)
            - 1.0 = fully folded (curled into fist)
        """
        if len(finger_landmarks) < 4:
            return 0.5  # Unknown state

        p0, p1, p2, p3 = finger_landmarks[0], finger_landmarks[1], finger_landmarks[2], finger_landmarks[3]

        # Vectors between joints (use 2D for stability)
        v1 = p1[:2] - p0[:2]  # MCP to PIP
        v2 = p2[:2] - p1[:2]  # PIP to DIP
        v3 = p3[:2] - p2[:2]  # DIP to TIP

        # Calculate angles at each joint
        angle1 = self._angle_between(v1, v2)  # Angle at PIP joint
        angle2 = self._angle_between(v2, v3)  # Angle at DIP joint

        # Convert angles to flexion:
        # - 180° = straight (no flexion) → 0.0
        # - 0° = fully bent → 1.0
        # Use average of both joints
        flexion1 = 1.0 - (angle1 / 180.0)
        flexion2 = 1.0 - (angle2 / 180.0)

        # Average flexion across both joints
        flexion = (flexion1 + flexion2) / 2.0

        return np.clip(flexion, 0.0, 1.0)

    def detect_pinch(self, thumb_tip: np.ndarray, index_tip: np.ndarray) -> bool:
        """
        Check if thumb and index finger are close enough for pinch.

        Uses 3D distance with weighted z-axis for better detection
        at different hand angles.
        """
        # Calculate 3D distance with weighted z-axis
        # x, y have full weight (1.0), z has configurable weight
        dx = thumb_tip[0] - index_tip[0]
        dy = thumb_tip[1] - index_tip[1]
        dz = (thumb_tip[2] - index_tip[2]) * self.z_axis_weight

        distance = np.sqrt(dx**2 + dy**2 + dz**2)
        return distance < self.pinch_threshold

    def detect_peace_sign(self, landmarks: np.ndarray) -> bool:
        """
        Detect peace sign gesture (index and middle finger extended).

        Phase 2: Uses finger flexion detection when enabled, falls back to
        distance-based detection otherwise. Combines both methods for robustness.

        Landmarks indices:
        - 1-4: Thumb (MCP, IP, TIP - 3 joints)
        - 5-8: Index (MCP, PIP, DIP, TIP)
        - 9-12: Middle (MCP, PIP, DIP, TIP)
        - 13-16: Ring (MCP, PIP, DIP, TIP)
        - 17-20: Pinky (MCP, PIP, DIP, TIP)
        """
        if self.use_flexion_detection:
            # Phase 2: Flexion-based detection (more robust)
            # Calculate flexion for each finger
            index_flexion = self._calculate_finger_flexion(landmarks[5:9])
            middle_flexion = self._calculate_finger_flexion(landmarks[9:13])
            ring_flexion = self._calculate_finger_flexion(landmarks[13:17])
            pinky_flexion = self._calculate_finger_flexion(landmarks[17:21])

            # Thumb has only 3 joints, so we need to handle it differently
            # Use landmarks 1-4 (MCP, IP, TIP + approximated 4th point)
            thumb_landmarks = np.array([landmarks[1], landmarks[2], landmarks[3], landmarks[4]])
            thumb_flexion = self._calculate_finger_flexion(thumb_landmarks)

            # Check if fingers match peace sign pattern
            index_extended = index_flexion < self.extended_flexion_max
            middle_extended = middle_flexion < self.extended_flexion_max
            ring_folded = ring_flexion > self.folded_flexion_min
            pinky_folded = pinky_flexion > self.folded_flexion_min
            thumb_folded = thumb_flexion > self.folded_flexion_min

            # Also check finger separation (hybrid approach)
            hand_scale = self._get_hand_scale(landmarks)
            separation_threshold = hand_scale * 0.25
            index_tip = landmarks[8]
            middle_tip = landmarks[12]
            fingers_apart = np.linalg.norm(index_tip[:2] - middle_tip[:2]) > separation_threshold

            return index_extended and middle_extended and ring_folded and pinky_folded and thumb_folded and fingers_apart

        else:
            # Phase 1: Distance-based detection (fallback)
            hand_scale = self._get_hand_scale(landmarks)

            index_tip = landmarks[8]
            middle_tip = landmarks[12]
            ring_tip = landmarks[16]
            pinky_tip = landmarks[20]
            thumb_tip = landmarks[4]
            palm = landmarks[0]

            extended_threshold = hand_scale * 1.1
            folded_threshold = hand_scale * 0.85
            separation_threshold = hand_scale * 0.25

            index_extended = np.linalg.norm(index_tip[:2] - palm[:2]) > extended_threshold
            middle_extended = np.linalg.norm(middle_tip[:2] - palm[:2]) > extended_threshold
            ring_folded = np.linalg.norm(ring_tip[:2] - palm[:2]) < folded_threshold
            pinky_folded = np.linalg.norm(pinky_tip[:2] - palm[:2]) < folded_threshold
            thumb_folded = np.linalg.norm(thumb_tip[:2] - palm[:2]) < folded_threshold
            fingers_apart = np.linalg.norm(index_tip[:2] - middle_tip[:2]) > separation_threshold

            return index_extended and middle_extended and ring_folded and pinky_folded and thumb_folded and fingers_apart

    def detect_three_finger(self, landmarks: np.ndarray) -> bool:
        """
        Detect three-finger gesture (index, middle, and ring extended).

        Phase 2: Uses finger flexion detection when enabled for more
        robust detection at different hand angles.
        """
        if self.use_flexion_detection:
            # Phase 2: Flexion-based detection (more robust)
            index_flexion = self._calculate_finger_flexion(landmarks[5:9])
            middle_flexion = self._calculate_finger_flexion(landmarks[9:13])
            ring_flexion = self._calculate_finger_flexion(landmarks[13:17])
            pinky_flexion = self._calculate_finger_flexion(landmarks[17:21])

            # Thumb flexion
            thumb_landmarks = np.array([landmarks[1], landmarks[2], landmarks[3], landmarks[4]])
            thumb_flexion = self._calculate_finger_flexion(thumb_landmarks)

            # Check if fingers match three-finger pattern
            # Ring finger slightly more lenient (tends to be harder to fully extend)
            index_extended = index_flexion < self.extended_flexion_max
            middle_extended = middle_flexion < self.extended_flexion_max
            ring_extended = ring_flexion < (self.extended_flexion_max + 0.1)  # More lenient
            pinky_folded = pinky_flexion > self.folded_flexion_min
            thumb_folded = thumb_flexion > self.folded_flexion_min

            return index_extended and middle_extended and ring_extended and pinky_folded and thumb_folded

        else:
            # Phase 1: Distance-based detection (fallback)
            hand_scale = self._get_hand_scale(landmarks)

            index_tip = landmarks[8]
            middle_tip = landmarks[12]
            ring_tip = landmarks[16]
            pinky_tip = landmarks[20]
            thumb_tip = landmarks[4]
            palm = landmarks[0]

            extended_threshold = hand_scale * 1.15
            ring_threshold = hand_scale * 1.05  # Ring finger more lenient
            folded_threshold = hand_scale * 0.80

            index_extended = np.linalg.norm(index_tip[:2] - palm[:2]) > extended_threshold
            middle_extended = np.linalg.norm(middle_tip[:2] - palm[:2]) > extended_threshold
            ring_extended = np.linalg.norm(ring_tip[:2] - palm[:2]) > ring_threshold
            pinky_folded = np.linalg.norm(pinky_tip[:2] - palm[:2]) < folded_threshold
            thumb_folded = np.linalg.norm(thumb_tip[:2] - palm[:2]) < folded_threshold

            return index_extended and middle_extended and ring_extended and pinky_folded and thumb_folded

    def detect_scroll(self, current_position: np.ndarray) -> Optional[int]:
        """
        Detect vertical scroll gesture.

        Returns:
            Positive for scroll up, negative for scroll down, None for no scroll
        """
        current_time = time.time()

        # Don't detect scroll too frequently
        if current_time - self.last_scroll_time < 0.05:  # 50ms debounce
            return None

        if self.last_scroll_y is None:
            self.last_scroll_y = current_position[1]
            return None

        # Calculate vertical movement
        delta_y = current_position[1] - self.last_scroll_y

        # Accumulate small movements
        self.scroll_accumulator += delta_y

        scroll_amount = None

        # Trigger scroll if accumulated movement exceeds threshold
        if abs(self.scroll_accumulator) > self.scroll_threshold:
            if self.scroll_accumulator > 0:
                scroll_amount = -1  # Scroll down (hand moved down)
            else:
                scroll_amount = 1  # Scroll up (hand moved up)

            self.scroll_accumulator = 0.0
            self.last_scroll_time = current_time

        self.last_scroll_y = current_position[1]
        return scroll_amount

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
        landmarks: np.ndarray,  # Full hand landmarks (21 points)
        tracking_point: np.ndarray
    ) -> GestureState:
        """
        Update gesture detection state with enhanced features.

        Args:
            landmarks: Full hand landmarks array (21, 3)
            tracking_point: Current tracking point

        Returns:
            GestureState with detected gesture
        """
        current_time = time.time()

        # Update stability tracking
        self.position_history.append(tracking_point[:2].copy())
        self.landmark_history.append(landmarks.copy())

        # Calculate confidence
        confidence = self._calculate_confidence(landmarks)

        # Require hand stability for gesture detection (but allow if confidence is very high)
        # Relaxed from 0.8 to use configurable threshold
        if not self._is_hand_stable() and confidence < self.stability_bypass_confidence:
            return GestureState(
                gesture=GestureType.NONE,
                confidence=confidence,
                duration=0.0
            )

        # Extract key points
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        middle_tip = landmarks[12]

        # Check for three-finger gesture (middle-click) - highest priority
        # Only check if confidence meets gesture-specific threshold
        if confidence >= self.confidence_thresholds[GestureType.THREE_FINGER]:
            if self.detect_three_finger(landmarks):
                if current_time - self.last_click_time >= self.debounce_time:
                    self.last_click_time = current_time
                    return GestureState(
                        gesture=GestureType.THREE_FINGER,
                        confidence=confidence,
                        duration=0.0
                    )

        # Check for peace sign (right-click) - second priority
        # Only check if confidence meets gesture-specific threshold
        if confidence >= self.confidence_thresholds[GestureType.PEACE_SIGN]:
            if self.detect_peace_sign(landmarks):
                if current_time - self.last_click_time >= self.debounce_time:
                    self.last_click_time = current_time
                    return GestureState(
                        gesture=GestureType.PEACE_SIGN,
                        confidence=confidence,
                        duration=0.0
                    )

        # Pinch detection (left-click and drag)
        is_pinching = self.detect_pinch(thumb_tip, index_tip)

        if is_pinching and not self.pinch_active:
            # Pinch just started
            self.pinch_active = True
            self.pinch_start_time = current_time

        elif not is_pinching and self.pinch_active:
            # Pinch released
            duration = current_time - self.pinch_start_time if self.pinch_start_time else 0

            # If was dragging, end drag
            if self.drag_active:
                self.drag_active = False
                self.pinch_active = False
                self.pinch_start_time = None
                return GestureState(
                    gesture=GestureType.DRAG_END,
                    confidence=confidence,
                    duration=duration
                )

            # Otherwise, if quick release, it's a click
            elif duration < self.drag_hold_time:
                self.pinch_active = False
                self.pinch_start_time = None
                # Check per-gesture confidence threshold
                if (confidence >= self.confidence_thresholds[GestureType.PINCH] and
                    current_time - self.last_click_time >= self.debounce_time):
                    self.last_click_time = current_time
                    return GestureState(
                        gesture=GestureType.PINCH,
                        confidence=confidence,
                        duration=duration
                    )

            self.pinch_active = False
            self.pinch_start_time = None

        elif is_pinching and self.pinch_active:
            # Pinch held
            duration = current_time - self.pinch_start_time

            # Check if should start drag
            if not self.drag_active and duration >= self.drag_hold_time:
                self.drag_active = True
                return GestureState(
                    gesture=GestureType.DRAG_START,
                    confidence=confidence,
                    duration=duration
                )
            elif self.drag_active:
                return GestureState(
                    gesture=GestureType.DRAG_HOLD,
                    confidence=confidence,
                    duration=duration
                )

        # Scroll detection (only when hand is open, not pinching)
        if not is_pinching:
            scroll_amount = self.detect_scroll(tracking_point)
            if scroll_amount is not None:
                gesture = GestureType.SCROLL_UP if scroll_amount > 0 else GestureType.SCROLL_DOWN
                return GestureState(
                    gesture=gesture,
                    confidence=confidence,
                    duration=0.0,
                    metadata={'amount': abs(scroll_amount)}
                )

        # Dwell detection (only if not pinching or dragging)
        # Check per-gesture confidence threshold
        if (not is_pinching and not self.drag_active and
            confidence >= self.confidence_thresholds[GestureType.DWELL] and
            self.detect_dwell(tracking_point)):
            if current_time - self.last_click_time >= self.debounce_time:
                self.last_click_time = current_time
                return GestureState(
                    gesture=GestureType.DWELL,
                    confidence=confidence,
                    duration=self.dwell_time
                )

        return GestureState(
            gesture=GestureType.NONE,
            confidence=confidence,
            duration=0.0
        )

    def reset(self):
        """Reset all state (call when hand is lost)."""
        self.last_position = None
        self.dwell_start = None
        self.pinch_active = False
        self.pinch_start_time = None
        self.drag_active = False
        self.last_scroll_y = None
        self.scroll_accumulator = 0.0
        self.position_history.clear()
        self.landmark_history.clear()
