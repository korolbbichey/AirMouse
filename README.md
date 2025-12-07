# AirMouse - Camera-Based Hand Tracking Mouse

A computer vision-powered virtual mouse that tracks hand movements via webcam and translates them into cursor control.

## Quick Start

### Windows - Easy Method (Recommended)

**Step 1: Run setup (one time only)**
```powershell
.\setup.bat
```

**Step 2: Test the installation (optional but recommended)**
```powershell
# Activate the virtual environment
.\venv\Scripts\Activate.ps1

# Run the test script
python test_airmouse.py
```

**Step 3: Run the application**
```powershell
# Option A: Use the run script (easiest)
.\run.bat

# Option B: Use PowerShell run script
.\run.ps1
```

### Windows - Manual Method

```powershell
# 1. Setup (one time only)
.\setup.bat

# 2. Every time you want to run the app:
# Activate virtual environment first
.\venv\Scripts\Activate.ps1

# Then run the application
python src\main.py

# When done, deactivate
deactivate
```

### Manual Setup (Any Platform)

```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate virtual environment
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Windows (CMD):
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python src/main.py
```

## Usage

### Command Line Options

```bash
# Basic usage
python src/main.py

# With custom config file
python src/main.py -c config.yaml

# Start with calibration
python src/main.py --calibrate

# Disable debug overlay
python src/main.py --no-debug
```

### Controls (When Running)

- **'q' or ESC**: Quit application
- **'p'**: Pause/Resume tracking
- **'c'**: Recalibrate center point
- **'d'**: Toggle debug overlay

### Gestures

**Basic Gestures:**
- **Pinch** (thumb + index finger): Left click
- **Dwell** (hold hand still): Alternative click method
- **Move hand**: Move cursor

**Enhanced Gestures** (available in `main_enhanced.py`):
- **Peace Sign** (index + middle finger extended): Right click
- **Three Fingers** (index + middle + ring extended): Middle click
- **Hold Pinch** (pinch for 0.5s): Drag & drop
- **Move Up/Down** (while showing peace sign): Scroll
- **Full gesture confidence tracking and visual feedback**

## Configuration

### Quick Start Configs

**Default** (Balanced - Updated for less drift):
```powershell
.\run.bat
# Uses: config.yaml - Good balance between stability and responsiveness
```

**Stable** (Maximum stability, no drift - RECOMMENDED FOR FIRST USE):
```powershell
.\run_stable.bat
# Uses: config_stable.yaml - Best for first-time users, prevents drift
```

**Responsive** (Fast and precise):
```powershell
.\run_responsive.bat
# Uses: config_responsive.yaml - Best for experienced users wanting quick response
```

**Enhanced Version** (All new gestures - RECOMMENDED):
```powershell
# Option A: Enhanced with default config
.\run_enhanced.bat

# Option B: Enhanced with stable config (best for beginners)
.\run_enhanced_stable.bat

# Option C: Manual run
.\venv\Scripts\Activate.ps1
python src\main_enhanced.py -c config.yaml
```

### Customization

Edit [config.yaml](config.yaml) or see **[CONFIG_GUIDE.md](CONFIG_GUIDE.md)** for detailed configuration options:

- Camera settings (resolution, FPS)
- Dead zone size (prevent drift)
- Tracking sensitivity
- Gesture thresholds
- Smoothing filters

## Testing Your Installation

Run the test script to verify everything is set up correctly:

```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Run test suite
python test_airmouse.py
```

The test script will check:
- ✓ All dependencies are installed
- ✓ Camera is accessible
- ✓ Hand tracking works
- ✓ Config files are valid

## Troubleshooting

### "Cannot import mediapipe" or Protobuf errors

**This error means you're not using the virtual environment!**

❌ **DON'T** run: `python src\main.py` directly
✅ **DO** use the run scripts: `.\run.bat` or `.\run_stable.bat`

If you must run manually:
```powershell
# ALWAYS activate virtual environment first:
.\venv\Scripts\Activate.ps1

# You should see (venv) in your prompt
# Then run the app:
python src\main.py
```

### Camera not opening

- Check camera permissions
- Try different camera_index in config.yaml (0, 1, 2...)
- Ensure no other application is using the camera

### Cursor drifts when outside green circle

This is normal relative movement behavior. To fix:
- **Quick fix**: Use the stable config: `python src\main.py -c config_stable.yaml`
- Increase `dead_zone_radius` in config.yaml (try 0.10 to 0.15)
- Decrease `sensitivity` (try 0.7 to 1.0)
- Use `tracking_point: "palm"` instead of "index"
- See [CONFIG_GUIDE.md](CONFIG_GUIDE.md) for detailed tuning

### Jittery cursor movement

Adjust in config.yaml:
- Increase `dead_zone_radius` (default now: 0.10)
- Change `filter_type` to "kalman" for more smoothing
- Decrease `sensitivity` (default now: 1.0)

## Project Structure

```
AIRMOUSE_PROJECT/
├── src/
│   ├── main.py                        # Main application (basic)
│   ├── main_enhanced.py               # Enhanced version (all features)
│   ├── capture/                       # Camera capture with auto-reconnect
│   ├── tracking/                      # Hand tracking & enhanced gestures
│   │   ├── gesture_detector.py        # Basic gesture detection
│   │   └── gesture_detector_enhanced.py  # Full gesture suite
│   ├── processing/                    # Smoothing & coordinate mapping
│   ├── output/                        # Cursor control
│   └── utils/                         # Logging, config validation, performance
├── config.yaml                        # Default configuration
├── config_stable.yaml                 # Stable config (no drift)
├── config_responsive.yaml             # Responsive config (fast)
├── config_no_clicks.yaml              # Movement only (no clicks)
├── test_airmouse.py                   # Test suite
├── requirements.txt                   # Python dependencies
└── README.md                          # This file
```

## Enhanced Features

The enhanced version ([main_enhanced.py](src/main_enhanced.py)) includes:

**New Gestures:**
- 👌 Peace Sign → Right click
- 🤙 Three Fingers → Middle click
- 🖱️ Hold Pinch → Drag & drop
- ↕️ Vertical Movement → Scroll up/down

**Improved Reliability:**
- Comprehensive error handling and logging
- Camera auto-reconnection on disconnect
- Config validation on startup
- Persistent calibration (saves center point)
- Performance tracking and metrics

**Better Visual Feedback:**
- Gesture confidence bars
- Flash effects when gestures trigger
- Camera status indicator
- Enhanced debug overlay

## Full Documentation

See [AIRMOUSE_README.md](AIRMOUSE_README.md) for complete technical documentation, architecture details, and implementation guide.

## License

Educational/Open Source Project
