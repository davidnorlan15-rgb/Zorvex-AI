
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton


class AnimatedButton(QPushButton):
    """
    Stable button replacement.

    Uses native Qt button behaviour instead of custom
    hover animations that can cause rendering problems.
    """

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(False)


class AnimationManager:
    """
    Temporarily disables animated transitions.

    Widgets remain visible and are managed by their
    normal Qt layouts.
    """

    @staticmethod
    def fade_in(widget, duration=300):
        if widget is not None:
            widget.show()
