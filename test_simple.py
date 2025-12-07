"""
Simple test to verify mediapipe and camera work.
"""
import cv2
import mediapipe as mp
import sys
import io

# Windows UTF-8 fix
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

print("=" * 60)
print("SIMPLE CAMERA & MEDIAPIPE TEST")
print("=" * 60)

# Test 1: MediaPipe import
print("\n1. Testing MediaPipe import...")
try:
    mp_hands = mp.solutions.hands
    print("   ✓ MediaPipe imported successfully")
except Exception as e:
    print(f"   ❌ Failed to import MediaPipe: {e}")
    sys.exit(1)

# Test 2: Camera access
print("\n2. Testing camera access...")
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("   ❌ Cannot open camera")
    print("   - Check if another app is using it")
    print("   - Check camera permissions")
    sys.exit(1)

width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"   ✓ Camera opened: {width}x{height}")

# Test 3: Read a frame
print("\n3. Testing frame capture...")
ret, frame = cap.read()
if not ret:
    print("   ❌ Failed to read frame from camera")
    cap.release()
    sys.exit(1)
print(f"   ✓ Frame captured successfully: {frame.shape}")

# Test 4: MediaPipe initialization
print("\n4. Initializing MediaPipe Hands...")
try:
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
        model_complexity=0
    )
    print("   ✓ MediaPipe Hands initialized")
except Exception as e:
    print(f"   ❌ Failed to initialize MediaPipe: {e}")
    cap.release()
    sys.exit(1)

# Test 5: Process a frame
print("\n5. Testing hand detection on captured frame...")
try:
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(frame_rgb)

    if results.multi_hand_landmarks:
        num_hands = len(results.multi_hand_landmarks)
        print(f"   ✓ Hand detection works! ({num_hands} hand(s) detected)")
    else:
        print("   ⚠ No hands detected in frame (this is OK if no hand was visible)")
        print("   ℹ MediaPipe is working, but try again with hand in frame")
except Exception as e:
    print(f"   ❌ Error processing frame: {e}")
    hands.close()
    cap.release()
    sys.exit(1)

# Cleanup
hands.close()
cap.release()

print("\n" + "=" * 60)
print("✓ ALL TESTS PASSED!")
print("=" * 60)
print("\nMediaPipe and camera are working correctly.")
print("\nNext steps:")
print("  1. Run: python test_camera_hand_detection.py")
print("     (Opens a window showing live hand detection)")
print("  2. Or run: .\\run_gestures.bat")
print("     (Start the AirMouse with gesture mode)")
print("=" * 60)
