"""
Logging configuration for AirMouse.

Provides structured logging with different levels and file output.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime


def setup_logger(name: str = "airmouse", level: str = "INFO", log_to_file: bool = True) -> logging.Logger:
    """
    Setup and configure logger for AirMouse.

    Args:
        name: Logger name
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_to_file: Whether to log to file in addition to console

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)

    # Set level
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Console handler with color-coded output
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)

    # Detailed format for console
    console_format = logging.Formatter(
        '[%(asctime)s] %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)

    # File handler (optional)
    if log_to_file:
        # Create logs directory
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)

        # Log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"airmouse_{timestamp}.log"

        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)  # Log everything to file

        # More detailed format for file
        file_format = logging.Formatter(
            '[%(asctime)s] %(levelname)-8s | %(name)s.%(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)

        logger.info(f"Logging to file: {log_file}")

    return logger


class PerformanceLogger:
    """Helper class for logging performance metrics."""

    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.metrics = {
            'frames_processed': 0,
            'frames_skipped': 0,
            'gestures_detected': {},
            'errors': 0,
            'hand_lost_count': 0
        }

    def log_frame(self, skipped: bool = False):
        """Log frame processing."""
        if skipped:
            self.metrics['frames_skipped'] += 1
        else:
            self.metrics['frames_processed'] += 1

    def log_gesture(self, gesture_type: str):
        """Log gesture detection."""
        if gesture_type not in self.metrics['gestures_detected']:
            self.metrics['gestures_detected'][gesture_type] = 0
        self.metrics['gestures_detected'][gesture_type] += 1
        self.logger.debug(f"Gesture detected: {gesture_type}")

    def log_error(self, error: Exception, context: str = ""):
        """Log error with context."""
        self.metrics['errors'] += 1
        self.logger.error(f"{context}: {type(error).__name__}: {error}", exc_info=True)

    def log_hand_lost(self):
        """Log hand tracking loss."""
        self.metrics['hand_lost_count'] += 1
        self.logger.debug("Hand tracking lost")

    def get_summary(self) -> dict:
        """Get performance summary."""
        total_frames = self.metrics['frames_processed'] + self.metrics['frames_skipped']
        return {
            'total_frames': total_frames,
            'frames_processed': self.metrics['frames_processed'],
            'frames_skipped': self.metrics['frames_skipped'],
            'skip_rate': self.metrics['frames_skipped'] / max(total_frames, 1),
            'gestures': self.metrics['gestures_detected'],
            'errors': self.metrics['errors'],
            'hand_lost': self.metrics['hand_lost_count']
        }

    def log_summary(self):
        """Log performance summary."""
        summary = self.get_summary()
        self.logger.info("=== Performance Summary ===")
        self.logger.info(f"Total frames: {summary['total_frames']}")
        self.logger.info(f"Processed: {summary['frames_processed']}, Skipped: {summary['frames_skipped']} ({summary['skip_rate']:.1%})")
        self.logger.info(f"Gestures: {summary['gestures']}")
        self.logger.info(f"Errors: {summary['errors']}, Hand lost: {summary['hand_lost']}")
