from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QApplication, QFrame, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget
)

from app.ui.main_window import MainWindow


class ModernMainWindow(MainWindow):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.setWindowTitle("Zorvex AI")
        self.setMinimumSize(1050, 680)

        self.rebuild_sidebar_navigation()
        self.upgrade_composer()
        self.apply_zorvex_theme()

        self._position_timer = QTimer(self)
        self._position_timer.setSingleShot(True)
        self._position_timer.timeout.connect(self.center_window)

    def rebuild_sidebar_navigation(self):
        self.sidebar.setFixedWidth(290)

        layout = self.sidebar.layout()
        layout.setContentsMargins(17, 20, 17, 16)
        layout.setSpacing(9)

        self.history_scroll.setMinimumHeight(65)
        self.history_scroll.setMaximumHeight(145)
        self.history_scroll.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        self.history_container.setObjectName("historyContainer")
        self.history_container.setAutoFillBackground(False)

        workspace_names = {
            "AI Control Center", "Projects", "Memory Center",
            "File Intelligence", "Task Monitor", "Image Studio",
            "Desktop Control", "Settings"
        }

        buttons = [
            button for button in self.sidebar.findChildren(QPushButton)
            if button.objectName() == "navButton"
            and button.text().strip() in workspace_names
        ]

        heading = None
        for label in self.sidebar.findChildren(QLabel):
            if (
                label.objectName() == "sectionHeading"
                and label.text().strip() == "WORKSPACE"
            ):
                heading = label
                break

        if not buttons or heading is None:
            return

        for button in buttons:
            layout.removeWidget(button)

        container = QWidget()
        container.setObjectName("workspaceNavigationContainer")

        navigation_layout = QVBoxLayout(container)
        navigation_layout.setContentsMargins(2, 4, 5, 4)
        navigation_layout.setSpacing(5)

        for button in buttons:
            button.setParent(container)
            button.setMinimumHeight(40)
            button.setMaximumHeight(43)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed
            )
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            navigation_layout.addWidget(button)

        navigation_layout.addStretch()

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
        self.workspace_scroll.setMinimumHeight(240)
        self.workspace_scroll.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        layout.insertWidget(
            layout.indexOf(heading) + 1,
            self.workspace_scroll,
            1
        )

        history_index = layout.indexOf(self.history_scroll)
        if history_index >= 0:
            layout.setStretch(history_index, 0)

    def upgrade_composer(self):
        self.composer_outer.layout().setContentsMargins(
            28, 12, 28, 10
        )
        self.input_frame.setMinimumHeight(125)
        self.message_input.setMinimumHeight(65)
        self.message_input.setMaximumHeight(105)

        for button in (
            self.voice_button,
            self.voice_settings_button,
            self.send_button,
            self.stop_button,
            self.clear_button
        ):
            button.setMinimumHeight(38)

    def apply_saved_settings(self):
        super().apply_saved_settings()
        self.apply_zorvex_theme()

    def apply_zorvex_theme(self):
        theme = str(self.settings.value("theme", "Dark")).strip().lower()
        light = theme in ("light", "light mode", "bright")

        if light:
            c = {
                "window": "#F3F6FB",
                "surface": "#FFFFFF",
                "surface2": "#EAF0F8",
                "surface3": "#DFE8F3",
                "text": "#17243A",
                "muted": "#65758D",
                "border": "#D6E0EC",
                "accent": "#287FE0",
                "accent_hover": "#176BC7",
                "input": "#FFFFFF",
                "selection": "#287FE0",
                "scroll": "#DCE5F0"
            }
        else:
            c = {
                "window": "#0A1020",
                "surface": "#101A2D",
                "surface2": "#172942",
                "surface3": "#203B5B",
                "text": "#EAF2FF",
                "muted": "#8EA4C0",
                "border": "#263D5C",
                "accent": "#287FE0",
                "accent_hover": "#3695F5",
                "input": "#111F34",
                "selection": "#287FE0",
                "scroll": "#345477"
            }

        self.setProperty("zorvexTheme", "light" if light else "dark")

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(c["window"]))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Base, QColor(c["input"]))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(c["surface2"]))
        palette.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Button, QColor(c["surface2"]))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(c["selection"]))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(c["surface"]))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(c["muted"]))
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
                font-size: 26pt;
                font-weight: 900;
                letter-spacing: 2px;
            }

            QLabel#brandSubtitle, QLabel#sectionHeading,
            QLabel#sidebarFooter, QLabel#composerHint,
            QLabel#disclaimer, QLabel#messageTimestamp {
                color: %(muted)s;
            }

            QLabel#sectionHeading {
                font-size: 8pt;
                font-weight: 800;
                padding-top: 5px;
                padding-bottom: 3px;
            }

            QWidget#chatArea, QWidget#chatContainer,
            QWidget#chatViewport, QWidget#composerOuter {
                background-color: %(window)s;
            }

            QWidget#header {
                background-color: %(surface)s;
                border-bottom: 1px solid %(border)s;
            }

            QLabel#headerTitle {
                color: %(text)s;
                font-size: 12pt;
                font-weight: 700;
            }

            QLabel#statusLabel, QLabel#messageName {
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
                background-color: %(surface)s;
                width: 7px;
                margin: 2px;
                border-radius: 3px;
            }

            QScrollBar::handle:vertical {
                background-color: %(scroll)s;
                min-height: 25px;
                border-radius: 3px;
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

            QPushButton:disabled {
                color: %(muted)s;
                background-color: %(surface)s;
            }

            QPushButton#newChatButton,
            QPushButton#sendButton {
                background-color: %(accent)s;
                color: #FFFFFF;
                border: 1px solid %(accent)s;
                border-radius: 10px;
                font-weight: 800;
                padding: 10px 14px;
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
                padding: 8px 10px;
            }

            QPushButton#navButton:hover {
                background-color: %(surface2)s;
                border-color: %(border)s;
            }

            QPushButton#historyButton {
                background-color: %(surface2)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                text-align: left;
                padding: 7px 9px;
            }

            QPushButton#deleteChatButton,
            QPushButton#messageDeleteButton {
                background: transparent;
                color: %(muted)s;
                border: 1px solid transparent;
            }

            QLineEdit, QTextEdit, QPlainTextEdit {
                background-color: %(input)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 10px;
                selection-background-color: %(selection)s;
            }

            QLineEdit:focus, QTextEdit:focus,
            QPlainTextEdit:focus {
                border: 1px solid %(accent)s;
            }

            QComboBox {
                background-color: %(surface2)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 8px;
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
                border-radius: 15px;
            }

            QTextEdit#messageInput {
                background: transparent;
                color: %(text)s;
                border: none;
                padding: 5px;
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
                border-radius: 11px;
                padding: 12px 14px;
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
        """ % c)

        for widget in (
            self.sidebar, self.history_scroll, self.history_container,
            self.chat_area, self.chat_scroll, self.chat_container,
            self.composer_outer
        ):
            widget.setAutoFillBackground(False)

        for widget in self.findChildren(QWidget):
            p = widget.palette()
            p.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
            p.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
            p.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
            p.setColor(QPalette.ColorRole.PlaceholderText, QColor(c["muted"]))
            widget.setPalette(p)

        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self._position_timer.start(100)

    def center_window(self):
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return

        area = screen.availableGeometry()

        if area.width() < 1080 or area.height() < 700:
            self.showMaximized()
            return

        self.resize(
            min(1500, area.width() - 30),
            min(900, area.height() - 30)
        )

        frame = self.frameGeometry()
        frame.moveCenter(area.center())
        self.move(frame.topLeft())
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if hasattr(self, "_position_timer"):
            self._position_timer.stop()
        super().closeEvent(event)
