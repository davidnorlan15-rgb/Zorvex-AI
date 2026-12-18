
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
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

    # =================================================
    # SIDEBAR RESTRUCTURE
    # =================================================

    def rebuild_sidebar_navigation(self):
        self.sidebar.setFixedWidth(290)

        layout = self.sidebar.layout()
        layout.setContentsMargins(17, 20, 17, 16)
        layout.setSpacing(9)

        # Give conversation history a controlled height.
        self.history_scroll.setMinimumHeight(65)
        self.history_scroll.setMaximumHeight(145)
        self.history_scroll.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self.history_container.setObjectName("historyContainer")
        self.history_container.setAutoFillBackground(False)

        # Find the existing workspace buttons.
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

        buttons = []

        for button in self.sidebar.findChildren(QPushButton):
            if (
                button.objectName() == "navButton"
                and button.text().strip() in workspace_names
            ):
                buttons.append(button)

        if not buttons:
            return

        # Locate the original workspace heading.
        heading = None

        for label in self.sidebar.findChildren(QLabel):
            if label.objectName() == "sectionHeading":
                if label.text().strip() == "WORKSPACE":
                    heading = label
                    break

        if heading is None:
            return

        # Remove the buttons from the original layout.
        for button in buttons:
            layout.removeWidget(button)

        # Build a properly styled navigation container.
        container = QWidget()
        container.setObjectName("workspaceNavigationContainer")
        container.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground,
            True,
        )
        container.setAutoFillBackground(False)

        navigation_layout = QVBoxLayout(container)
        navigation_layout.setContentsMargins(2, 4, 5, 4)
        navigation_layout.setSpacing(5)

        for button in buttons:
            button.setParent(container)
            button.setMinimumHeight(40)
            button.setMaximumHeight(43)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed,
            )
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            navigation_layout.addWidget(button)

        navigation_layout.addStretch()

        # Create a scroll area with a transparent viewport.
        self.workspace_scroll = QScrollArea()
        self.workspace_scroll.setObjectName(
            "workspaceNavigationScroll"
        )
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
            QSizePolicy.Policy.Expanding,
        )

        # Make sure the scroll area itself is inserted after WORKSPACE.
        insert_at = layout.indexOf(heading) + 1
        layout.insertWidget(insert_at, self.workspace_scroll, 1)

        # History should not consume all the available vertical space.
        history_index = layout.indexOf(self.history_scroll)

        if history_index >= 0:
            layout.setStretch(history_index, 0)

        self.workspace_scroll.viewport().setAutoFillBackground(False)

    # =================================================
    # COMPOSER
    # =================================================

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
            self.clear_button,
        ):
            button.setMinimumHeight(38)

    # =================================================
    # THEME
    # =================================================

    def apply_zorvex_theme(self):

        self.setStyleSheet("""
            * {
                font-family: "Segoe UI";
            }

            QMainWindow {
                background-color: #0A1020;
                color: #EAF2FF;
            }

            QWidget {
                color: #EAF2FF;
                font-size: 10pt;
            }

            QWidget#sidebar {
                background-color: #101A2D;
                border-right: 1px solid #263D5C;
            }

            QLabel#brand {
                color: #54A8FF;
                font-size: 26pt;
                font-weight: 900;
                letter-spacing: 2px;
                padding-bottom: 2px;
            }

            QLabel#brandSubtitle {
                color: #8299B8;
                font-size: 8pt;
                letter-spacing: 1px;
            }

            QLabel#sectionHeading {
                color: #7894B8;
                font-size: 8pt;
                font-weight: 800;
                padding-top: 5px;
                padding-bottom: 3px;
            }

            QLabel#sidebarFooter {
                color: #7186A3;
                font-size: 8pt;
                padding-top: 5px;
            }

            QWidget#chatArea,
            QWidget#chatContainer,
            QWidget#chatViewport,
            QWidget#composerOuter {
                background-color: #0A1020;
            }

            QWidget#header {
                background-color: #101A2D;
                border-bottom: 1px solid #263D5C;
            }

            QLabel#headerTitle {
                color: #F4F8FF;
                font-size: 12pt;
                font-weight: 700;
            }

            QLabel#statusLabel {
                color: #59B6FF;
                font-size: 9pt;
                font-weight: 700;
            }

            QScrollArea#historyScroll,
            QScrollArea#workspaceNavigationScroll {
                background-color: transparent;
                border: none;
            }

            QScrollArea#historyScroll QWidget#qt_scrollarea_viewport,
            QScrollArea#workspaceNavigationScroll QWidget#qt_scrollarea_viewport {
                background-color: #101A2D;
                border: none;
            }

            QWidget#historyContainer,
            QWidget#workspaceNavigationContainer {
                background-color: #101A2D;
                border: none;
            }

            QScrollBar:vertical {
                background-color: #101A2D;
                width: 7px;
                margin: 2px;
                border-radius: 3px;
            }

            QScrollBar::handle:vertical {
                background-color: #345477;
                min-height: 25px;
                border-radius: 3px;
            }

            QScrollBar::handle:vertical:hover {
                background-color: #55A8FF;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical,
            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {
                width: 0;
                height: 0;
            }

            QPushButton {
                background-color: #182942;
                color: #DCEAFF;
                border: 1px solid #29415F;
                border-radius: 9px;
                padding: 8px 12px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #203B5B;
                border: 1px solid #4C9CE8;
            }

            QPushButton:pressed {
                background-color: #142238;
            }

            QPushButton:disabled {
                color: #63758D;
                background-color: #131E30;
                border-color: #1D2C42;
            }

            QPushButton#newChatButton,
            QPushButton#sendButton {
                background-color: #287FE0;
                color: #FFFFFF;
                border: 1px solid #4DA5FF;
                border-radius: 10px;
                font-weight: 800;
                padding: 10px 14px;
            }

            QPushButton#newChatButton:hover,
            QPushButton#sendButton:hover {
                background-color: #3695F5;
                border-color: #9BD0FF;
            }

            QPushButton#navButton {
                background-color: transparent;
                color: #C6D8EF;
                border: 1px solid transparent;
                border-radius: 8px;
                text-align: left;
                padding: 8px 10px;
            }

            QPushButton#navButton:hover {
                background-color: #1B304B;
                color: #FFFFFF;
                border: 1px solid #315779;
            }

            QPushButton#historyButton {
                background-color: #172942;
                color: #D9E8F9;
                border: 1px solid #263E5A;
                border-radius: 7px;
                text-align: left;
                padding: 7px 9px;
            }

            QPushButton#historyButton:hover {
                background-color: #213C5B;
                border: 1px solid #4C9CE8;
            }

            QPushButton#deleteChatButton,
            QPushButton#messageDeleteButton {
                background-color: transparent;
                color: #91A7C0;
                border: 1px solid transparent;
                padding: 5px;
            }

            QPushButton#deleteChatButton:hover,
            QPushButton#messageDeleteButton:hover {
                background-color: #542B3B;
                color: #FFFFFF;
                border: 1px solid #A64B65;
            }

            QLineEdit,
            QTextEdit {
                background-color: #111F34;
                color: #EDF5FF;
                border: 1px solid #2B4565;
                border-radius: 9px;
                padding: 10px;
                selection-background-color: #287FE0;
            }

            QLineEdit:focus,
            QTextEdit:focus {
                border: 1px solid #55A8FF;
            }

            QComboBox#modelSelector {
                background-color: #172942;
                color: #EDF5FF;
                border: 1px solid #2B4565;
                border-radius: 8px;
                padding: 8px 10px;
                min-width: 145px;
            }

            QComboBox#modelSelector:hover {
                border: 1px solid #55A8FF;
            }

            QComboBox QAbstractItemView {
                background-color: #172942;
                color: #EDF5FF;
                border: 1px solid #35577A;
                selection-background-color: #287FE0;
                selection-color: #FFFFFF;
            }

            QPushButton#modelRefreshButton,
            QPushButton#clearChatButton,
            QPushButton#voiceButton,
            QPushButton#voiceSettingsButton {
                background-color: #192C45;
                color: #D5E7FC;
                border: 1px solid #2B496A;
            }

            QPushButton#stopButton {
                background-color: #91364A;
                color: white;
                border: 1px solid #C45A70;
            }

            QFrame#composerFrame {
                background-color: #111F34;
                border: 1px solid #2B4565;
                border-radius: 15px;
            }

            QTextEdit#messageInput {
                background-color: transparent;
                color: #F0F6FF;
                border: none;
                padding: 5px;
            }

            QLabel#composerHint,
            QLabel#disclaimer {
                color: #8196B2;
                font-size: 8pt;
            }

            QLabel#welcomeTitle {
                color: #58AFFF;
                font-size: 29pt;
                font-weight: 900;
            }

            QLabel#welcomeSubtitle {
                color: #9CB2CF;
                font-size: 12pt;
            }

            QPushButton#suggestionButton {
                background-color: #111F34;
                color: #DCEAFF;
                border: 1px solid #2B4565;
                border-radius: 11px;
                padding: 12px 14px;
                text-align: left;
            }

            QPushButton#suggestionButton:hover {
                background-color: #1B304B;
                border: 1px solid #55A8FF;
            }

            QFrame#userMessageCard,
            QFrame#assistantMessageCard {
                background-color: #111F34;
                border: 1px solid #2B4565;
                border-radius: 14px;
            }

            QLabel#messageName {
                color: #58AFFF;
                font-weight: 800;
            }

            QTextBrowser#messageBody {
                background-color: transparent;
                color: #EAF2FF;
                border: none;
            }

            QLabel#messageTimestamp {
                color: #8196B2;
                font-size: 8pt;
            }

            QPushButton#messageActionButton {
                background-color: #192C45;
                color: #C5D9F1;
                border: 1px solid #2B4565;
                padding: 5px 9px;
                font-size: 8pt;
            }

            QToolTip {
                background-color: #172942;
                color: white;
                border: 1px solid #55A8FF;
                padding: 6px;
            }
        """)

        # Explicitly prevent native white backgrounds.
        for widget in (
            self.sidebar,
            self.history_scroll,
            self.history_container,
            self.chat_area,
            self.chat_scroll,
            self.chat_container,
            self.composer_outer,
        ):
            widget.setAutoFillBackground(False)

            palette = widget.palette()
            palette.setColor(
                QPalette.ColorRole.Window,
                QColor("#101A2D" if widget is self.sidebar else "#0A1020"),
            )
            palette.setColor(
                QPalette.ColorRole.Base,
                QColor("#101A2D" if widget is self.sidebar else "#0A1020"),
            )
            widget.setPalette(palette)

        self.sidebar.update()
        self.update()

    # =================================================
    # WINDOW POSITION
    # =================================================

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

        width = min(1500, area.width() - 30)
        height = min(900, area.height() - 30)

        self.resize(width, height)

        frame = self.frameGeometry()
        frame.moveCenter(area.center())
        self.move(frame.topLeft())

        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if hasattr(self, "_position_timer"):
            self._position_timer.stop()

        super().closeEvent(event)
