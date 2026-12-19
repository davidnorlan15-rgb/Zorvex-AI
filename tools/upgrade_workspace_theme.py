
from pathlib import Path

path = Path("app/ui/dialogs/workspace_hub.py")
source = path.read_text(encoding="utf-8")

start = source.find("    def apply_theme(self):")
end = source.find("    # ---------------- AI CONTROL CENTER ----------------", start)

if start == -1 or end == -1:
    raise SystemExit("Could not locate apply_theme safely. No changes made.")

replacement = '''    def apply_theme(self):
        parent = self.parent()
        settings = (
            parent.settings
            if parent and hasattr(parent, "settings")
            else None
        )

        theme = str(
            settings.value("theme", "Dark") if settings else "Dark"
        ).strip().lower()

        accent_name = str(
            settings.value("accent", "Blue") if settings else "Blue"
        ).strip().lower()

        font_size = int(
            settings.value("font_size", 10) if settings else 10
        )

        accents = {
            "purple": "#8055E8",
            "blue": "#287FE0",
            "cyan": "#00A9C7",
            "green": "#169B72",
            "orange": "#D98232",
            "red": "#D65362",
        }

        accent = accents.get(accent_name, accents["blue"])
        light = theme in ("light", "light mode", "bright")

        if light:
            c = {
                "background": "#F3F6FB",
                "surface": "#FFFFFF",
                "secondary": "#EAF0F8",
                "tertiary": "#DFE8F3",
                "text": "#17243A",
                "muted": "#65758D",
                "border": "#D6E0EC",
                "input": "#FFFFFF",
                "hover": "#E5EDF7",
                "selected": "#DCEAFF",
                "scroll": "#C8D7E8",
            }
        else:
            c = {
                "background": "#0A1020",
                "surface": "#101A2D",
                "secondary": "#172942",
                "tertiary": "#203B5B",
                "text": "#EAF2FF",
                "muted": "#8EA4C0",
                "border": "#263D5C",
                "input": "#111F34",
                "hover": "#203650",
                "selected": "#24466C",
                "scroll": "#345477",
            }

        c["accent"] = accent

        self.setProperty(
            "zorvexTheme",
            "light" if light else "dark"
        )

        self.setStyleSheet("""
            QDialog {
                background-color: %(background)s;
                color: %(text)s;
            }

            QWidget {
                color: %(text)s;
                font-family: "Segoe UI";
                font-size: %(font_size)dpt;
            }

            QTabWidget::pane {
                background: %(background)s;
                border: 1px solid %(border)s;
                border-radius: 12px;
                top: -1px;
            }

            QTabBar::tab {
                background: %(secondary)s;
                color: %(muted)s;
                padding: 12px 17px;
                margin-right: 4px;
                border: 1px solid %(border)s;
                border-bottom: none;
                border-top-left-radius: 9px;
                border-top-right-radius: 9px;
            }

            QTabBar::tab:selected {
                background: %(surface)s;
                color: %(accent)s;
                font-weight: 800;
            }

            QTabBar::tab:hover {
                background: %(hover)s;
            }

            QLabel {
                background: transparent;
                color: %(text)s;
            }

            QLineEdit, QTextEdit, QPlainTextEdit,
            QComboBox, QSpinBox {
                background: %(input)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 9px;
                selection-background-color: %(accent)s;
            }

            QLineEdit:focus, QTextEdit:focus,
            QPlainTextEdit:focus, QComboBox:focus,
            QSpinBox:focus {
                border: 1px solid %(accent)s;
            }

            QComboBox QAbstractItemView {
                background: %(surface)s;
                color: %(text)s;
                selection-background-color: %(accent)s;
                selection-color: white;
                border: 1px solid %(border)s;
            }

            QListWidget {
                background: %(surface)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 10px;
                padding: 7px;
            }

            QListWidget::item {
                padding: 11px;
                border-radius: 7px;
            }

            QListWidget::item:hover {
                background: %(hover)s;
            }

            QListWidget::item:selected {
                background: %(selected)s;
                color: %(text)s;
                border-left: 3px solid %(accent)s;
            }

            QTableWidget {
                background: %(surface)s;
                alternate-background-color: %(secondary)s;
                color: %(text)s;
                gridline-color: %(border)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
            }

            QHeaderView::section {
                background: %(secondary)s;
                color: %(text)s;
                padding: 10px;
                border: none;
                border-bottom: 1px solid %(border)s;
                font-weight: 700;
            }

            QPushButton {
                background: %(secondary)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 9px 14px;
                font-weight: 600;
            }

            QPushButton:hover {
                background: %(tertiary)s;
                border-color: %(accent)s;
            }

            QPushButton:pressed {
                background: %(selected)s;
            }

            QPushButton:disabled {
                color: %(muted)s;
                background: %(surface)s;
            }

            QCheckBox {
                spacing: 9px;
                color: %(text)s;
            }

            QCheckBox::indicator {
                width: 17px;
                height: 17px;
            }

            QCheckBox::indicator:unchecked {
                border: 1px solid %(muted)s;
                border-radius: 4px;
                background: %(input)s;
            }

            QCheckBox::indicator:checked {
                border: 1px solid %(accent)s;
                border-radius: 4px;
                background: %(accent)s;
            }

            QProgressBar {
                background: %(secondary)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 6px;
                text-align: center;
                height: 15px;
            }

            QProgressBar::chunk {
                background: %(accent)s;
                border-radius: 5px;
            }

            QFrame#imagePreview {
                background: %(surface)s;
                border: 1px solid %(border)s;
                border-radius: 12px;
            }

            QScrollArea {
                border: none;
                background: transparent;
            }

            QScrollBar:vertical {
                background: %(background)s;
                width: 8px;
                margin: 2px;
            }

            QScrollBar::handle:vertical {
                background: %(scroll)s;
                border-radius: 4px;
                min-height: 25px;
            }

            QScrollBar::handle:vertical:hover {
                background: %(accent)s;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QToolTip {
                background: %(surface)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                padding: 6px;
            }
        """ % {**c, "font_size": font_size})

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(c["background"]))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Base, QColor(c["input"]))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(c["secondary"]))
        palette.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Button, QColor(c["secondary"]))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(accent))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(c["muted"]))
        self.setPalette(palette)
        self.update()

'''

updated = source[:start] + replacement + source[end:]
path.write_text(updated, encoding="utf-8")
print("Workspace Hub theme upgraded.")
