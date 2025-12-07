"""
MediaPipe hand tracking wrapper.

Responsibilities:
- Process frames through MediaPipe Hands
- Extract hand landmarks with confidence scores
- Determine handedness (left/right)
- Provide normalized landmark coordinates
"""

import mediapipe as mp
import numpy as np
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class HandLandmarks:
    """Container for hand landmark data."""
    landmarks: np.ndarray  # Shape: (21, 3) - x, y, z for each landmark
    handedness: str        # "Left" or "Right"
    confidence: float      # Detection confidence 0.0 - 1.0
    visibility: Optional[np.ndarray] = None  # Per-landmark visibility scores (Phase 2)
    presence: Optional[np.ndarray] = None    # Per-landmark presence scores (Phase 2)

    @property
    def index_tip(self) -> np.ndarray:
        """Landmark 8: Index finger tip."""
        return self.landmarks[8]

    @property
    def thumb_tip(self) -> np.ndarray:
        """Landmark 4: Thumb tip."""
        return self.landmarks[4]

    @property
    def palm_center(self) -> np.ndarray:
        """Landmark 9: Middle finger MCP (approximate palm center)."""
        return self.landmarks[9]

    @property
    def wrist(self) -> np.ndarray:
        """Landmark 0: Wrist."""
        return self.landmarks[0]


class HandTracker:
    # MediaPipe landmark indices reference
    LANDMARK_NAMES = {
        0: "WRIST",
        1: "THUMB_CMC", 2: "THUMB_MCP", 3: "THUMB_IP", 4: "THUMB_TIP",
        5: "INDEX_MCP", 6: "INDEX_PIP", 7: "INDEX_DIP", 8: "INDEX_TIP",
        9: "MIDDLE_MCP", 10: "MIDDLE_PIP", 11: "MIDDLE_DIP", 12: "MIDDLE_TIP",
        13: "RING_MCP", 14: "RING_PIP", 15: "RING_DIP", 16: "RING_TIP",
        17: "PINKY_MCP", 18: "PINKY_PIP", 19: "PINKY_DIP", 20: "PINKY_TIP"
    }

    def __init__(
        self,
        max_hands: int = 1,
        min_detection_confidence: float = 0.7,
        min_tracking_confidence: float = 0.5,
        model_complexity: int = 0,  # 0 = lite (faster), 1 = full (more accurate)
        min_landmark_visibility: float = 0.5,  # Phase 2: Min visibility to accept hand
        min_landmark_presence: float = 0.5,     # Phase 2: Min presence to accept hand
        enable_visibility_filtering: bool = True  # Phase 2: Enable filtering
    ):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
            model_complexity=model_complexity
        )

        # Phase 2: Visibility filtering parameters
        self.min_landmark_visibility = min_landmark_visibility
        self.min_landmark_presence = min_landmark_presence
        self.enable_visibility_filtering = enable_visibility_filtering

    def _validate_landmarks(self, hand_landmarks) -> bool:
        """
        Validate landmark quality using visibility and presence scores.

        Phase 2: Filters out low-quality hand detections based on
        MediaPipe's per-landmark visibility and presence scores.

        Args:
            hand_landmarks: MediaPipe hand landmarks object

        Returns:
            True if hand passes quality checks, False otherwise
        """
        if not self.enable_visibility_filtering:
            return True

        # Critical landmarks that must be visible for gestures
        critical_landmarks = [4, 8, 12, 16, 20]  # All fingertips

        for idx in critical_landmarks:
            lm = hand_landmarks.landmark[idx]

            # Check visibility (is landmark visible in frame?)
            if hasattr(lm, 'visibility') and lm.visibility < self.min_landmark_visibility:
                return False

            # Check presence (confidence that landmark exists)
            if hasattr(lm, 'presence') and lm.presence < self.min_landmark_presence:
                return False

        return True

    def process(self, frame_rgb: np.ndarray) -> Optional[List[HandLandmarks]]:
        """
        Process a frame and return detected hands.

        Phase 2: Includes visibility filtering to reject low-quality detections.

        Args:
            frame_rgb: RGB image (not BGR!)

        Returns:
            List of HandLandmarks or None if no hands detected
        """
        results = self.hands.process(frame_rgb)

        if not results.multi_hand_landmarks:
            return None

        hands = []
        for hand_landmarks, handedness in zip(
            results.multi_hand_landmarks,
            results.multi_handedness
        ):
            # Phase 2: Validate landmark quality before accepting
            if not self._validate_landmarks(hand_landmarks):
                continue  # Skip this hand - low quality landmarks

            # Convert landmarks to numpy array
            landmarks = np.array([
                [lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark
            ])

            # Phase 2: Extract visibility and presence scores
            visibility = np.array([
                lm.visibility if hasattr(lm, 'visibility') else 1.0
                for lm in hand_landmarks.landmark
            ])
            presence = np.array([
                lm.presence if hasattr(lm, 'presence') else 1.0
                for lm in hand_landmarks.landmark
            ])

            hands.append(HandLandmarks(
                landmarks=landmarks,
                handedness=handedness.classification[0].label,
                confidence=handedness.classification[0].score,
                visibility=visibility,
                presence=presence
            ))

        return hands if hands else None

    def close(self):
        """Release MediaPipe resources."""
        self.hands.close()
