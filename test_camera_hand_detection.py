"""
Quick diagnostic script to test camera and hand detection.
This helps identify why hands aren't being detected.
"""
import cv2
import mediapipe as mp
import sys
import io

# Windows UTF-8 fix
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def test_camera_and_hand_detection():
    print("=" * 60)
    print("CAMERA & HAND DETECTION TEST")
    print("=" * 60)

    # Initialize camera
    print("\n1. Testing camera access...")
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ FAILED: Cannot open camera")
        print("   - Check if another app is using the camera")
        print("   - Check camera permissions")
        return False

    print("✓ Camera opened successfully")

    # Get camera properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    print(f"   Camera: {width}x{height} @ {fps}fps")

    # Initialize MediaPipe with VERY LOW thresholds
    print("\n2. Initializing MediaPipe with LOW detection thresholds...")
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.3,  # VERY LOW - easier to detect
        min_tracking_confidence=0.3,   # VERY LOW
        model_complexity=0
    )

    print("✓ MediaPipe initialized")
    print("   Detection confidence: 0.3 (very low)")
    print("   Tracking confidence: 0.3 (very low)")

    print("\n3. Testing hand detection...")
    print("\n" + "=" * 60)
    print("INSTRUCTIONS:")
    print("=" * 60)
    print("1. Position your hand in front of the camera")
    print("2. Make sure the room is well-lit")
    print("3. Keep your hand flat, palm facing camera")
    print("4. Distance: About 30-50cm from camera")
    print("5. The video window will show if hand is detected")
    print("\nPress 'q' to quit")
    print("=" * 60)

    frame_count = 0
    detection_count = 0
    no_detection_frames = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read frame from camera")
            break

        frame_count += 1

        # Convert to RGB for MediaPipe
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Process with MediaPipe
        results = hands.process(frame_rgb)

        # Draw on frame
        status_frame = frame.copy()

        if results.multi_hand_landmarks:
            detection_count += 1
            no_detection_frames = 0

            # Draw hand landmarks
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    status_frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                    mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2)
                )

            # Status text - GREEN
            cv2.putText(status_frame, "HAND DETECTED!", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)

            # Show landmark visibility info
            for idx, lm in enumerate(hand_landmarks.landmark):
                visibility = getattr(lm, 'visibility', 1.0)
                presence = getattr(lm, 'presence', 1.0)

                if idx in [4, 8, 12, 16, 20]:  # Fingertips
                    finger_names = {4: "Thumb", 8: "Index", 12: "Middle", 16: "Ring", 20: "Pinky"}
                    y_pos = 60 + list([4, 8, 12, 16, 20]).index(idx) * 25
                    text = f"{finger_names[idx]}: vis={visibility:.2f} pres={presence:.2f}"
                    color = (0, 255, 0) if visibility > 0.4 and presence > 0.4 else (0, 0, 255)
                    cv2.putText(status_frame, text, (10, y_pos),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

            # Print detection info every 30 frames
            if frame_count % 30 == 0:
                detection_rate = (detection_count / frame_count) * 100
                print(f"Frame {frame_count}: Hand detected! (Detection rate: {detection_rate:.1f}%)")

        else:
            no_detection_frames += 1

            # Status text - RED
            cv2.putText(status_frame, "NO HAND DETECTED", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)

            # Hints
            hints = [
                "Make sure hand is in frame",
                "Check lighting (brighter is better)",
                "Keep hand flat, palm facing camera",
                "Distance: 30-50cm from camera",
                "Try moving closer or further"
            ]

            for i, hint in enumerate(hints):
                cv2.putText(status_frame, hint, (10, 70 + i * 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)

            # Print warning every 60 frames if no detection
            if no_detection_frames == 60:
                print(f"\n⚠ WARNING: No hand detected for {no_detection_frames} frames")
                print("   Troubleshooting:")
                print("   1. Check if hand is fully in frame")
                print("   2. Improve lighting")
                print("   3. Move hand closer to camera")
                print("   4. Make sure palm is facing camera")
                no_detection_frames = 0  # Reset counter

        # Show frame
        cv2.imshow('Hand Detection Test', status_frame)

        # Check for quit
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == 27:  # q or ESC
            break

    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    hands.close()

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    detection_rate = (detection_count / frame_count * 100) if frame_count > 0 else 0
    print(f"Total frames: {frame_count}")
    print(f"Frames with hand detected: {detection_count}")
    print(f"Detection rate: {detection_rate:.1f}%")

    if detection_rate > 70:
        print("\n✓ GOOD: Hand detection working well!")
        print("  Your camera and lighting are fine.")
        print("  The issue might be with the Phase 2 visibility filtering.")
        print("\n  Try temporarily disabling visibility filtering:")
        print("  In config_gestures.yaml, set:")
        print("    enable_visibility_filtering: false")
    elif detection_rate > 30:
        print("\n⚠ MODERATE: Hand detection intermittent")
        print("  Suggestions:")
        print("  - Improve room lighting")
        print("  - Keep hand more stable")
        print("  - Adjust camera angle")
    else:
        print("\n❌ POOR: Hand detection not working")
        print("  Issues:")
        print("  - Camera might not be capturing hand properly")
        print("  - Very poor lighting")
        print("  - Hand too far or too close")
        print("  - Try a different camera angle")

    return detection_rate > 30

if __name__ == "__main__":
    try:
        test_camera_and_hand_detection()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
