"""
Quick test script for AirMouse.

Tests:
1. Dependencies are installed
2. Camera is accessible
3. Hand tracking works
4. Basic functionality
"""

import sys
import io
from pathlib import Path

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Test if all required dependencies are installed."""
    print("=" * 60)
    print("TEST 1: Checking dependencies...")
    print("=" * 60)

    required_modules = [
        ("cv2", "opencv-python"),
        ("mediapipe", "mediapipe"),
        ("pyautogui", "pyautogui"),
        ("pynput", "pynput"),
        ("numpy", "numpy"),
        ("screeninfo", "screeninfo"),
        ("yaml", "PyYAML"),
        ("filterpy", "filterpy"),
    ]

    missing = []
    for module_name, package_name in required_modules:
        try:
            __import__(module_name)
            print(f"  ✓ {package_name}")
        except ImportError:
            print(f"  ✗ {package_name} - NOT INSTALLED")
            missing.append(package_name)

    if missing:
        print(f"\n❌ Missing dependencies: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False

    print("\n✓ All dependencies installed!")
    return True


def test_local_imports():
    """Test if local modules can be imported."""
    print("\n" + "=" * 60)
    print("TEST 2: Checking local modules...")
    print("=" * 60)

    try:
        from capture.camera import CameraCapture
        print("  ✓ capture.camera")

        from tracking.hand_tracker import HandTracker
        print("  ✓ tracking.hand_tracker")

        from tracking.gesture_detector_enhanced import EnhancedGestureDetector
        print("  ✓ tracking.gesture_detector_enhanced")

        from processing.smoothing import create_filter
        print("  ✓ processing.smoothing")

        from processing.coordinate_mapper import CoordinateMapper
        print("  ✓ processing.coordinate_mapper")

        from output.cursor_controller import CursorController
        print("  ✓ output.cursor_controller")

        from utils.logger import setup_logger
        print("  ✓ utils.logger")

        from utils.config_validator import ConfigValidator
        print("  ✓ utils.config_validator")

        print("\n✓ All local modules imported successfully!")
        return True

    except ImportError as e:
        print(f"\n❌ Error importing local module: {e}")
        return False


def test_camera():
    """Test if camera is accessible."""
    print("\n" + "=" * 60)
    print("TEST 3: Checking camera access...")
    print("=" * 60)

    import cv2

    camera_indices = [0, 1, 2]
    for idx in camera_indices:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None:
                print(f"  ✓ Camera found at index {idx}")
                print(f"    Resolution: {frame.shape[1]}x{frame.shape[0]}")
                return True

    print("  ✗ No camera found")
    print("  Tip: Check camera permissions and ensure no other app is using it")
    return False


def test_hand_tracking():
    """Test basic hand tracking functionality."""
    print("\n" + "=" * 60)
    print("TEST 4: Testing hand tracking (10 seconds)...")
    print("=" * 60)
    print("Please show your hand to the camera...")

    import cv2
    from tracking.hand_tracker import HandTracker
    import time

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot open camera")
        return False

    tracker = HandTracker(max_hands=1)
    start_time = time.time()
    hands_detected = 0
    frames_processed = 0

    try:
        while time.time() - start_time < 10:
            ret, frame = cap.read()
            if not ret:
                continue

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            hands = tracker.process(frame_rgb)

            frames_processed += 1
            if hands:
                hands_detected += 1
                # Draw on frame
                for hand in hands:
                    for x, y, z in hand.landmarks:
                        px, py = int(x * frame.shape[1]), int(y * frame.shape[0])
                        cv2.circle(frame, (px, py), 3, (0, 255, 0), -1)

            cv2.putText(frame, f"Hands: {len(hands) if hands else 0}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(frame, "Press 'q' to stop test early", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            cv2.imshow("Hand Tracking Test", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:
        cap.release()
        tracker.close()
        cv2.destroyAllWindows()

    detection_rate = (hands_detected / frames_processed * 100) if frames_processed > 0 else 0

    print(f"\n  Frames processed: {frames_processed}")
    print(f"  Hands detected: {hands_detected} frames ({detection_rate:.1f}%)")

    if hands_detected > 0:
        print("  ✓ Hand tracking is working!")
        return True
    else:
        print("  ⚠ No hands detected - try showing your hand to the camera")
        return False


def test_config_validation():
    """Test configuration validation."""
    print("\n" + "=" * 60)
    print("TEST 5: Validating config files...")
    print("=" * 60)

    import yaml
    from utils.config_validator import ConfigValidator

    configs = [
        "config.yaml",
        "config_stable.yaml",
        "config_responsive.yaml",
        "config_no_clicks.yaml"
    ]

    all_valid = True
    for config_file in configs:
        config_path = Path(__file__).parent / config_file
        if not config_path.exists():
            print(f"  ⚠ {config_file} - NOT FOUND")
            continue

        try:
            with open(config_path, "r") as f:
                config = yaml.safe_load(f)

            is_valid, errors = ConfigValidator.validate(config)
            if is_valid:
                print(f"  ✓ {config_file}")
            else:
                print(f"  ✗ {config_file} - ERRORS:")
                for error in errors:
                    print(f"      {error}")
                all_valid = False
        except Exception as e:
            print(f"  ✗ {config_file} - ERROR: {e}")
            all_valid = False

    if all_valid:
        print("\n✓ All config files valid!")
        return True
    else:
        print("\n❌ Some config files have errors")
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("AIRMOUSE TEST SUITE")
    print("=" * 60)

    results = {
        "Dependencies": test_imports(),
        "Local Modules": False,
        "Camera Access": False,
        "Hand Tracking": False,
        "Config Validation": False,
    }

    # Only proceed with local imports if dependencies are installed
    if results["Dependencies"]:
        results["Local Modules"] = test_local_imports()

    # Only test camera if imports work
    if results["Local Modules"]:
        results["Camera Access"] = test_camera()
        results["Config Validation"] = test_config_validation()

    # Only test hand tracking if camera works
    if results["Camera Access"]:
        results["Hand Tracking"] = test_hand_tracking()

    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status:10} {test_name}")

    all_passed = all(results.values())

    print("\n" + "=" * 60)
    if all_passed:
        print("✓ ALL TESTS PASSED - AirMouse is ready to use!")
        print("\nRun the app with:")
        print("  .\\run.bat              # Default config")
        print("  .\\run_stable.bat       # Stable config (recommended for first use)")
        print("  .\\run_responsive.bat   # Responsive config")
    else:
        print("❌ SOME TESTS FAILED - Fix the issues above before running AirMouse")
        print("\nCommon fixes:")
        print("  1. Install dependencies: .\\setup.bat")
        print("  2. Check camera permissions")
        print("  3. Ensure camera is not used by another app")
    print("=" * 60)

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
