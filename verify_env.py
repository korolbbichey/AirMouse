"""
Quick script to verify Python environment and dependencies.
"""
import sys
import os

print("=" * 60)
print("AirMouse Environment Verification")
print("=" * 60)
print()

# Check Python executable
print(f"Python Executable: {sys.executable}")
print(f"Python Version: {sys.version}")
print()

# Check if in virtual environment
in_venv = hasattr(sys, 'real_prefix') or (
    hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
)
print(f"In Virtual Environment: {in_venv}")
if in_venv:
    print(f"Virtual Env Path: {sys.prefix}")
else:
    print("WARNING: Not running in virtual environment!")
    print("Please activate the virtual environment first:")
    print("  .\\venv\\Scripts\\Activate.ps1  (PowerShell)")
    print("  or use: .\\run.bat")
print()

# Check critical dependencies
print("Checking Dependencies:")
print("-" * 60)

dependencies = [
    "cv2",
    "mediapipe",
    "pyautogui",
    "pynput",
    "numpy",
    "screeninfo",
    "yaml"
]

all_ok = True
for dep in dependencies:
    try:
        if dep == "yaml":
            import yaml
            module = yaml
        elif dep == "cv2":
            import cv2
            module = cv2
        else:
            module = __import__(dep)

        version = getattr(module, '__version__', 'unknown')
        print(f"  ✓ {dep:20} {version}")
    except ImportError as e:
        print(f"  ✗ {dep:20} NOT FOUND")
        all_ok = False

print()
if all_ok and in_venv:
    print("✓ Environment looks good! You can run the application.")
elif all_ok and not in_venv:
    print("⚠ Dependencies found but not in virtual environment.")
    print("  Use .\\run.bat or activate venv manually for best results.")
else:
    print("✗ Some dependencies are missing. Run: .\\setup.bat")
print()
print("=" * 60)
