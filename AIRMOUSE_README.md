# AirMouse - Camera-Based Hand Tracking Mouse

A computer vision-powered virtual mouse that tracks hand movements via webcam and translates them into cursor control. Move your hand in the air, and the cursor follows.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [System Architecture](#system-architecture)
3. [Technology Stack](#technology-stack)
4. [Directory Structure](#directory-structure)
5. [Core Modules](#core-modules)
6. [Implementation Guide](#implementation-guide)
7. [Configuration](#configuration)
8. [Build Instructions](#build-instructions)
9. [Testing Strategy](#testing-strategy)
10. [Performance Targets](#performance-targets)
11. [Known Challenges & Solutions](#known-challenges--solutions)
12. [Future Enhancements](#future-enhancements)

---

## Project Overview

### Concept

AirMouse replaces the traditional mouse with hand gestures captured by a webcam. The system defines a virtual "neutral zone" (center point) where the cursor remains stationary. As the user moves their hand away from this center, the cursor moves proportionally in that direction.

### Core Features

- **Hand tracking**: Real-time palm/index finger detection using MediaPipe
- **Cursor control**: Smooth, low-latency cursor movement via system APIs
- **Click gestures**: Pinch-to-click, dwell-click, or external trigger support
- **Calibration system**: User-defined neutral zone and sensitivity
- **Smoothing pipeline**: Jitter reduction through filtering algorithms
- **GUI overlay**: Visual feedback showing tracking state and zones

### Use Cases

- Accessibility tool for users with limited mobility
- Touchless control in sterile/industrial environments
- Presentation control from a distance
- Experimental/educational computer vision project

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AirMouse System                                │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   CAPTURE    │───▶│   TRACKING   │───▶│  PROCESSING  │───▶│   OUTPUT     │
│    LAYER     │    │    LAYER     │    │    LAYER     │    │    LAYER     │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
       │                   │                   │                   │
       ▼                   ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  - Webcam    │    │  - MediaPipe │    │  - Smoothing │    │  - PyAutoGUI │
│  - OpenCV    │    │  - Landmark  │    │  - Zone Map  │    │  - Pynput    │
│  - Frame     │    │    Extract   │    │  - Gesture   │    │  - System    │
│    Buffer    │    │  - Hand      │    │    Detect    │    │    Cursor    │
│              │    │    Classify  │    │  - Calibrate │    │  - Click     │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘


                        ┌─────────────────────────┐
                        │      CORE PIPELINE      │
                        └─────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
        ▼                           ▼                           ▼
┌───────────────┐          ┌───────────────┐          ┌───────────────┐
│   CAPTURE     │          │   PROCESS     │          │   EXECUTE     │
│───────────────│          │───────────────│          │───────────────│
│ 1. Get frame  │          │ 1. Smooth     │          │ 1. Move cursor│
│ 2. Flip/resize│   ──▶    │ 2. Map coords │   ──▶    │ 2. Check click│
│ 3. RGB convert│          │ 3. Detect gest│          │ 3. Update GUI │
│ 4. Send to MP │          │ 4. Apply zones│          │ 4. Loop back  │
└───────────────┘          └───────────────┘          └───────────────┘


                    ┌─────────────────────────────────┐
                    │       GESTURE STATE MACHINE     │
                    └─────────────────────────────────┘

                              ┌─────────┐
                              │  IDLE   │
                              └────┬────┘
                                   │ hand detected
                                   ▼
                              ┌─────────┐
                         ┌────│ TRACKING│────┐
                         │    └────┬────┘    │
                  pinch  │         │         │ hand lost
                  detect │         │ move    │
                         ▼         ▼         ▼
                    ┌─────────┐ ┌─────────┐ ┌─────────┐
                    │ CLICKING│ │ MOVING  │ │  LOST   │
                    └─────────┘ └─────────┘ └─────────┘
                         │                       │
                         │ release               │ timeout
                         ▼                       ▼
                    ┌─────────┐            ┌─────────┐
                    │ TRACKED │            │  IDLE   │
                    └─────────┘            └─────────┘
```

### Data Flow

```
Camera Frame (BGR, 640x480)
        │
        ▼
    Flip Horizontal (mirror for intuitive control)
        │
        ▼
    Convert to RGB (MediaPipe requirement)
        │
        ▼
    MediaPipe Hands Processing
        │
        ├──▶ No hand detected ──▶ Return to IDLE state
        │
        ▼
    Extract Landmark Coordinates
        │
        ├──▶ Index finger tip (landmark 8) - primary tracking point
        ├──▶ Thumb tip (landmark 4) - for pinch detection
        └──▶ Palm center (landmark 9) - alternative tracking point
        │
        ▼
    Normalize to Frame Dimensions (0.0 - 1.0)
        │
        ▼
    Apply Smoothing Filter (EMA or Kalman)
        │
        ▼
    Calculate Offset from Center Zone
        │
        ├──▶ Inside dead zone ──▶ No cursor movement
        │
        ▼
    Map to Screen Coordinates (with sensitivity multiplier)
        │
        ▼
    Apply Movement Bounds (clamp to screen edges)
        │
        ▼
    Update System Cursor Position
        │
        ▼
    Check Gesture State (pinch distance)
        │
        ├──▶ Pinch detected ──▶ Trigger click event
        │
        ▼
    Render Debug Overlay (optional)
        │
        ▼
    Loop (target: 30+ FPS)
```

---

## Technology Stack

### Required Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `python` | >= 3.9 | Runtime |
| `opencv-python` | >= 4.8.0 | Camera capture, image processing |
| `mediapipe` | >= 0.10.0 | Hand landmark detection |
| `pyautogui` | >= 0.9.54 | Cross-platform cursor control |
| `pynput` | >= 1.7.6 | Mouse click events, keyboard hotkeys |
| `numpy` | >= 1.24.0 | Numerical operations, filtering |
| `screeninfo` | >= 0.8.1 | Multi-monitor screen resolution detection |

### Optional Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `filterpy` | >= 1.4.5 | Kalman filter implementation |
| `tkinter` | (builtin) | Configuration GUI |
| `pystray` | >= 0.19.4 | System tray integration |
| `Pillow` | >= 10.0.0 | Icon/image processing for tray |

### Installation Command

```bash
pip install opencv-python mediapipe pyautogui pynput numpy screeninfo filterpy pystray Pillow
```

### Platform-Specific Notes

**Linux**: Install `python3-tk` for GUI, grant input permissions:
```bash
sudo apt install python3-tk
sudo usermod -aG input $USER
```

**macOS**: Grant Accessibility and Camera permissions in System Preferences.

**Windows**: No additional setup required; all packages work out of the box.

---

## Directory Structure

```
airmouse/
│
├── README.md                   # This file
├── requirements.txt            # Dependency list
├── setup.py                    # Package installation script
├── config.yaml                 # User configuration file
│
├── src/
│   ├── __init__.py
│   │
│   ├── main.py                 # Application entry point
│   │
│   ├── capture/
│   │   ├── __init__.py
│   │   ├── camera.py           # Webcam capture handler
│   │   └── frame_buffer.py     # Frame buffering for latency reduction
│   │
│   ├── tracking/
│   │   ├── __init__.py
│   │   ├── hand_tracker.py     # MediaPipe hand detection wrapper
│   │   ├── landmark_extractor.py   # Extract specific landmarks
│   │   └── gesture_detector.py # Pinch, swipe, dwell detection
│   │
│   ├── processing/
│   │   ├── __init__.py
│   │   ├── smoothing.py        # EMA, Kalman, One-Euro filters
│   │   ├── coordinate_mapper.py    # Camera coords → screen coords
│   │   ├── zone_manager.py     # Dead zone, boundary handling
│   │   └── calibration.py      # Center point calibration routine
│   │
│   ├── output/
│   │   ├── __init__.py
│   │   ├── cursor_controller.py    # System cursor manipulation
│   │   ├── click_handler.py    # Click event dispatching
│   │   └── hotkey_manager.py   # Keyboard shortcuts (pause, recalibrate)
│   │
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── overlay.py          # Debug visualization overlay
│   │   ├── tray_icon.py        # System tray menu
│   │   └── config_gui.py       # Settings window (Tkinter)
│   │
│   └── utils/
│       ├── __init__.py
│       ├── config_loader.py    # YAML config parsing
│       ├── logger.py           # Logging setup
│       └── performance.py      # FPS counter, latency measurement
│
├── tests/
│   ├── __init__.py
│   ├── test_tracking.py
│   ├── test_smoothing.py
│   ├── test_coordinate_mapper.py
│   └── test_gesture_detector.py
│
└── assets/
    ├── icon.png                # Application icon
    └── calibration_target.png  # Visual target for calibration
```

---

## Core Modules

### 1. Camera Capture (`src/capture/camera.py`)

```python
"""
Camera capture module with configurable resolution and FPS.

Responsibilities:
- Initialize webcam connection
- Capture frames in a separate thread (non-blocking)
- Handle camera disconnection gracefully
- Provide frame skipping for performance tuning
"""

import cv2
import threading
from typing import Optional
import numpy as np


class CameraCapture:
    def __init__(
        self,
        camera_index: int = 0,
        width: int = 640,
        height: int = 480,
        fps: int = 30
    ):
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.fps = fps
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.frame: Optional[np.ndarray] = None
        self.running = False
        self.lock = threading.Lock()
        self.thread: Optional[threading.Thread] = None
    
    def start(self) -> bool:
        """Initialize camera and start capture thread."""
        self.cap = cv2.VideoCapture(self.camera_index)
        
        if not self.cap.isOpened():
            return False
        
        # Configure camera
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize latency
        
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        
        return True
    
    def _capture_loop(self):
        """Continuous capture loop running in background thread."""
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                # Flip horizontally for mirror effect
                frame = cv2.flip(frame, 1)
                with self.lock:
                    self.frame = frame
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Get the most recent frame (non-blocking)."""
        with self.lock:
            return self.frame.copy() if self.frame is not None else None
    
    def stop(self):
        """Stop capture and release camera."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        if self.cap:
            self.cap.release()
    
    def __enter__(self):
        self.start()
        return self
    
    def __exit__(self, *args):
        self.stop()
```

### 2. Hand Tracker (`src/tracking/hand_tracker.py`)

```python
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
        model_complexity: int = 0  # 0 = lite (faster), 1 = full (more accurate)
    ):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
            model_complexity=model_complexity
        )
    
    def process(self, frame_rgb: np.ndarray) -> Optional[List[HandLandmarks]]:
        """
        Process a frame and return detected hands.
        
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
            # Convert landmarks to numpy array
            landmarks = np.array([
                [lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark
            ])
            
            hands.append(HandLandmarks(
                landmarks=landmarks,
                handedness=handedness.classification[0].label,
                confidence=handedness.classification[0].score
            ))
        
        return hands
    
    def close(self):
        """Release MediaPipe resources."""
        self.hands.close()
```

### 3. Gesture Detector (`src/tracking/gesture_detector.py`)

```python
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
```

### 4. Smoothing Filters (`src/processing/smoothing.py`)

```python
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
```

### 5. Coordinate Mapper (`src/processing/coordinate_mapper.py`)

```python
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
```

### 6. Cursor Controller (`src/output/cursor_controller.py`)

```python
"""
System cursor manipulation.

Responsibilities:
- Move cursor to absolute positions
- Handle click events (left, right, double)
- Manage drag operations
- Provide scroll functionality
"""

import pyautogui
from pynput.mouse import Button, Controller as MouseController
from typing import Tuple, Optional
from enum import Enum, auto
import time


class ClickType(Enum):
    LEFT = auto()
    RIGHT = auto()
    MIDDLE = auto()
    DOUBLE = auto()


class CursorController:
    def __init__(self, use_pynput: bool = True):
        """
        Args:
            use_pynput: Use pynput (True) or pyautogui (False) for control.
                        pynput is generally faster and more reliable.
        """
        self.use_pynput = use_pynput
        
        if use_pynput:
            self.mouse = MouseController()
        
        # Disable pyautogui fail-safe (move to corner to abort)
        # Enable this during development, disable for production
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0  # Remove default pause between actions
        
        # Drag state
        self.is_dragging = False
        self.drag_button: Optional[Button] = None
    
    def move_to(self, x: int, y: int):
        """Move cursor to absolute position."""
        if self.use_pynput:
            self.mouse.position = (x, y)
        else:
            pyautogui.moveTo(x, y, _pause=False)
    
    def get_position(self) -> Tuple[int, int]:
        """Get current cursor position."""
        if self.use_pynput:
            return self.mouse.position
        else:
            return pyautogui.position()
    
    def click(self, click_type: ClickType = ClickType.LEFT):
        """Perform a click action."""
        if self.use_pynput:
            button_map = {
                ClickType.LEFT: Button.left,
                ClickType.RIGHT: Button.right,
                ClickType.MIDDLE: Button.middle,
                ClickType.DOUBLE: Button.left
            }
            button = button_map[click_type]
            
            if click_type == ClickType.DOUBLE:
                self.mouse.click(button, 2)
            else:
                self.mouse.click(button)
        else:
            if click_type == ClickType.LEFT:
                pyautogui.click(_pause=False)
            elif click_type == ClickType.RIGHT:
                pyautogui.rightClick(_pause=False)
            elif click_type == ClickType.MIDDLE:
                pyautogui.middleClick(_pause=False)
            elif click_type == ClickType.DOUBLE:
                pyautogui.doubleClick(_pause=False)
    
    def start_drag(self, button: ClickType = ClickType.LEFT):
        """Begin a drag operation."""
        if self.is_dragging:
            return
        
        if self.use_pynput:
            btn = Button.left if button == ClickType.LEFT else Button.right
            self.mouse.press(btn)
            self.drag_button = btn
        else:
            pyautogui.mouseDown(_pause=False)
        
        self.is_dragging = True
    
    def end_drag(self):
        """End a drag operation."""
        if not self.is_dragging:
            return
        
        if self.use_pynput:
            if self.drag_button:
                self.mouse.release(self.drag_button)
                self.drag_button = None
        else:
            pyautogui.mouseUp(_pause=False)
        
        self.is_dragging = False
    
    def scroll(self, amount: int, horizontal: bool = False):
        """
        Scroll the mouse wheel.
        
        Args:
            amount: Positive = up/right, Negative = down/left
            horizontal: If True, scroll horizontally
        """
        if self.use_pynput:
            if horizontal:
                self.mouse.scroll(amount, 0)
            else:
                self.mouse.scroll(0, amount)
        else:
            if horizontal:
                pyautogui.hscroll(amount, _pause=False)
            else:
                pyautogui.scroll(amount, _pause=False)
```

### 7. Main Application (`src/main.py`)

```python
"""
AirMouse main application entry point.

Orchestrates all components and runs the main loop.
"""

import cv2
import numpy as np
import argparse
import yaml
import time
from pathlib import Path
from typing import Optional

# Local imports
from capture.camera import CameraCapture
from tracking.hand_tracker import HandTracker, HandLandmarks
from tracking.gesture_detector import GestureDetector, GestureType
from processing.smoothing import create_filter, SmoothingFilter
from processing.coordinate_mapper import CoordinateMapper, ZoneConfig, ScreenBounds
from output.cursor_controller import CursorController, ClickType
from utils.performance import FPSCounter


class AirMouse:
    def __init__(self, config_path: Optional[str] = None):
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize components
        self.camera = CameraCapture(
            camera_index=self.config.get("camera_index", 0),
            width=self.config.get("camera_width", 640),
            height=self.config.get("camera_height", 480),
            fps=self.config.get("camera_fps", 30)
        )
        
        self.tracker = HandTracker(
            max_hands=1,
            min_detection_confidence=self.config.get("detection_confidence", 0.7),
            min_tracking_confidence=self.config.get("tracking_confidence", 0.5),
            model_complexity=self.config.get("model_complexity", 0)
        )
        
        self.gesture_detector = GestureDetector(
            pinch_threshold=self.config.get("pinch_threshold", 0.05),
            dwell_time=self.config.get("dwell_time", 0.5),
            debounce_time=self.config.get("debounce_time", 0.15)
        )
        
        self.smoothing_filter = create_filter(
            self.config.get("filter_type", "one_euro"),
            **self.config.get("filter_params", {})
        )
        
        zone_config = ZoneConfig(
            center=(0.5, 0.5),
            dead_zone_radius=self.config.get("dead_zone_radius", 0.05),
            active_zone_radius=self.config.get("active_zone_radius", 0.35)
        )
        
        self.coordinate_mapper = CoordinateMapper(
            zone_config=zone_config,
            sensitivity=self.config.get("sensitivity", 1.5),
            acceleration=self.config.get("acceleration", 1.2)
        )
        
        self.cursor = CursorController(use_pynput=True)
        self.fps_counter = FPSCounter()
        
        # State
        self.running = False
        self.paused = False
        self.show_debug = self.config.get("show_debug", True)
        self.tracking_point = self.config.get("tracking_point", "index")  # "index" or "palm"
    
    def _load_config(self, config_path: Optional[str]) -> dict:
        """Load configuration from YAML file or use defaults."""
        defaults = {
            "camera_index": 0,
            "camera_width": 640,
            "camera_height": 480,
            "camera_fps": 30,
            "detection_confidence": 0.7,
            "tracking_confidence": 0.5,
            "model_complexity": 0,
            "pinch_threshold": 0.05,
            "dwell_time": 0.5,
            "debounce_time": 0.15,
            "filter_type": "one_euro",
            "filter_params": {"min_cutoff": 1.0, "beta": 0.007},
            "dead_zone_radius": 0.05,
            "active_zone_radius": 0.35,
            "sensitivity": 1.5,
            "acceleration": 1.2,
            "show_debug": True,
            "tracking_point": "index"
        }
        
        if config_path and Path(config_path).exists():
            with open(config_path, "r") as f:
                user_config = yaml.safe_load(f)
                defaults.update(user_config)
        
        return defaults
    
    def _get_tracking_point(self, hand: HandLandmarks) -> np.ndarray:
        """Get the point to track based on configuration."""
        if self.tracking_point == "palm":
            return hand.palm_center
        return hand.index_tip
    
    def _draw_debug_overlay(
        self,
        frame: np.ndarray,
        hand: Optional[HandLandmarks],
        smoothed_pos: Optional[np.ndarray],
        fps: float
    ) -> np.ndarray:
        """Draw debug visualization on frame."""
        h, w = frame.shape[:2]
        
        # Draw center zone
        center_x = int(self.coordinate_mapper.zone.center[0] * w)
        center_y = int(self.coordinate_mapper.zone.center[1] * h)
        dead_radius = int(self.coordinate_mapper.zone.dead_zone_radius * w)
        active_radius = int(self.coordinate_mapper.zone.active_zone_radius * w)
        
        cv2.circle(frame, (center_x, center_y), dead_radius, (0, 255, 0), 2)
        cv2.circle(frame, (center_x, center_y), active_radius, (255, 255, 0), 1)
        cv2.drawMarker(frame, (center_x, center_y), (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
        
        if hand is not None:
            # Draw hand landmarks
            for i, (x, y, z) in enumerate(hand.landmarks):
                px, py = int(x * w), int(y * h)
                color = (0, 0, 255) if i in [4, 8] else (255, 0, 0)  # Highlight thumb/index
                cv2.circle(frame, (px, py), 4, color, -1)
            
            # Draw connections
            connections = [
                (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
                (0, 5), (5, 6), (6, 7), (7, 8),  # Index
                (0, 9), (9, 10), (10, 11), (11, 12),  # Middle
                (0, 13), (13, 14), (14, 15), (15, 16),  # Ring
                (0, 17), (17, 18), (18, 19), (19, 20),  # Pinky
                (5, 9), (9, 13), (13, 17)  # Palm
            ]
            for start, end in connections:
                p1 = (int(hand.landmarks[start][0] * w), int(hand.landmarks[start][1] * h))
                p2 = (int(hand.landmarks[end][0] * w), int(hand.landmarks[end][1] * h))
                cv2.line(frame, p1, p2, (200, 200, 200), 1)
            
            # Draw tracking point
            if smoothed_pos is not None:
                px, py = int(smoothed_pos[0] * w), int(smoothed_pos[1] * h)
                cv2.circle(frame, (px, py), 10, (0, 255, 255), 2)
        
        # Draw FPS
        cv2.putText(frame, f"FPS: {fps:.1f}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Draw state
        state = "PAUSED" if self.paused else "TRACKING" if hand else "NO HAND"
        color = (0, 255, 255) if self.paused else (0, 255, 0) if hand else (0, 0, 255)
        cv2.putText(frame, state, (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        return frame
    
    def calibrate(self):
        """Run calibration routine to set center point."""
        print("Calibration: Move your hand to the desired center position and press 'c'")
        
        with self.camera:
            while True:
                frame = self.camera.get_frame()
                if frame is None:
                    continue
                
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                hands = self.tracker.process(frame_rgb)
                
                if hands:
                    hand = hands[0]
                    point = self._get_tracking_point(hand)
                    
                    h, w = frame.shape[:2]
                    px, py = int(point[0] * w), int(point[1] * h)
                    cv2.circle(frame, (px, py), 15, (0, 255, 0), 3)
                    cv2.putText(frame, "Press 'c' to set center here", (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                cv2.imshow("Calibration", frame)
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('c') and hands:
                    point = self._get_tracking_point(hands[0])
                    self.coordinate_mapper.set_center(point[0], point[1])
                    print(f"Center set to: ({point[0]:.3f}, {point[1]:.3f})")
                    break
                elif key == ord('q') or key == 27:
                    break
        
        cv2.destroyAllWindows()
    
    def run(self):
        """Main application loop."""
        print("Starting AirMouse...")
        print("Controls:")
        print("  'q' or ESC: Quit")
        print("  'p': Pause/Resume tracking")
        print("  'c': Recalibrate center")
        print("  'd': Toggle debug overlay")
        
        if not self.camera.start():
            print("Error: Could not open camera")
            return
        
        self.running = True
        
        try:
            while self.running:
                # Capture frame
                frame = self.camera.get_frame()
                if frame is None:
                    continue
                
                # Update FPS
                fps = self.fps_counter.update()
                
                hand: Optional[HandLandmarks] = None
                smoothed_pos: Optional[np.ndarray] = None
                
                if not self.paused:
                    # Process frame
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    hands = self.tracker.process(frame_rgb)
                    
                    if hands:
                        hand = hands[0]
                        tracking_point = self._get_tracking_point(hand)
                        
                        # Apply smoothing
                        smoothed_pos = self.smoothing_filter.update(tracking_point)
                        
                        # Map to screen coordinates
                        screen_x, screen_y = self.coordinate_mapper.map_relative(smoothed_pos)
                        
                        # Move cursor
                        self.cursor.move_to(screen_x, screen_y)
                        
                        # Detect gestures
                        gesture = self.gesture_detector.update(
                            hand.thumb_tip,
                            hand.index_tip,
                            tracking_point
                        )
                        
                        # Handle click gestures
                        if gesture.gesture == GestureType.PINCH and gesture.duration == 0:
                            self.cursor.click(ClickType.LEFT)
                        elif gesture.gesture == GestureType.DWELL:
                            self.cursor.click(ClickType.LEFT)
                    else:
                        # No hand detected - reset filters
                        self.smoothing_filter.reset()
                        self.gesture_detector.reset()
                
                # Draw debug overlay
                if self.show_debug:
                    frame = self._draw_debug_overlay(frame, hand, smoothed_pos, fps)
                    cv2.imshow("AirMouse", frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:
                    self.running = False
                elif key == ord('p'):
                    self.paused = not self.paused
                    print(f"{'Paused' if self.paused else 'Resumed'}")
                elif key == ord('c'):
                    self.paused = True
                    self.calibrate()
                    self.paused = False
                elif key == ord('d'):
                    self.show_debug = not self.show_debug
                    if not self.show_debug:
                        cv2.destroyAllWindows()
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Release all resources."""
        self.camera.stop()
        self.tracker.close()
        cv2.destroyAllWindows()
        print("AirMouse stopped.")


def main():
    parser = argparse.ArgumentParser(description="AirMouse - Camera-based hand tracking mouse")
    parser.add_argument("-c", "--config", type=str, help="Path to config file")
    parser.add_argument("--calibrate", action="store_true", help="Run calibration on startup")
    parser.add_argument("--no-debug", action="store_true", help="Disable debug overlay")
    args = parser.parse_args()
    
    app = AirMouse(config_path=args.config)
    
    if args.no_debug:
        app.show_debug = False
    
    if args.calibrate:
        app.calibrate()
    
    app.run()


if __name__ == "__main__":
    main()
```

### 8. Performance Utilities (`src/utils/performance.py`)

```python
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
```

---

## Implementation Guide

### Phase 1: Core Tracking (Days 1-2)

1. **Set up project structure** - Create directory layout as specified
2. **Implement `CameraCapture`** - Test with basic frame display
3. **Implement `HandTracker`** - Verify landmark detection
4. **Test integration** - Display landmarks overlaid on video feed

**Milestone**: Hand landmarks visible on camera feed

### Phase 2: Cursor Control (Days 3-4)

1. **Implement `CoordinateMapper`** - Start with absolute mapping
2. **Implement `CursorController`** - Test basic cursor movement
3. **Integrate tracking → cursor** - Move cursor based on hand position
4. **Add zone-based relative mapping** - Implement dead zone and proportional control

**Milestone**: Cursor moves when hand moves

### Phase 3: Smoothing & Gestures (Days 5-6)

1. **Implement smoothing filters** - Start with EMA, then One-Euro
2. **Implement `GestureDetector`** - Pinch detection first
3. **Add click handling** - Wire pinch gesture to mouse click
4. **Tune parameters** - Adjust thresholds for responsiveness vs. stability

**Milestone**: Smooth cursor movement with click capability

### Phase 4: Polish & Features (Days 7-8)

1. **Add calibration routine** - User-defined center point
2. **Implement debug overlay** - Visualization of zones and state
3. **Add configuration file support** - YAML config loading
4. **Add keyboard controls** - Pause, recalibrate, quit

**Milestone**: Fully functional application

### Phase 5: Optional Enhancements (Days 9+)

1. **System tray integration** - Background operation
2. **Settings GUI** - Tkinter configuration window
3. **Multi-gesture support** - Right-click, drag, scroll
4. **Performance optimization** - Threading, lower resolution modes

---

## Configuration

### Default Configuration File (`config.yaml`)

```yaml
# Camera settings
camera_index: 0
camera_width: 640
camera_height: 480
camera_fps: 30

# Hand tracking
detection_confidence: 0.7
tracking_confidence: 0.5
model_complexity: 0  # 0 = lite (faster), 1 = full (more accurate)
tracking_point: "index"  # "index" or "palm"

# Gesture detection
pinch_threshold: 0.05
dwell_time: 0.5
debounce_time: 0.15

# Smoothing filter
filter_type: "one_euro"  # "ema", "one_euro", or "kalman"
filter_params:
  min_cutoff: 1.0
  beta: 0.007

# Coordinate mapping
dead_zone_radius: 0.05
active_zone_radius: 0.35
sensitivity: 1.5
acceleration: 1.2

# UI
show_debug: true
```

### Parameter Tuning Guide

| Parameter | Effect of Increasing | Recommended Range |
|-----------|---------------------|-------------------|
| `detection_confidence` | Fewer false detections, may miss valid hands | 0.6 - 0.8 |
| `tracking_confidence` | More stable tracking, may lose track faster | 0.4 - 0.6 |
| `pinch_threshold` | Easier to trigger click, more false clicks | 0.03 - 0.08 |
| `dwell_time` | Longer hold for dwell click | 0.3 - 1.0 |
| `dead_zone_radius` | Larger "rest" area, less sensitive | 0.03 - 0.10 |
| `active_zone_radius` | Larger movement range before max speed | 0.25 - 0.50 |
| `sensitivity` | Faster cursor movement | 1.0 - 3.0 |
| `acceleration` | More speed difference slow/fast movement | 1.0 - 2.0 |
| One-Euro `min_cutoff` | Less smoothing at low speeds | 0.5 - 2.0 |
| One-Euro `beta` | More responsive to speed changes | 0.001 - 0.01 |

---

## Build Instructions

### Quick Start

```bash
# Clone/create project directory
mkdir airmouse && cd airmouse

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install opencv-python mediapipe pyautogui pynput numpy screeninfo pyyaml

# Run
python src/main.py
```

### Requirements File (`requirements.txt`)

```
opencv-python>=4.8.0
mediapipe>=0.10.0
pyautogui>=0.9.54
pynput>=1.7.6
numpy>=1.24.0
screeninfo>=0.8.1
PyYAML>=6.0
filterpy>=1.4.5
```

### Building Executable (Optional)

```bash
pip install pyinstaller

pyinstaller --onefile --windowed --name AirMouse \
    --add-data "config.yaml:." \
    --add-data "assets:assets" \
    src/main.py
```

---

## Testing Strategy

### Unit Tests (`tests/`)

```python
# tests/test_smoothing.py
import numpy as np
import pytest
from src.processing.smoothing import ExponentialMovingAverage, OneEuroFilter


def test_ema_smoothing():
    """EMA should reduce noise while following trend."""
    ema = ExponentialMovingAverage(alpha=0.3)
    
    # Simulate noisy input moving from 0 to 1
    inputs = np.linspace(0, 1, 20) + np.random.normal(0, 0.1, 20)
    outputs = [ema.update(np.array([x, 0])) for x in inputs]
    
    # Output should be smoother (lower variance)
    input_var = np.var([x for x in inputs])
    output_var = np.var([o[0] for o in outputs])
    assert output_var < input_var


def test_ema_reset():
    """Reset should clear filter state."""
    ema = ExponentialMovingAverage(alpha=0.3)
    ema.update(np.array([1.0, 1.0]))
    ema.reset()
    assert ema.value is None


def test_one_euro_adaptive():
    """One-Euro should smooth more for slow movements."""
    oef = OneEuroFilter(min_cutoff=1.0, beta=0.1)
    
    # Slow movement - should smooth heavily
    slow_outputs = []
    for i in range(50):
        pos = np.array([i * 0.001, 0.0])
        slow_outputs.append(oef.update(pos))
    
    oef.reset()
    
    # Fast movement - should smooth less
    fast_outputs = []
    for i in range(50):
        pos = np.array([i * 0.05, 0.0])
        fast_outputs.append(oef.update(pos))
    
    # Fast movement should track more closely
    slow_lag = abs(slow_outputs[-1][0] - 0.049)
    fast_lag = abs(fast_outputs[-1][0] - 2.45)
    
    # Relative lag should be lower for fast movement
    assert (fast_lag / 2.45) < (slow_lag / 0.049)
```

### Integration Tests

```python
# tests/test_integration.py
import numpy as np
from src.tracking.hand_tracker import HandTracker, HandLandmarks
from src.tracking.gesture_detector import GestureDetector, GestureType


def test_pinch_detection_integration():
    """Test that pinch is detected when thumb/index are close."""
    detector = GestureDetector(pinch_threshold=0.05)
    
    # Simulate thumb and index close together
    thumb = np.array([0.5, 0.5, 0.0])
    index = np.array([0.52, 0.51, 0.0])
    palm = np.array([0.5, 0.6, 0.0])
    
    gesture = detector.update(thumb, index, palm)
    assert gesture.gesture == GestureType.PINCH


def test_no_pinch_when_apart():
    """Test that no pinch when fingers are apart."""
    detector = GestureDetector(pinch_threshold=0.05)
    
    thumb = np.array([0.3, 0.5, 0.0])
    index = np.array([0.7, 0.5, 0.0])
    palm = np.array([0.5, 0.6, 0.0])
    
    gesture = detector.update(thumb, index, palm)
    assert gesture.gesture == GestureType.NONE
```

### Manual Test Checklist

- [ ] Camera opens without errors
- [ ] Hand is detected when visible
- [ ] Cursor moves smoothly following hand
- [ ] Dead zone stops cursor movement
- [ ] Pinch triggers left click
- [ ] Click debouncing prevents double-clicks
- [ ] Calibration sets new center point
- [ ] Pause stops all tracking
- [ ] Works on multiple screen resolutions
- [ ] Performance stays above 25 FPS

---

## Performance Targets

| Metric | Target | Acceptable | Notes |
|--------|--------|------------|-------|
| Frame rate | 30+ FPS | 25+ FPS | Higher = smoother cursor |
| End-to-end latency | <30ms | <50ms | Camera capture → cursor update |
| Detection latency | <15ms | <25ms | Frame → landmarks |
| CPU usage | <25% | <40% | Single core, modern CPU |
| Memory usage | <300MB | <500MB | Includes MediaPipe model |

### Optimization Tips

1. **Use model_complexity=0** for MediaPipe (lite model)
2. **Reduce camera resolution** to 480p if needed
3. **Skip frames** during high CPU load
4. **Use threading** for camera capture
5. **Disable debug overlay** in production mode

---

## Known Challenges & Solutions

### 1. Tracking Jitter

**Problem**: Cursor shakes when hand is stationary.

**Solutions**:
- Increase smoothing filter strength
- Enlarge dead zone
- Use Kalman filter for predictive smoothing
- Ensure good lighting

### 2. Click False Positives

**Problem**: Clicks trigger unintentionally.

**Solutions**:
- Increase `pinch_threshold`
- Add debounce time
- Require pinch hold duration
- Use confidence scoring

### 3. Hand Detection Loss

**Problem**: Tracking frequently loses the hand.

**Solutions**:
- Lower `min_detection_confidence`
- Improve lighting conditions
- Keep hand closer to camera
- Use higher `model_complexity`

### 4. High Latency

**Problem**: Cursor lags behind hand movement.

**Solutions**:
- Reduce camera buffer size
- Lower smoothing filter strength
- Use threaded capture
- Profile for bottlenecks

### 5. Multi-Monitor Issues

**Problem**: Cursor doesn't reach all screens.

**Solutions**:
- Use `ScreenBounds.from_all_monitors()`
- Test coordinate mapping bounds
- Handle negative coordinates (monitors left of primary)

---

## Future Enhancements

### Planned Features

- **Scroll gesture**: Pinch + vertical movement for scrolling
- **Right-click**: Two-finger pinch or long-hold
- **Drag and drop**: Maintained pinch while moving
- **Hotkey customization**: User-defined keyboard shortcuts
- **Profile system**: Save/load different configurations
- **Depth camera support**: Intel RealSense for 3D gestures

### Experimental Ideas

- **Multiple hand tracking**: Left hand for modifiers (Ctrl, Shift)
- **Facial tracking fallback**: Track face when hands not visible
- **Voice activation**: "Click", "Scroll up" commands
- **Machine learning gestures**: Custom gesture training
- **Accessibility modes**: Optimized for specific disabilities

---

## License

This project is provided as educational material. Use and modify freely.

---

## Contributing

1. Follow the architecture patterns established in this document
2. Write tests for new functionality
3. Document configuration parameters
4. Profile performance impact of changes
5. Test on multiple platforms before submitting

---

*Built with Python, OpenCV, MediaPipe, and determination.*
