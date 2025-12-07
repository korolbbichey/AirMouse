"""
System cursor manipulation.

Responsibilities:
- Move cursor to absolute positions
- Handle click events (left, right, double)
- Manage drag operations
- Provide scroll functionality
"""

import pyautogui
from pynput.mouse import Button, Controller as MouseController
from typing import Tuple, Optional
from enum import Enum, auto
import time


class ClickType(Enum):
    LEFT = auto()
    RIGHT = auto()
    MIDDLE = auto()
    DOUBLE = auto()


class CursorController:
    def __init__(self, use_pynput: bool = True):
        """
        Args:
            use_pynput: Use pynput (True) or pyautogui (False) for control.
                        pynput is generally faster and more reliable.
        """
        self.use_pynput = use_pynput

        if use_pynput:
            self.mouse = MouseController()

        # Disable pyautogui fail-safe (move to corner to abort)
        # Enable this during development, disable for production
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0  # Remove default pause between actions

        # Drag state
        self.is_dragging = False
        self.drag_button: Optional[Button] = None

    def move_to(self, x: int, y: int):
        """Move cursor to absolute position."""
        if self.use_pynput:
            self.mouse.position = (x, y)
        else:
            pyautogui.moveTo(x, y, _pause=False)

    def get_position(self) -> Tuple[int, int]:
        """Get current cursor position."""
        if self.use_pynput:
            return self.mouse.position
        else:
            return pyautogui.position()

    def click(self, click_type: ClickType = ClickType.LEFT):
        """Perform a click action."""
        if self.use_pynput:
            button_map = {
                ClickType.LEFT: Button.left,
                ClickType.RIGHT: Button.right,
                ClickType.MIDDLE: Button.middle,
                ClickType.DOUBLE: Button.left
            }
            button = button_map[click_type]

            if click_type == ClickType.DOUBLE:
                self.mouse.click(button, 2)
            else:
                self.mouse.click(button)
        else:
            if click_type == ClickType.LEFT:
                pyautogui.click(_pause=False)
            elif click_type == ClickType.RIGHT:
                pyautogui.rightClick(_pause=False)
            elif click_type == ClickType.MIDDLE:
                pyautogui.middleClick(_pause=False)
            elif click_type == ClickType.DOUBLE:
                pyautogui.doubleClick(_pause=False)

    def start_drag(self, button: ClickType = ClickType.LEFT):
        """Begin a drag operation."""
        if self.is_dragging:
            return

        if self.use_pynput:
            btn = Button.left if button == ClickType.LEFT else Button.right
            self.mouse.press(btn)
            self.drag_button = btn
        else:
            pyautogui.mouseDown(_pause=False)

        self.is_dragging = True

    def end_drag(self):
        """End a drag operation."""
        if not self.is_dragging:
            return

        if self.use_pynput:
            if self.drag_button:
                self.mouse.release(self.drag_button)
                self.drag_button = None
        else:
            pyautogui.mouseUp(_pause=False)

        self.is_dragging = False

    def scroll(self, amount: int, horizontal: bool = False):
        """
        Scroll the mouse wheel.

        Args:
            amount: Positive = up/right, Negative = down/left
            horizontal: If True, scroll horizontally
        """
        if self.use_pynput:
            if horizontal:
                self.mouse.scroll(amount, 0)
            else:
                self.mouse.scroll(0, amount)
        else:
            if horizontal:
                pyautogui.hscroll(amount, _pause=False)
            else:
                pyautogui.scroll(amount, _pause=False)
