"""
Camera capture module with configurable resolution and FPS.

Responsibilities:
- Initialize webcam connection
- Capture frames in a separate thread (non-blocking)
- Handle camera disconnection gracefully
- Automatic reconnection with exponential backoff
- Provide frame skipping for performance tuning
"""

import cv2
import threading
from typing import Optional, Callable
import numpy as np
import time


class CameraCapture:
    def __init__(
        self,
        camera_index: int = 0,
        width: int = 640,
        height: int = 480,
        fps: int = 30,
        auto_reconnect: bool = True,
        on_disconnect: Optional[Callable] = None,
        on_reconnect: Optional[Callable] = None
    ):
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.fps = fps
        self.auto_reconnect = auto_reconnect
        self.on_disconnect = on_disconnect
        self.on_reconnect = on_reconnect

        self.cap: Optional[cv2.VideoCapture] = None
        self.frame: Optional[np.ndarray] = None
        self.running = False
        self.lock = threading.Lock()
        self.thread: Optional[threading.Thread] = None

        # Reconnection state
        self.is_connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        self.last_frame_time = time.time()
        self.frame_timeout = 5.0  # Seconds without frames before reconnect

    def start(self) -> bool:
        """Initialize camera and start capture thread."""
        if not self._initialize_camera():
            return False

        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

        return True

    def _initialize_camera(self) -> bool:
        """Initialize or reinitialize camera connection."""
        try:
            if self.cap is not None:
                self.cap.release()

            self.cap = cv2.VideoCapture(self.camera_index)

            if not self.cap.isOpened():
                return False

            # Configure camera
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize latency

            self.is_connected = True
            self.reconnect_attempts = 0
            self.last_frame_time = time.time()
            return True

        except Exception as e:
            print(f"Camera initialization failed: {e}")
            return False

    def _attempt_reconnect(self):
        """Attempt to reconnect to camera with exponential backoff."""
        if not self.auto_reconnect:
            return

        if self.reconnect_attempts >= self.max_reconnect_attempts:
            print(f"Max reconnection attempts ({self.max_reconnect_attempts}) reached")
            return

        self.reconnect_attempts += 1
        wait_time = min(2 ** self.reconnect_attempts, 30)  # Cap at 30 seconds

        print(f"Camera reconnection attempt {self.reconnect_attempts}/{self.max_reconnect_attempts} in {wait_time}s...")

        if self.on_disconnect:
            self.on_disconnect()

        time.sleep(wait_time)

        if self._initialize_camera():
            print("Camera reconnected successfully!")
            if self.on_reconnect:
                self.on_reconnect()

    def _capture_loop(self):
        """Continuous capture loop running in background thread with reconnection."""
        consecutive_failures = 0
        max_consecutive_failures = 10

        while self.running:
            try:
                if self.cap is None or not self.cap.isOpened():
                    if self.is_connected:
                        self.is_connected = False
                        print("Camera connection lost")
                    self._attempt_reconnect()
                    continue

                ret, frame = self.cap.read()

                if ret:
                    # Flip horizontally for mirror effect
                    frame = cv2.flip(frame, 1)
                    with self.lock:
                        self.frame = frame
                    self.last_frame_time = time.time()
                    consecutive_failures = 0
                else:
                    consecutive_failures += 1
                    if consecutive_failures >= max_consecutive_failures:
                        print(f"Failed to read {max_consecutive_failures} consecutive frames")
                        self.is_connected = False
                        self._attempt_reconnect()
                        consecutive_failures = 0

                # Check for frame timeout
                if time.time() - self.last_frame_time > self.frame_timeout:
                    print("Frame timeout - camera may be frozen")
                    self.is_connected = False
                    self._attempt_reconnect()

            except Exception as e:
                print(f"Error in capture loop: {e}")
                self.is_connected = False
                time.sleep(1)  # Brief pause before retry

    def get_frame(self) -> Optional[np.ndarray]:
        """Get the most recent frame (non-blocking)."""
        with self.lock:
            return self.frame.copy() if self.frame is not None else None

    def is_camera_connected(self) -> bool:
        """Check if camera is currently connected."""
        return self.is_connected

    def get_connection_status(self) -> dict:
        """Get detailed connection status."""
        return {
            'connected': self.is_connected,
            'reconnect_attempts': self.reconnect_attempts,
            'last_frame_age': time.time() - self.last_frame_time if self.last_frame_time else None
        }

    def stop(self):
        """Stop capture and release camera."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        if self.cap:
            try:
                self.cap.release()
            except Exception as e:
                print(f"Error releasing camera: {e}")
        self.is_connected = False

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.stop()
