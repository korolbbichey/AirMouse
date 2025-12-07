"""
AirMouse Enhanced - Main application with all improvements.

New Features:
- Right-click, middle-click, scroll, drag-and-drop gestures
- Comprehensive error handling and logging
- Config validation
- Camera auto-reconnection
- Frame skipping for performance
- Persistent calibration
- Visual gesture feedback
"""

import cv2
import numpy as np
import argparse
import yaml
import time
import sys
from pathlib import Path
from typing import Optional

# Local imports
from capture.camera import CameraCapture
from tracking.hand_tracker import HandTracker, HandLandmarks
from tracking.gesture_detector_enhanced import EnhancedGestureDetector, GestureType
from processing.smoothing import create_filter, SmoothingFilter
from processing.coordinate_mapper import CoordinateMapper, ZoneConfig, ScreenBounds
from output.cursor_controller import CursorController, ClickType
from utils.performance import FPSCounter
from utils.logger import setup_logger, PerformanceLogger
from utils.config_validator import ConfigValidator, ConfigValidationError


class AirMouseEnhanced:
    def __init__(self, config_path: Optional[str] = None):
        # Setup logging
        self.logger = setup_logger("airmouse", level="INFO", log_to_file=True)
        self.perf_logger = PerformanceLogger(self.logger)

        self.logger.info("=== AirMouse Enhanced Starting ===")

        # Load and validate configuration
        self.config = self._load_config(config_path)
        self.config_path = config_path

        try:
            ConfigValidator.validate_and_raise(self.config)
            self.logger.info("Configuration validated successfully")
        except ConfigValidationError as e:
            self.logger.error(f"Configuration validation failed: {e}")
            sys.exit(1)

        # Initialize camera with reconnection callbacks
        self.camera = CameraCapture(
            camera_index=self.config.get("camera_index", 0),
            width=self.config.get("camera_width", 640),
            height=self.config.get("camera_height", 480),
            fps=self.config.get("camera_fps", 30),
            auto_reconnect=self.config.get("auto_reconnect", True),
            on_disconnect=lambda: self.logger.warning("⚠️ Camera disconnected!"),
            on_reconnect=lambda: self.logger.info("✓ Camera reconnected!")
        )

        # Initialize hand tracker
        self.tracker = HandTracker(
            max_hands=1,
            min_detection_confidence=self.config.get("detection_confidence", 0.7),
            min_tracking_confidence=self.config.get("tracking_confidence", 0.5),
            model_complexity=self.config.get("model_complexity", 0),
            # Phase 2: Visibility filtering parameters
            min_landmark_visibility=self.config.get("min_landmark_visibility", 0.5),
            min_landmark_presence=self.config.get("min_landmark_presence", 0.5),
            enable_visibility_filtering=self.config.get("enable_visibility_filtering", True)
        )

        # Initialize ENHANCED gesture detector with all new features
        self.gesture_detector = EnhancedGestureDetector(
            pinch_threshold=self.config.get("pinch_threshold", 0.03),
            dwell_time=self.config.get("dwell_time", 0.5),
            debounce_time=self.config.get("debounce_time", 0.15),
            drag_hold_time=self.config.get("drag_hold_time", 0.5),
            scroll_threshold=self.config.get("scroll_threshold", 0.03),
            min_confidence=self.config.get("min_confidence", 0.6),
            stability_frames=self.config.get("stability_frames", 3),
            # Phase 1: Per-gesture confidence thresholds
            stability_bypass_confidence=self.config.get("stability_bypass_confidence", 0.7),
            pinch_confidence=self.config.get("pinch_confidence", 0.4),
            peace_sign_confidence=self.config.get("peace_sign_confidence", 0.55),
            three_finger_confidence=self.config.get("three_finger_confidence", 0.5),
            dwell_confidence=self.config.get("dwell_confidence", 0.45),
            # Phase 2: Flexion detection parameters
            extended_flexion_max=self.config.get("extended_flexion_max", 0.3),
            folded_flexion_min=self.config.get("folded_flexion_min", 0.6),
            use_flexion_detection=self.config.get("use_flexion_detection", True),
            z_axis_weight=self.config.get("z_axis_weight", 0.5)
        )

        # Initialize smoothing filter
        self.smoothing_filter = create_filter(
            self.config.get("filter_type", "one_euro"),
            **self.config.get("filter_params", {})
        )

        # Initialize coordinate mapper with persistent calibration
        saved_center = self._load_calibration()
        zone_config = ZoneConfig(
            center=saved_center if saved_center else (0.5, 0.5),
            dead_zone_radius=self.config.get("dead_zone_radius", 0.10),
            active_zone_radius=self.config.get("active_zone_radius", 0.35)
        )

        self.coordinate_mapper = CoordinateMapper(
            zone_config=zone_config,
            sensitivity=self.config.get("sensitivity", 1.0),
            acceleration=self.config.get("acceleration", 1.0)
        )

        # Initialize cursor controller
        self.cursor = CursorController(use_pynput=True)

        # Performance tracking
        self.fps_counter = FPSCounter()
        self.frame_times = []
        self.target_frame_time = 1.0 / self.config.get("target_fps", 30)
        self.enable_frame_skip = self.config.get("enable_frame_skip", False)

        # State
        self.running = False
        self.paused = False
        self.show_debug = self.config.get("show_debug", True)
        self.tracking_point = self.config.get("tracking_point", "index")

        # Visual feedback state
        self.last_gesture_time = 0
        self.last_gesture_type = GestureType.NONE
        self.gesture_feedback_duration = 0.3  # Show feedback for 300ms

        self.logger.info("AirMouse initialized successfully")

    def _load_config(self, config_path: Optional[str]) -> dict:
        """Load configuration from YAML file or use defaults."""
        defaults = {
            "camera_index": 0,
            "camera_width": 640,
            "camera_height": 480,
            "camera_fps": 30,
            "detection_confidence": 0.7,
            "tracking_confidence": 0.6,
            "model_complexity": 0,
            "pinch_threshold": 0.03,
            "dwell_time": 0.8,
            "debounce_time": 0.3,
            "drag_hold_time": 0.5,
            "scroll_threshold": 0.03,
            "min_confidence": 0.6,
            "stability_frames": 3,
            "filter_type": "one_euro",
            "filter_params": {"min_cutoff": 0.5, "beta": 0.005},
            "dead_zone_radius": 0.10,
            "active_zone_radius": 0.35,
            "sensitivity": 1.0,
            "acceleration": 1.0,
            "show_debug": True,
            "tracking_point": "index",
            "auto_reconnect": True,
            "target_fps": 30,
            "enable_frame_skip": False
        }

        if config_path and Path(config_path).exists():
            try:
                with open(config_path, "r") as f:
                    user_config = yaml.safe_load(f) or {}
                    defaults.update(user_config)
                    self.logger.info(f"Loaded config from: {config_path}")
            except Exception as e:
                self.logger.error(f"Error loading config: {e}")

        return defaults

    def _load_calibration(self) -> Optional[tuple]:
        """Load saved calibration from config."""
        try:
            if self.config_path and Path(self.config_path).exists():
                with open(self.config_path, "r") as f:
                    config = yaml.safe_load(f) or {}
                    center_x = config.get("center_x")
                    center_y = config.get("center_y")
                    if center_x is not None and center_y is not None:
                        self.logger.info(f"Loaded calibration: ({center_x:.3f}, {center_y:.3f})")
                        return (center_x, center_y)
        except Exception as e:
            self.logger.warning(f"Could not load calibration: {e}")
        return None

    def _save_calibration(self, center_x: float, center_y: float):
        """Save calibration to config file."""
        if not self.config_path:
            self.logger.warning("No config path - calibration not saved")
            return

        try:
            # Read current config
            config_file = Path(self.config_path)
            if config_file.exists():
                with open(config_file, "r") as f:
                    config = yaml.safe_load(f) or {}
            else:
                config = {}

            # Update calibration
            config["center_x"] = float(center_x)
            config["center_y"] = float(center_y)

            # Write back
            with open(config_file, "w") as f:
                yaml.dump(config, f, default_flow_style=False)

            self.logger.info(f"Calibration saved: ({center_x:.3f}, {center_y:.3f})")
        except Exception as e:
            self.logger.error(f"Error saving calibration: {e}")

    def _get_tracking_point(self, hand: HandLandmarks) -> np.ndarray:
        """Get the point to track based on configuration."""
        if self.tracking_point == "palm":
            return hand.palm_center
        return hand.index_tip

    def _handle_gesture(self, gesture: 'GestureState'):
        """Handle detected gestures with all new gesture types."""
        if gesture.gesture == GestureType.NONE:
            return

        # Log gesture
        self.perf_logger.log_gesture(gesture.gesture.name)

        # Update visual feedback state
        self.last_gesture_time = time.time()
        self.last_gesture_type = gesture.gesture

        # Handle each gesture type
        if gesture.gesture == GestureType.PINCH:
            self.logger.debug(f"Left click (confidence: {gesture.confidence:.2f})")
            self.cursor.click(ClickType.LEFT)

        elif gesture.gesture == GestureType.PEACE_SIGN:
            self.logger.debug(f"Right click (confidence: {gesture.confidence:.2f})")
            self.cursor.click(ClickType.RIGHT)

        elif gesture.gesture == GestureType.THREE_FINGER:
            self.logger.debug(f"Middle click (confidence: {gesture.confidence:.2f})")
            self.cursor.click(ClickType.MIDDLE)

        elif gesture.gesture == GestureType.DRAG_START:
            self.logger.debug("Drag started")
            self.cursor.start_drag()

        elif gesture.gesture == GestureType.DRAG_END:
            self.logger.debug(f"Drag ended (duration: {gesture.duration:.2f}s)")
            self.cursor.end_drag()

        elif gesture.gesture == GestureType.SCROLL_UP:
            amount = gesture.metadata.get('amount', 1)
            self.logger.debug(f"Scroll up ({amount})")
            self.cursor.scroll(amount)

        elif gesture.gesture == GestureType.SCROLL_DOWN:
            amount = gesture.metadata.get('amount', 1)
            self.logger.debug(f"Scroll down ({amount})")
            self.cursor.scroll(-amount)

        elif gesture.gesture == GestureType.DWELL:
            self.logger.debug("Dwell click")
            self.cursor.click(ClickType.LEFT)

    def _draw_enhanced_overlay(
        self,
        frame: np.ndarray,
        hand: Optional[HandLandmarks],
        smoothed_pos: Optional[np.ndarray],
        fps: float,
        gesture_state: Optional['GestureState'] = None
    ) -> np.ndarray:
        """Draw enhanced debug visualization with gesture feedback."""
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
                color = (0, 0, 255) if i in [4, 8, 12] else (255, 0, 0)
                cv2.circle(frame, (px, py), 4, color, -1)

            # Draw connections
            connections = [
                (0, 1), (1, 2), (2, 3), (3, 4),
                (0, 5), (5, 6), (6, 7), (7, 8),
                (0, 9), (9, 10), (10, 11), (11, 12),
                (0, 13), (13, 14), (14, 15), (15, 16),
                (0, 17), (17, 18), (18, 19), (19, 20),
                (5, 9), (9, 13), (13, 17)
            ]
            for start, end in connections:
                p1 = (int(hand.landmarks[start][0] * w), int(hand.landmarks[start][1] * h))
                p2 = (int(hand.landmarks[end][0] * w), int(hand.landmarks[end][1] * h))
                cv2.line(frame, p1, p2, (200, 200, 200), 1)

            # Draw tracking point
            if smoothed_pos is not None:
                px, py = int(smoothed_pos[0] * w), int(smoothed_pos[1] * h)
                cv2.circle(frame, (px, py), 10, (0, 255, 255), 2)

        # Draw FPS and camera status
        camera_status = "✓ CAM OK" if self.camera.is_camera_connected() else "✗ CAM LOST"
        cam_color = (0, 255, 0) if self.camera.is_camera_connected() else (0, 0, 255)

        cv2.putText(frame, f"FPS: {fps:.1f} | {camera_status}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, cam_color, 2)

        # Draw state
        state = "PAUSED" if self.paused else "TRACKING" if hand else "NO HAND"
        color = (0, 255, 255) if self.paused else (0, 255, 0) if hand else (0, 0, 255)
        cv2.putText(frame, state, (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        # Draw gesture feedback with confidence
        if gesture_state and gesture_state.gesture != GestureType.NONE:
            gesture_text = gesture_state.gesture.name.replace("_", " ")
            confidence_bar_width = int(gesture_state.confidence * 200)

            # Gesture name
            cv2.putText(frame, gesture_text, (10, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

            # Confidence bar
            cv2.rectangle(frame, (10, 100), (210, 115), (50, 50, 50), -1)
            cv2.rectangle(frame, (10, 100), (10 + confidence_bar_width, 115), (0, 255, 0), -1)
            cv2.putText(frame, f"{gesture_state.confidence:.0%}", (220, 113),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

        # Draw gesture flash effect
        current_time = time.time()
        if current_time - self.last_gesture_time < self.gesture_feedback_duration:
            # Flash border based on gesture type
            flash_colors = {
                GestureType.PINCH: (0, 255, 0),      # Green for left-click
                GestureType.PEACE_SIGN: (0, 165, 255),  # Orange for right-click
                GestureType.THREE_FINGER: (255, 0, 255),  # Magenta for middle-click
                GestureType.DRAG_START: (255, 255, 0),  # Yellow for drag
                GestureType.SCROLL_UP: (255, 200, 0),  # Light blue
                GestureType.SCROLL_DOWN: (200, 100, 0),  # Dark blue
            }
            color = flash_colors.get(self.last_gesture_type, (255, 255, 255))
            thickness = 5
            cv2.rectangle(frame, (0, 0), (w-1, h-1), color, thickness)

        # Draw instructions
        y_pos = h - 80
        instructions = [
            "👌 Pinch = Left Click | ✌️ Peace = Right Click | 🤙 Three = Middle Click",
            "↕️ Move Up/Down = Scroll | Hold Pinch = Drag | q=Quit p=Pause c=Calibrate"
        ]
        for i, text in enumerate(instructions):
            cv2.putText(frame, text, (10, y_pos + i*25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

        return frame

    def calibrate(self):
        """Run calibration routine to set center point."""
        self.logger.info("Starting calibration")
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
                    self._save_calibration(point[0], point[1])
                    print(f"✓ Center set to: ({point[0]:.3f}, {point[1]:.3f})")
                    break
                elif key == ord('q') or key == 27:
                    break

        cv2.destroyAllWindows()

    def run(self):
        """Main application loop with full error handling."""
        self.logger.info("Starting main loop")
        print("\n=== AirMouse Enhanced ===")
        print("New Gestures:")
        print("  👌 Pinch (quick) = Left Click")
        print("  ✌️  Peace Sign = Right Click")
        print("  🤙 Three Fingers = Middle Click")
        print("  👌 Hold Pinch = Drag & Drop")
        print("  ↕️  Move Hand Up/Down = Scroll")
        print("\nControls:")
        print("  'q' or ESC: Quit")
        print("  'p': Pause/Resume")
        print("  'c': Recalibrate")
        print("  'd': Toggle overlay\n")

        if not self.camera.start():
            self.logger.error("Failed to start camera")
            print("Error: Could not open camera")
            return

        self.running = True
        frames_processed = 0
        frames_skipped = 0

        try:
            while self.running:
                frame_start = time.perf_counter()

                # Capture frame
                frame = self.camera.get_frame()
                if frame is None:
                    self.perf_logger.log_frame(skipped=True)
                    time.sleep(0.01)  # Brief pause if no frame
                    continue

                # Update FPS
                fps = self.fps_counter.update()

                hand: Optional[HandLandmarks] = None
                smoothed_pos: Optional[np.ndarray] = None
                gesture_state = None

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

                        # Detect gestures with FULL hand landmarks
                        gesture_state = self.gesture_detector.update(
                            hand.landmarks,
                            tracking_point
                        )

                        # Handle gestures
                        self._handle_gesture(gesture_state)

                        frames_processed += 1
                    else:
                        # No hand detected - reset filters
                        self.smoothing_filter.reset()
                        self.gesture_detector.reset()
                        self.perf_logger.log_hand_lost()

                # Draw debug overlay
                if self.show_debug:
                    frame = self._draw_enhanced_overlay(frame, hand, smoothed_pos, fps, gesture_state)
                    cv2.imshow("AirMouse Enhanced", frame)

                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:
                    self.logger.info("User requested quit")
                    self.running = False
                elif key == ord('p'):
                    self.paused = not self.paused
                    status = "Paused" if self.paused else "Resumed"
                    self.logger.info(status)
                    print(f"{status}")
                elif key == ord('c'):
                    self.paused = True
                    self.calibrate()
                    self.paused = False
                elif key == ord('d'):
                    self.show_debug = not self.show_debug
                    if not self.show_debug:
                        cv2.destroyAllWindows()

                # Frame skipping logic
                frame_time = time.perf_counter() - frame_start
                if self.enable_frame_skip and frame_time > self.target_frame_time:
                    frames_skipped += 1
                    self.perf_logger.log_frame(skipped=True)

        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
        except Exception as e:
            self.perf_logger.log_error(e, "Main loop error")
            print(f"\nError occurred: {e}")
        finally:
            self.cleanup()
            self.perf_logger.log_summary()

            # Print final stats
            total_frames = frames_processed + frames_skipped
            print(f"\n=== Session Summary ===")
            print(f"Frames: {total_frames} ({frames_skipped} skipped)")
            print(f"Gestures: {self.perf_logger.get_summary()['gestures']}")

    def cleanup(self):
        """Release all resources with error handling."""
        self.logger.info("Cleaning up resources")
        try:
            self.camera.stop()
        except Exception as e:
            self.logger.error(f"Error stopping camera: {e}")

        try:
            self.tracker.close()
        except Exception as e:
            self.logger.error(f"Error closing tracker: {e}")

        try:
            cv2.destroyAllWindows()
        except Exception as e:
            self.logger.error(f"Error destroying windows: {e}")

        self.logger.info("AirMouse stopped")
        print("AirMouse stopped.")


def main():
    parser = argparse.ArgumentParser(description="AirMouse Enhanced - Full-featured hand tracking mouse")
    parser.add_argument("-c", "--config", type=str, help="Path to config file")
    parser.add_argument("--calibrate", action="store_true", help="Run calibration on startup")
    parser.add_argument("--no-debug", action="store_true", help="Disable debug overlay")
    parser.add_argument("--log-level", type=str, default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        help="Logging level")
    args = parser.parse_args()

    try:
        app = AirMouseEnhanced(config_path=args.config)

        if args.no_debug:
            app.show_debug = False

        if args.calibrate:
            app.calibrate()

        app.run()

    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
