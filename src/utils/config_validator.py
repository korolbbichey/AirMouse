"""
Configuration validation for AirMouse.

Validates configuration values to prevent crashes and provide helpful error messages.
"""

from typing import Dict, Any, List, Tuple


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""
    pass


class ConfigValidator:
    """Validates AirMouse configuration."""

    @staticmethod
    def validate(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate configuration.

        Args:
            config: Configuration dictionary

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Camera settings
        if config.get('camera_index', 0) < 0:
            errors.append("camera_index must be >= 0")

        if config.get('camera_width', 640) < 320:
            errors.append("camera_width must be >= 320")

        if config.get('camera_height', 480) < 240:
            errors.append("camera_height must be >= 240")

        if config.get('camera_fps', 30) < 1 or config.get('camera_fps', 30) > 120:
            errors.append("camera_fps must be between 1 and 120")

        # Hand tracking
        detection_conf = config.get('detection_confidence', 0.7)
        if not 0.1 <= detection_conf <= 1.0:
            errors.append("detection_confidence must be between 0.1 and 1.0")

        tracking_conf = config.get('tracking_confidence', 0.5)
        if not 0.1 <= tracking_conf <= 1.0:
            errors.append("tracking_confidence must be between 0.1 and 1.0")

        model_complexity = config.get('model_complexity', 0)
        if model_complexity not in [0, 1]:
            errors.append("model_complexity must be 0 (lite) or 1 (full)")

        tracking_point = config.get('tracking_point', 'index')
        if tracking_point not in ['index', 'palm']:
            errors.append("tracking_point must be 'index' or 'palm'")

        # Gesture detection
        pinch_threshold = config.get('pinch_threshold', 0.05)
        if not 0.005 <= pinch_threshold <= 0.15:
            errors.append("pinch_threshold must be between 0.005 and 0.15")

        dwell_time = config.get('dwell_time', 0.5)
        if not 0.1 <= dwell_time <= 5.0:
            errors.append("dwell_time must be between 0.1 and 5.0 seconds")

        debounce_time = config.get('debounce_time', 0.15)
        if not 0.0 <= debounce_time <= 2.0:
            errors.append("debounce_time must be between 0.0 and 2.0 seconds")

        # Filter type
        filter_type = config.get('filter_type', 'one_euro')
        if filter_type not in ['ema', 'one_euro', 'kalman']:
            errors.append("filter_type must be 'ema', 'one_euro', or 'kalman'")

        # Coordinate mapping
        dead_zone = config.get('dead_zone_radius', 0.05)
        if not 0.0 <= dead_zone <= 0.5:
            errors.append("dead_zone_radius must be between 0.0 and 0.5")

        active_zone = config.get('active_zone_radius', 0.35)
        if not 0.0 <= active_zone <= 1.0:
            errors.append("active_zone_radius must be between 0.0 and 1.0")

        # Dead zone must be smaller than active zone
        if dead_zone >= active_zone:
            errors.append("dead_zone_radius must be < active_zone_radius")

        sensitivity = config.get('sensitivity', 1.5)
        if not 0.1 <= sensitivity <= 10.0:
            errors.append("sensitivity must be between 0.1 and 10.0")

        acceleration = config.get('acceleration', 1.2)
        if not 0.5 <= acceleration <= 3.0:
            errors.append("acceleration must be between 0.5 and 3.0")

        # Advanced settings (if present)
        if 'min_confidence_threshold' in config:
            min_conf = config['min_confidence_threshold']
            if not 0.0 <= min_conf <= 1.0:
                errors.append("min_confidence_threshold must be between 0.0 and 1.0")

        if 'stability_frames' in config:
            stability = config['stability_frames']
            if not 1 <= stability <= 30:
                errors.append("stability_frames must be between 1 and 30")

        return (len(errors) == 0, errors)

    @staticmethod
    def validate_and_raise(config: Dict[str, Any]) -> None:
        """
        Validate configuration and raise exception if invalid.

        Args:
            config: Configuration dictionary

        Raises:
            ConfigValidationError: If configuration is invalid
        """
        is_valid, errors = ConfigValidator.validate(config)

        if not is_valid:
            error_message = "Configuration validation failed:\n" + "\n".join(f"  - {err}" for err in errors)
            raise ConfigValidationError(error_message)

    @staticmethod
    def get_safe_value(config: Dict[str, Any], key: str, default: Any, min_val: Any = None, max_val: Any = None) -> Any:
        """
        Get configuration value with bounds checking.

        Args:
            config: Configuration dictionary
            key: Configuration key
            default: Default value
            min_val: Minimum allowed value
            max_val: Maximum allowed value

        Returns:
            Configuration value, clamped to valid range
        """
        value = config.get(key, default)

        if min_val is not None and value < min_val:
            return min_val
        if max_val is not None and value > max_val:
            return max_val

        return value
