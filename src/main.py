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
