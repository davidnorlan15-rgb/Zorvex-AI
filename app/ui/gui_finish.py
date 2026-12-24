from PySide6.QtCore import QObject, QEvent, QSettings
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QDialog


class ZorvexGuiFinisher(QObject):
    ACCENTS = {
        "blue": "#287FE0",
        "cyan": "#00A9C7",
        "purple": "#8055E8",
        "green": "#169B72",
        "orange": "#D98232",
        "red": "#D65362",
    }

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.settings = QSettings("NoltrixGroup", "ZorvexAI")
        self.app.installEventFilter(self)

    def eventFilter(self, watched, event):
        if (
            isinstance(watched, QDialog)
            and event.type() == QEvent.Type.Show
        ):
            self.polish_dialog(watched)

        return False

    def palette_data(self):
        theme = str(
            self.settings.value("theme", "Dark")
        ).strip().lower()

        light = theme in ("light", "light mode", "bright")

        accent_name = str(
            self.settings.value("accent", "Blue")
        ).strip().lower()

        accent = self.ACCENTS.get(
            accent_name,
            self.ACCENTS["blue"],
        )

        if light:
            colors = {
                "background": "#F3F6FB",
                "surface": "#FFFFFF",
                "surface2": "#EAF0F8",
                "surface3": "#DFE8F3",
                "text": "#17243A",
                "muted": "#65758D",
                "border": "#D6E0EC",
                "input": "#FFFFFF",
                "selection": accent,
                "accent": accent,
                "accent_hover": accent,
                "scroll": "#C8D7E8",
            }
        else:
            colors = {
                "background": "#0A1020",
                "surface": "#101A2D",
                "surface2": "#172942",
                "surface3": "#203B5B",
                "text": "#EAF2FF",
                "muted": "#8EA4C0",
                "border": "#263D5C",
                "input": "#111F34",
                "selection": accent,
                "accent": accent,
                "accent_hover": accent,
                "scroll": "#345477",
            }

        return colors

    def polish_dialog(self, dialog):
        colors = self.palette_data()

        palette = dialog.palette()
        palette.setColor(
            QPalette.ColorRole.Window,
            QColor(colors["background"]),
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
        palette.setColor(
            QPalette.ColorRole.PlaceholderText,
            QColor(colors["muted"]),
        )

        dialog.setPalette(palette)

        if not hasattr(dialog, "_zorvex_original_stylesheet"):
            dialog._zorvex_original_stylesheet = (
                dialog.styleSheet()
            )

        qss = """
        QDialog {
            background-color: %(background)s;
            color: %(text)s;
            font-family: "Segoe UI";
            font-size: 10pt;
        }

        QLabel {
            color: %(text)s;
        }

        QLineEdit, QTextEdit, QPlainTextEdit,
        QComboBox, QSpinBox {
            background-color: %(input)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 8px;
            padding: 8px 10px;
            selection-background-color: %(selection)s;
        }

        QLineEdit:focus, QTextEdit:focus,
        QPlainTextEdit:focus, QComboBox:focus,
        QSpinBox:focus {
            border: 1px solid %(accent)s;
        }

        QListWidget, QTreeWidget, QTableWidget,
        QTableView {
            background-color: %(surface)s;
            alternate-background-color: %(surface2)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 9px;
            gridline-color: %(border)s;
            outline: none;
        }

        QListWidget::item, QTreeWidget::item {
            padding: 8px;
            border-radius: 6px;
        }

        QListWidget::item:selected,
        QTreeWidget::item:selected {
            background-color: %(accent)s;
            color: white;
        }

        QHeaderView::section {
            background-color: %(surface2)s;
            color: %(text)s;
            border: none;
            border-bottom: 1px solid %(border)s;
            padding: 9px;
            font-weight: 700;
        }

        QPushButton {
            background-color: %(surface2)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 8px;
            padding: 8px 13px;
            min-height: 20px;
            font-weight: 600;
        }

        QPushButton:hover {
            background-color: %(surface3)s;
            border-color: %(accent)s;
        }

        QPushButton:pressed {
            background-color: %(accent)s;
            color: white;
        }

        QPushButton:disabled {
            background-color: %(surface)s;
            color: %(muted)s;
            border-color: %(border)s;
        }

        QTabWidget::pane {
            border: 1px solid %(border)s;
            border-radius: 8px;
            background-color: %(surface)s;
            top: -1px;
        }

        QTabBar::tab {
            background-color: %(surface2)s;
            color: %(muted)s;
            padding: 10px 15px;
            margin-right: 3px;
            border-top-left-radius: 7px;
            border-top-right-radius: 7px;
        }

        QTabBar::tab:selected {
            background-color: %(accent)s;
            color: white;
        }

        QCheckBox, QRadioButton {
            color: %(text)s;
            spacing: 8px;
        }

        QSlider::groove:horizontal {
            height: 5px;
            background: %(border)s;
            border-radius: 2px;
        }

        QSlider::handle:horizontal {
            background: %(accent)s;
            width: 15px;
            margin: -5px 0;
            border-radius: 7px;
        }

        QProgressBar {
            background-color: %(surface2)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            border-radius: 6px;
            min-height: 10px;
            text-align: center;
        }

        QProgressBar::chunk {
            background-color: %(accent)s;
            border-radius: 5px;
        }

        QScrollBar:vertical {
            background-color: %(surface)s;
            width: 8px;
            margin: 2px;
            border-radius: 4px;
        }

        QScrollBar::handle:vertical {
            background-color: %(scroll)s;
            min-height: 25px;
            border-radius: 4px;
        }

        QScrollBar::handle:vertical:hover {
            background-color: %(accent)s;
        }

        QScrollBar:horizontal {
            background-color: %(surface)s;
            height: 8px;
            margin: 2px;
            border-radius: 4px;
        }

        QScrollBar::handle:horizontal {
            background-color: %(scroll)s;
            min-width: 25px;
            border-radius: 4px;
        }

        QScrollBar::add-line, QScrollBar::sub-line {
            width: 0;
            height: 0;
            border: none;
        }

        QToolTip {
            background-color: %(surface)s;
            color: %(text)s;
            border: 1px solid %(border)s;
            padding: 6px;
        }

        QMessageBox {
            background-color: %(background)s;
            color: %(text)s;
        }
        """ % colors

        dialog.setStyleSheet(
            dialog._zorvex_original_stylesheet + "\n" + qss
        )


def install_gui_finish(app):
    finisher = ZorvexGuiFinisher(app)
    app._zorvex_gui_finisher = finisher
    return finisher