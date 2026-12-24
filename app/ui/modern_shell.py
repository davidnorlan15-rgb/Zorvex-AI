
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.ui.main_window import MainWindow


class ModernMainWindow(MainWindow):
    ACCENTS = {
        "blue": ("#287FE0", "#176BC7"),
        "cyan": ("#00A9C7", "#008AA5"),
        "purple": ("#8055E8", "#6940CC"),
        "green": ("#169B72", "#117A5A"),
        "orange": ("#D98232", "#B96820"),
        "red": ("#D65362", "#B83E4D"),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.setWindowTitle("Zorvex AI")
        self.setMinimumSize(1050, 680)

        # Keep the standard Windows title bar and its system controls.
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, False)

        self.rebuild_sidebar_navigation()
        self.upgrade_composer()
        self.apply_zorvex_theme()

        self._position_timer = QTimer(self)
        self._position_timer.setSingleShot(True)
        self._position_timer.timeout.connect(self.center_window)

    def rebuild_sidebar_navigation(self):
        if not hasattr(self, "sidebar"):
            return

        self.sidebar.setMinimumWidth(245)
        self.sidebar.setMaximumWidth(285)
        self.sidebar.setFixedWidth(265)

        layout = self.sidebar.layout()
        if layout is None:
            return

        layout.setContentsMargins(17, 19, 17, 16)
        layout.setSpacing(9)

        if hasattr(self, "history_scroll"):
            self.history_scroll.setMinimumHeight(70)
            self.history_scroll.setMaximumHeight(170)
            self.history_scroll.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed,
            )

        if hasattr(self, "history_container"):
            self.history_container.setObjectName("historyContainer")

        workspace_names = {
            "AI Control Center",
            "Projects",
            "Memory Center",
            "File Intelligence",
            "Task Monitor",
            "Image Studio",
            "Desktop Control",
            "Settings",
        }

        buttons = [
            button
            for button in self.sidebar.findChildren(QPushButton)
            if button.objectName() == "navButton"
            and button.text().strip() in workspace_names
        ]

        heading = next(
            (
                label
                for label in self.sidebar.findChildren(QLabel)
                if label.objectName() == "sectionHeading"
                and label.text().strip() == "WORKSPACE"
            ),
            None,
        )

        if not buttons or heading is None:
            return

        for button in buttons:
            layout.removeWidget(button)

        container = QWidget()
        container.setObjectName("workspaceNavigationContainer")

        nav_layout = QVBoxLayout(container)
        nav_layout.setContentsMargins(2, 5, 2, 5)
        nav_layout.setSpacing(6)

        for button in buttons:
            button.setParent(container)
            button.setMinimumHeight(43)
            button.setMaximumHeight(46)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed,
            )
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            nav_layout.addWidget(button)

        nav_layout.addStretch()

        self.workspace_scroll = QScrollArea()
        self.workspace_scroll.setObjectName("workspaceNavigationScroll")
        self.workspace_scroll.setWidgetResizable(True)
        self.workspace_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.workspace_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.workspace_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.workspace_scroll.setWidget(container)
        self.workspace_scroll.setMinimumHeight(230)
        self.workspace_scroll.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        layout.insertWidget(
            layout.indexOf(heading) + 1,
            self.workspace_scroll,
            1,
        )

    def upgrade_composer(self):
        if hasattr(self, "composer_outer"):
            composer_layout = self.composer_outer.layout()
            if composer_layout:
                composer_layout.setContentsMargins(25, 12, 25, 15)
                composer_layout.setSpacing(9)

        if hasattr(self, "input_frame"):
            self.input_frame.setMinimumHeight(118)

        if hasattr(self, "message_input"):
            self.message_input.setMinimumHeight(62)
            self.message_input.setMaximumHeight(115)

        for name in (
            "voice_button",
            "voice_settings_button",
            "send_button",
            "stop_button",
            "clear_button",
        ):
            button = getattr(self, name, None)
            if button:
                button.setMinimumHeight(40)
                button.setCursor(Qt.CursorShape.PointingHandCursor)

    def apply_saved_settings(self):
        super().apply_saved_settings()
        self.apply_zorvex_theme()

    def apply_zorvex_theme(self):
        theme = str(
            self.settings.value("theme", "Dark")
        ).strip().lower()

        light = theme in ("light", "light mode", "bright")

        accent_name = str(
            self.settings.value("accent", "Blue")
        ).strip().lower()

        accent, accent_hover = self.ACCENTS.get(
            accent_name,
            self.ACCENTS["blue"],
        )

        if light:
            colors = {
                "window": "#F4F7FC",
                "surface": "#FFFFFF",
                "surface2": "#EDF2F9",
                "surface3": "#E2EAF5",
                "text": "#17243A",
                "muted": "#687A93",
                "border": "#D9E2EE",
                "input": "#FFFFFF",
                "scroll": "#C9D7E8",
            }
        else:
            colors = {
                "window": "#0B1220",
                "surface": "#111C2E",
                "surface2": "#17263B",
                "surface3": "#203650",
                "text": "#EDF3FC",
                "muted": "#93A6BF",
                "border": "#263B55",
                "input": "#101D30",
                "scroll": "#385575",
            }

        colors.update({
            "accent": accent,
            "accent_hover": accent_hover,
            "selection": accent,
        })

        self.setProperty(
            "zorvexTheme",
            "light" if light else "dark",
        )

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(colors["window"]))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(colors["text"]))
        palette.setColor(QPalette.ColorRole.Base, QColor(colors["input"]))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(colors["surface2"]))
        palette.setColor(QPalette.ColorRole.Text, QColor(colors["text"]))
        palette.setColor(QPalette.ColorRole.Button, QColor(colors["surface2"]))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(colors["text"]))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(accent))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(colors["surface"]))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(colors["text"]))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(colors["muted"]))
        self.setPalette(palette)

        self.setStyleSheet("""
            * {
                font-family: "Segoe UI";
                font-size: 10pt;
            }

            QMainWindow, QWidget {
                background-color: %(window)s;
                color: %(text)s;
            }

            QWidget#sidebar {
                background-color: %(surface)s;
                border-right: 1px solid %(border)s;
            }

            QLabel#brand {
                color: %(accent)s;
                font-size: 25pt;
                font-weight: 900;
                letter-spacing: 2px;
            }

            QLabel#brandSubtitle,
            QLabel#sectionHeading,
            QLabel#sidebarFooter,
            QLabel#composerHint,
            QLabel#disclaimer,
            QLabel#messageTimestamp {
                color: %(muted)s;
            }

            QLabel#sectionHeading {
                font-size: 8pt;
                font-weight: 800;
                padding: 7px 3px 4px 3px;
            }

            QWidget#chatArea,
            QWidget#chatContainer,
            QWidget#chatViewport,
            QWidget#composerOuter {
                background-color: %(window)s;
            }

            QWidget#header {
                background-color: %(surface)s;
                border-bottom: 1px solid %(border)s;
            }

            QLabel#headerTitle {
                color: %(text)s;
                font-size: 13pt;
                font-weight: 750;
            }

            QLabel#statusLabel,
            QLabel#messageName {
                color: %(accent)s;
                font-weight: 700;
            }

            QScrollArea#historyScroll,
            QScrollArea#workspaceNavigationScroll {
                background: transparent;
                border: none;
            }

            QScrollArea QWidget#qt_scrollarea_viewport,
            QWidget#historyContainer,
            QWidget#workspaceNavigationContainer {
                background-color: %(surface)s;
                border: none;
            }

            QScrollBar:vertical {
                background-color: transparent;
                width: 8px;
                margin: 3px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical {
                background-color: %(scroll)s;
                min-height: 28px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical:hover {
                background-color: %(accent)s;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical,
            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {
                width: 0;
                height: 0;
            }

            QPushButton {
                background-color: %(surface2)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 8px 12px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: %(surface3)s;
                border-color: %(accent)s;
            }

            QPushButton:pressed {
                background-color: %(surface)s;
            }

            QPushButton:disabled {
                color: %(muted)s;
                background-color: %(surface)s;
                border-color: %(border)s;
            }

            QPushButton#newChatButton,
            QPushButton#sendButton {
                background-color: %(accent)s;
                color: #FFFFFF;
                border: 1px solid %(accent)s;
                border-radius: 10px;
                font-weight: 800;
                padding: 10px 15px;
            }

            QPushButton#newChatButton:hover,
            QPushButton#sendButton:hover {
                background-color: %(accent_hover)s;
            }

            QPushButton#navButton {
                background-color: transparent;
                color: %(text)s;
                border: 1px solid transparent;
                text-align: left;
                padding: 9px 11px;
                border-radius: 9px;
            }

            QPushButton#navButton:hover {
                background-color: %(surface2)s;
                border-color: %(border)s;
            }

            QPushButton#navButton:checked {
                background-color: %(surface3)s;
                border: 1px solid %(accent)s;
                color: %(text)s;
            }

            QPushButton#historyButton {
                background-color: %(surface2)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                text-align: left;
                padding: 8px 10px;
            }

            QPushButton#deleteChatButton,
            QPushButton#messageDeleteButton {
                background: transparent;
                color: %(muted)s;
                border: 1px solid transparent;
            }

            QLineEdit,
            QTextEdit,
            QPlainTextEdit {
                background-color: %(input)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 10px;
                padding: 10px;
                selection-background-color: %(selection)s;
            }

            QLineEdit:focus,
            QTextEdit:focus,
            QPlainTextEdit:focus {
                border: 1px solid %(accent)s;
            }

            QComboBox {
                background-color: %(surface2)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 8px 10px;
            }

            QComboBox QAbstractItemView {
                background-color: %(surface)s;
                color: %(text)s;
                selection-background-color: %(accent)s;
                selection-color: #FFFFFF;
                border: 1px solid %(border)s;
            }

            QFrame#composerFrame {
                background-color: %(surface)s;
                border: 1px solid %(border)s;
                border-radius: 16px;
            }

            QTextEdit#messageInput {
                background: transparent;
                color: %(text)s;
                border: none;
                padding: 6px;
            }

            QLabel#welcomeTitle {
                color: %(accent)s;
                font-size: 29pt;
                font-weight: 900;
            }

            QLabel#welcomeSubtitle {
                color: %(muted)s;
                font-size: 12pt;
            }

            QPushButton#suggestionButton {
                background-color: %(surface)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 12px;
                padding: 13px 15px;
                text-align: left;
            }

            QFrame#userMessageCard,
            QFrame#assistantMessageCard {
                background-color: %(surface)s;
                border: 1px solid %(border)s;
                border-radius: 14px;
            }

            QTextBrowser#messageBody {
                background: transparent;
                color: %(text)s;
                border: none;
            }

            QPushButton#stopButton {
                background-color: #91364A;
                color: #FFFFFF;
                border: 1px solid #C45A70;
            }

            QToolTip {
                background-color: %(surface)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                padding: 6px;
            }
        """ % colors)

        for widget in (
            getattr(self, "sidebar", None),
            getattr(self, "history_scroll", None),
            getattr(self, "history_container", None),
            getattr(self, "chat_area", None),
            getattr(self, "chat_scroll", None),
            getattr(self, "chat_container", None),
            getattr(self, "composer_outer", None),
        ):
            if widget:
                widget.setAutoFillBackground(False)

        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self._position_timer.start(100)

    def center_window(self):
        # Do not disturb the maximized state or native title bar.
        if self.isMaximized():
            return

        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return

        area = screen.availableGeometry()
        width = min(1500, area.width() - 30)
        height = min(900, area.height() - 30)

        self.resize(max(1050, width), max(680, height))

        frame = self.frameGeometry()
        frame.moveCenter(area.center())
        self.move(frame.topLeft())

    def closeEvent(self, event):
        if hasattr(self, "_position_timer"):
            self._position_timer.stop()
        super().closeEvent(event)
