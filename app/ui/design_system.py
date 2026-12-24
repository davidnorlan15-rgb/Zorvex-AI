
from PySide6.QtCore import QObject, QEvent, QSettings
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QDialog, QMainWindow


class ZorvexDesignSystem(QObject):
    ACCENTS = {
        "blue": ("#3989F5", "#2472D8"),
        "cyan": ("#08AFC5", "#078A9C"),
        "purple": ("#9067F2", "#7650D0"),
        "green": ("#22A77B", "#16845F"),
        "orange": ("#E49A43", "#C77A29"),
        "red": ("#E46B78", "#C94C5C"),
    }

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Show:
            if isinstance(watched, (QDialog, QMainWindow)):
                self.apply(watched)
        return False

    def colors(self):
        settings = QSettings("NoltrixGroup", "ZorvexAI")

        theme = str(settings.value("theme", "Dark")).lower()
        light = theme in ("light", "light mode", "bright")

        accent_name = str(
            settings.value("accent", "Blue")
        ).lower()

        accent, hover = self.ACCENTS.get(
            accent_name, self.ACCENTS["blue"]
        )

        if light:
            colors = {
                "window": "#F4F7FC",
                "surface": "#FFFFFF",
                "surface2": "#EDF2F9",
                "surface3": "#E3EBF5",
                "text": "#19283E",
                "muted": "#718198",
                "border": "#DCE4EF",
                "input": "#FFFFFF",
                "accent_soft": "#E8F0FF",
                "scroll": "#C8D6E8",
            }
        else:
            colors = {
                "window": "#0B1220",
                "surface": "#111C2D",
                "surface2": "#17263B",
                "surface3": "#203650",
                "text": "#EDF3FC",
                "muted": "#91A4BD",
                "border": "#293D56",
                "input": "#0E1A2B",
                "accent_soft": "#1B3150",
                "scroll": "#3B5877",
            }

        colors["accent"] = accent
        colors["accent_hover"] = hover
        return colors, light

    def stylesheet(self, c):
        return """
        * {
            font-family: "Segoe UI";
            font-size: 10pt;
        }

        QMainWindow, QDialog {
            background: %(window)s;
            color: %(text)s;
        }

        QWidget {
            color: %(text)s;
        }

        QLabel {
            background: transparent;
            color: %(text)s;
        }

        QLabel#accountBrand,
        QLabel#brand,
        QLabel#settingsTitle,
        QLabel#pageTitle {
            color: %(accent)s;
            font-weight: 900;
        }

        QLabel#accountBrand,
        QLabel#brand {
            font-size: 25pt;
            letter-spacing: 2px;
        }

        QLabel#accountHeading,
        QLabel#identityTitle,
        QLabel#settingsPageTitle,
        QLabel#detailTitle {
            font-size: 19pt;
            font-weight: 800;
        }

        QLabel#accountSubtitle,
        QLabel#brandSubtitle,
        QLabel#settingsSubtitle,
        QLabel#settingsPageDescription,
        QLabel#muted,
        QLabel#settingsMuted,
        QLabel#settingsCardDescription,
        QLabel#accountFooter,
        QLabel#welcomeNote {
            color: %(muted)s;
        }

        QFrame#accountShell,
        QFrame#identityCard,
        QFrame#detailsFrame,
        QFrame#settingsCard,
        QFrame#composerFrame,
        QFrame#userMessageCard,
        QFrame#assistantMessageCard {
            background: %(surface)s;
            border: 1px solid %(border)s;
            border-radius: 16px;
        }

        QWidget#sidebar,
        QWidget#settingsSidebar,
        QWidget#settingsHeader,
        QWidget#header {
            background: %(surface)s;
        }

        QWidget#header,
        QWidget#settingsHeader {
            border-bottom: 1px solid %(border)s;
        }

        QWidget#composerOuter,
        QWidget#chatArea,
        QWidget#chatContainer,
        QWidget#chatViewport {
            background: %(window)s;
        }

        QWidget#settingsFooter {
            background: %(surface)s;
            border-top: 1px solid %(border)s;
        }

        QPushButton {
            background: %(surface2)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 9px;
            padding: 9px 13px;
            font-weight: 600;
        }

        QPushButton:hover {
            background: %(surface3)s;
            border-color: %(accent)s;
        }

        QPushButton:pressed {
            background: %(accent_soft)s;
        }

        QPushButton:disabled {
            color: %(muted)s;
            background: %(surface2)s;
            border-color: %(border)s;
        }

        QPushButton#newChatButton,
        QPushButton#sendButton,
        QPushButton#continueButton,
        QPushButton#settingsSaveButton,
        QPushButton#generateImageButton {
            background: %(accent)s;
            color: #FFFFFF;
            border: 1px solid %(accent)s;
            border-radius: 10px;
            padding: 10px 16px;
            font-weight: 800;
        }

        QPushButton#newChatButton:hover,
        QPushButton#sendButton:hover,
        QPushButton#continueButton:hover,
        QPushButton#settingsSaveButton:hover {
            background: %(accent_hover)s;
        }

        QPushButton#navButton {
            background: transparent;
            border: 1px solid transparent;
            border-radius: 9px;
            text-align: left;
            padding: 10px 12px;
        }

        QPushButton#navButton:hover {
            background: %(surface2)s;
            border-color: %(border)s;
        }

        QPushButton#navButton:checked {
            background: %(accent_soft)s;
            border-color: %(accent)s;
        }

        QPushButton#historyButton {
            text-align: left;
            background: %(surface2)s;
            border: 1px solid transparent;
        }

        QPushButton#historyButton:hover {
            border-color: %(accent)s;
        }

        QPushButton#secondaryButton {
            background: %(surface2)s;
            border: 1px solid %(border)s;
        }

        QPushButton#messageActionButton,
        QPushButton#messageDeleteButton,
        QPushButton#deleteChatButton {
            background: transparent;
            border: 1px solid transparent;
            color: %(muted)s;
        }

        QPushButton#messageActionButton:hover,
        QPushButton#messageDeleteButton:hover {
            background: %(surface2)s;
            border-color: %(border)s;
        }

        QPushButton#stopButton {
            background: #8F3449;
            color: #FFFFFF;
            border: 1px solid #B94B63;
        }

        QLineEdit,
        QTextEdit,
        QPlainTextEdit,
        QTextBrowser {
            background: %(input)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 10px;
            padding: 10px;
            selection-background-color: %(accent)s;
        }

        QLineEdit:focus,
        QTextEdit:focus,
        QPlainTextEdit:focus {
            border: 1px solid %(accent)s;
        }

        QTextBrowser#messageBody {
            background: transparent;
            border: none;
            padding: 4px;
        }

        QComboBox,
        QSpinBox {
            background: %(surface2)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 8px;
            padding: 8px;
        }

        QComboBox QAbstractItemView {
            background: %(surface)s;
            color: %(text)s;
            selection-background-color: %(accent)s;
            border: 1px solid %(border)s;
        }

        QListWidget,
        QTreeWidget,
        QTableWidget {
            background: %(surface)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 10px;
            alternate-background-color: %(surface2)s;
            outline: none;
        }

        QListWidget::item,
        QTreeWidget::item {
            padding: 8px;
            border-radius: 6px;
        }

        QListWidget::item:selected,
        QTreeWidget::item:selected {
            background: %(accent_soft)s;
            color: %(text)s;
        }

        QTabWidget::pane {
            background: %(surface)s;
            border: 1px solid %(border)s;
            border-radius: 10px;
            top: -1px;
        }

        QTabBar::tab {
            background: %(surface2)s;
            color: %(muted)s;
            padding: 10px 16px;
            margin-right: 4px;
            border: 1px solid %(border)s;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        }

        QTabBar::tab:selected {
            background: %(surface)s;
            color: %(accent)s;
            border-bottom-color: %(accent)s;
        }

        QCheckBox,
        QRadioButton {
            spacing: 8px;
            color: %(text)s;
        }

        QCheckBox::indicator,
        QRadioButton::indicator {
            width: 17px;
            height: 17px;
        }

        QProgressBar {
            background: %(surface2)s;
            border: 1px solid %(border)s;
            border-radius: 6px;
            min-height: 10px;
            text-align: center;
            color: %(text)s;
        }

        QProgressBar::chunk {
            background: %(accent)s;
            border-radius: 5px;
        }

        QSlider::groove:horizontal {
            height: 5px;
            background: %(surface3)s;
            border-radius: 3px;
        }

        QSlider::handle:horizontal {
            background: %(accent)s;
            width: 15px;
            margin: -5px 0;
            border-radius: 7px;
        }

        QScrollBar:vertical {
            background: transparent;
            width: 8px;
            margin: 2px;
        }

        QScrollBar::handle:vertical {
            background: %(scroll)s;
            min-height: 25px;
            border-radius: 4px;
        }

        QScrollBar::handle:vertical:hover {
            background: %(accent)s;
        }

        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical,
        QScrollBar::add-line:horizontal,
        QScrollBar::sub-line:horizontal {
            width: 0;
            height: 0;
        }

        QToolTip {
            background: %(surface)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            padding: 6px;
        }

        QFrame#profileCover {
            background: %(surface2)s;
            border: 1px solid %(border)s;
            border-radius: 14px;
        }

        QPushButton#avatarChoice {
            background: %(surface2)s;
            border: 2px solid %(border)s;
            border-radius: 12px;
            padding: 5px;
        }

        QPushButton#avatarChoice:hover,
        QPushButton#avatarChoice[selected="true"] {
            border: 2px solid %(accent)s;
        }

        QLabel#profileAvatar {
            background: %(accent_soft)s;
            color: %(accent)s;
            border: 2px solid %(accent)s;
            border-radius: 40px;
            font-size: 22pt;
            font-weight: 900;
        }

        QLabel#settingsEyebrow,
        QLabel#settingsSaveStatus,
        QLabel#sectionHeading,
        QLabel#disclaimer,
        QLabel#composerHint,
        QLabel#messageTimestamp {
            color: %(muted)s;
        }

        QLabel#sectionHeading,
        QLabel#settingsEyebrow {
            font-size: 8pt;
            font-weight: 800;
            letter-spacing: 1px;
        }

        QLabel#welcomeTitle {
            color: %(text)s;
            font-size: 28pt;
            font-weight: 900;
        }

        QLabel#welcomeSubtitle {
            color: %(muted)s;
            font-size: 12pt;
        }

        QPushButton#suggestionButton {
            background: %(surface)s;
            border: 1px solid %(border)s;
            border-radius: 12px;
            padding: 14px;
            text-align: left;
        }

        QPushButton#suggestionButton:hover {
            background: %(surface2)s;
            border-color: %(accent)s;
        }
        """ % c

    def apply(self, window):
        colors, light = self.colors()

        if not hasattr(window, "_zorvex_original_stylesheet"):
            window._zorvex_original_stylesheet = window.styleSheet()

        window.setStyleSheet(
            window._zorvex_original_stylesheet
            + "\n"
            + self.stylesheet(colors)
        )

        palette = window.palette()
        palette.setColor(
            QPalette.ColorRole.Window,
            QColor(colors["window"]),
        )
        palette.setColor(
            QPalette.ColorRole.WindowText,
            QColor(colors["text"]),
        )
        palette.setColor(
            QPalette.ColorRole.Base,
            QColor(colors["input"]),
        )
        palette.setColor(
            QPalette.ColorRole.AlternateBase,
            QColor(colors["surface2"]),
        )
        palette.setColor(
            QPalette.ColorRole.Text,
            QColor(colors["text"]),
        )
        palette.setColor(
            QPalette.ColorRole.Button,
            QColor(colors["surface2"]),
        )
        palette.setColor(
            QPalette.ColorRole.ButtonText,
            QColor(colors["text"]),
        )
        palette.setColor(
            QPalette.ColorRole.Highlight,
            QColor(colors["accent"]),
        )
        palette.setColor(
            QPalette.ColorRole.HighlightedText,
            QColor("#FFFFFF"),
        )
        window.setPalette(palette)

        window.setProperty(
            "zorvexTheme",
            "light" if light else "dark",
        )
        window.update()


def install_design_system(app):
    system = ZorvexDesignSystem(app)
    app.installEventFilter(system)
    app._zorvex_design_system = system

    for window in app.topLevelWidgets():
        if isinstance(window, (QDialog, QMainWindow)):
            system.apply(window)

    return system


def refresh_design_system(window):
    app = QApplication.instance()
    if app and hasattr(app, "_zorvex_design_system"):
        app._zorvex_design_system.apply(window)
