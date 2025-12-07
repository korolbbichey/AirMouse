# AirMouse Configuration Guide

## Quick Fix for Cursor Drift

The cursor drift you're experiencing is normal behavior when your hand moves outside the **dead zone** (green circle). Here's how to fix it:

### Solution 1: Use the Updated Default Config

I've already updated `config.yaml` with better settings:
- **Larger dead zone** (10% instead of 5%) - bigger "neutral" area
- **Lower sensitivity** (1.0 instead of 1.5) - slower, more controlled movement
- **Better smoothing** - reduces jitter

Just restart the application:
```powershell
.\run.bat
```

### Solution 2: Try Pre-configured Profiles

#### For Maximum Stability (Recommended for Testing)
```powershell
python src\main.py -c config_stable.yaml
```
Features:
- Very large dead zone (15%)
- Uses palm tracking (more stable than finger)
- Heavy smoothing with Kalman filter
- Low sensitivity (0.7)
- **Best for**: First-time use, shaky hands, or if drift is annoying

#### For Responsive Control
```powershell
python src\main.py -c config_responsive.yaml
```
Features:
- Moderate dead zone (8%)
- Uses index finger (precise)
- Light smoothing (fast response)
- High sensitivity (2.0)
- **Best for**: Experienced users, presentations

## Understanding the Controls

### The Zones (Visual Guide)

When you run the app, you'll see:

```
   Yellow Circle (Active Zone)
        ↓
    ╭───────╮
    │       │
    │  ╭─╮  │  ← Green Circle (Dead Zone)
    │  │+│  │     + = Center Point
    │  ╰─╯  │
    │       │
    ╰───────╯
```

#### Dead Zone (Green Circle)
- **Inside**: Cursor stays still (no movement)
- **Purpose**: Gives you a "rest" area
- **Adjustable**: Increase `dead_zone_radius` in config

#### Active Zone (Yellow Circle)
- **Between green and yellow**: Cursor moves proportionally
- **Outside yellow**: Cursor moves at maximum speed
- **Purpose**: Provides smooth speed control

### Key Settings Explained

#### Sensitivity
```yaml
sensitivity: 1.0  # Range: 0.5 to 3.0
```
- **Lower (0.5-1.0)**: Slower cursor, easier to control
- **Higher (1.5-3.0)**: Faster cursor, requires precision
- **Recommended**: Start with 1.0

#### Dead Zone Radius
```yaml
dead_zone_radius: 0.10  # Range: 0.03 to 0.20
```
- **Smaller (0.03-0.07)**: Small neutral area, responsive
- **Larger (0.10-0.20)**: Large neutral area, reduces drift
- **Recommended**: 0.10 for beginners, 0.05 for experienced

#### Smoothing Filter Type
```yaml
filter_type: "one_euro"  # Options: "ema", "one_euro", "kalman"
```
- **ema**: Fast, simple, good for stable environments
- **one_euro**: Adaptive, balances smoothing and responsiveness (default)
- **kalman**: Heavy smoothing, predictive, best for jittery input

#### Tracking Point
```yaml
tracking_point: "index"  # Options: "index", "palm"
```
- **index**: More precise, but can be jittery
- **palm**: More stable, but less precise
- **Recommended**: Try "palm" if you experience drift

## Calibration Tips

1. **Run calibration** before each session:
   ```powershell
   python src\main.py --calibrate
   ```

2. **Set your center point**:
   - Hold your hand in a comfortable "neutral" position
   - Press 'c' to set that as the center
   - The cursor should stay still when your hand is here

3. **While using**:
   - Press 'c' to recalibrate if drift starts
   - Press 'p' to pause tracking
   - Press 'd' to toggle the debug overlay

## Fine-Tuning Your Config

If you want to create your own custom configuration:

1. Copy `config.yaml` to `config_custom.yaml`
2. Edit the values:

```yaml
# For less drift:
dead_zone_radius: 0.12  # Increase this
sensitivity: 0.8        # Decrease this
tracking_point: "palm"  # Use palm instead of index

# For smoother movement:
filter_type: "kalman"   # Use Kalman filter
filter_params:
  process_noise: 0.005
  measurement_noise: 0.15

# For better tracking:
tracking_confidence: 0.6  # Increase this
model_complexity: 1       # Use full model (slower but more accurate)
```

3. Run with your config:
   ```powershell
   python src\main.py -c config_custom.yaml
   ```

## Troubleshooting

### Accidental clicks when moving hand (FALSE CLICKS)

**This is a common issue!** The pinch gesture is triggering when your thumb and index finger naturally get close during movement.

**Quick Fix Options:**

1. **Use the updated configs** (already fixed):
   ```powershell
   .\run_stable.bat    # Very strict pinch detection
   ```

2. **Disable clicks entirely** (cursor movement only):
   ```powershell
   .\run_no_clicks.bat    # No gesture clicks at all
   ```

3. **Manually adjust** in config.yaml:
   ```yaml
   pinch_threshold: 0.02   # Lower = must pinch tighter (was 0.05)
   debounce_time: 0.4      # Higher = more delay between clicks
   ```

**Understanding pinch_threshold:**
- `0.01` = Very tight pinch required (almost touching)
- `0.03` = Normal tight pinch (recommended)
- `0.05` = Loose pinch (too sensitive - causes false clicks)
- `0.08+` = Way too sensitive (clicks constantly)

### Cursor still drifts even in dead zone
- Increase `dead_zone_radius` to 0.15 or higher
- Try using `tracking_point: "palm"` instead of "index"
- Use Kalman filter for maximum smoothing

### Cursor moves too slowly
- Increase `sensitivity` (try 1.5 or 2.0)
- Increase `acceleration` (try 1.5)

### Cursor is jittery
- Lower `min_cutoff` in filter_params (try 0.3)
- Switch to `filter_type: "kalman"`
- Increase `tracking_confidence` to 0.7

### Hand detection is lost frequently
- Decrease `detection_confidence` to 0.6
- Improve lighting
- Keep hand closer to camera

## Quick Commands Reference

```powershell
# Use default config (improved)
.\run.bat

# Use stable config (no drift, strict clicks)
.\run_stable.bat

# Use responsive config (fast)
.\run_responsive.bat

# Cursor movement ONLY (no gesture clicks)
.\run_no_clicks.bat

# Start with calibration
python src\main.py --calibrate

# Use custom config
python src\main.py -c config_custom.yaml
```

## During Use

- **'q' or ESC**: Quit
- **'p'**: Pause/Resume tracking
- **'c'**: Recalibrate center point
- **'d'**: Toggle debug overlay
- **Pinch gesture**: Left click
