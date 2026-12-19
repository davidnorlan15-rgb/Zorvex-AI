
from pathlib import Path
import re

FILE = Path("app/ui/dialogs/account_dialog.py")
source = FILE.read_text(encoding="utf-8-sig")

# Add QSettings without disturbing existing imports.
if "QSettings," not in source:
    source = source.replace(
        "    QEasingCurve,\n",
        "    QEasingCurve,\n    QSettings,\n",
        1,
    )

# Replace the animated background painter.
paint = '''    def paintEvent(self, event):
        settings = QSettings("NoltrixGroup", "ZorvexAI")
        theme = str(settings.value("theme", "Dark")).lower()
        light = theme == "light"

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()

        if light:
            background = QLinearGradient(
                0, 0, rect.width(), rect.height()
            )
            background.setColorAt(0.0, QColor("#F4F7FC"))
            background.setColorAt(0.5, QColor("#EAF0FA"))
            background.setColorAt(1.0, QColor("#F8FAFD"))
            painter.fillRect(rect, background)

            glow = QRadialGradient(
                rect.width() * 0.52,
                rect.height() * 0.35,
                rect.width() * 0.8,
            )
            glow.setColorAt(0.0, QColor(65, 130, 220, 18))
            glow.setColorAt(0.5, QColor(65, 130, 220, 7))
            glow.setColorAt(1.0, QColor(255, 255, 255, 0))
            painter.fillRect(rect, glow)
        else:
            background = QLinearGradient(
                0, 0, rect.width(), rect.height()
            )
            background.setColorAt(0.0, QColor("#080C18"))
            background.setColorAt(0.5, QColor("#101A2D"))
            background.setColorAt(1.0, QColor("#090D1B"))
            painter.fillRect(rect, background)

            glow = QRadialGradient(
                rect.width() * 0.52,
                rect.height() * 0.35,
                rect.width() * 0.8,
            )
            glow.setColorAt(0.0, QColor(70, 130, 220, 28))
            glow.setColorAt(0.5, QColor(55, 100, 180, 10))
            glow.setColorAt(1.0, QColor(8, 12, 24, 0))
            painter.fillRect(rect, glow)

        for px, py, radius, speed, offset in self._particles:
            x = px * rect.width()
            y = (
                py * rect.height()
                + self._phase * speed * 90
            ) % max(1, rect.height())

            alpha = int(
                12 + 25 * (
                    (math.sin(self._phase * 2 + offset) + 1) / 2
                )
            )

            painter.setPen(Qt.PenStyle.NoPen)
            particle_color = (
                QColor(50, 110, 190, alpha)
                if light
                else QColor(150, 175, 220, alpha)
            )
            painter.setBrush(particle_color)
            painter.drawEllipse(
                int(x), int(y), int(radius), int(radius)
            )

        painter.end()
'''

source, count = re.subn(
    r"    def paintEvent\\(self, event\\):.*?(?=\\n\\n# ={5,})",
    paint.rstrip(),
    source,
    count=1,
    flags=re.S,
)
if count != 1:
    raise RuntimeError("Could not safely replace account background painter.")

# Replace the complete account stylesheet with a theme-aware stylesheet.
style = '''    def apply_style(self):
        settings = QSettings("NoltrixGroup", "ZorvexAI")
        theme = str(settings.value("theme", "Dark")).lower()
        light = theme == "light"

        if light:
            colors = {
                "shell": "#FFFFFF",
                "border": "#DCE4F0",
                "text": "#17243A",
                "muted": "#687991",
                "heading": "#14243D",
                "field": "#F5F8FC",
                "field_text": "#17243A",
                "field_border": "#D5DFEC",
                "field_focus": "#FFFFFF",
                "card": "#F1F5FB",
                "button": "#2878D0",
                "button_hover": "#1D67B9",
                "secondary": "#EAF0F8",
                "secondary_text": "#263A55",
                "accent": "#2878D0",
                "footer": "#8190A5",
            }
        else:
            colors = {
                "shell": "#101A2D",
                "border": "#29415F",
                "text": "#EAF2FF",
                "muted": "#91A8C4",
                "heading": "#F4F8FF",
                "field": "#172A43",
                "field_text": "#EDF5FF",
                "field_border": "#315779",
                "field_focus": "#1D3552",
                "card": "#16263D",
                "button": "#246DB4",
                "button_hover": "#3286D2",
                "secondary": "#1A2B42",
                "secondary_text": "#DCEAFF",
                "accent": "#58AFFF",
                "footer": "#8196B4",
            }

        self.setStyleSheet(f"""
            QDialog {{
                color: {colors["text"]};
                background: transparent;
                font-family: "Segoe UI";
            }}

            QWidget {{
                color: {colors["text"]};
            }}

            QFrame#accountShell {{
                background-color: {colors["shell"]};
                border: 1px solid {colors["border"]};
                border-radius: 18px;
            }}

            QLabel {{
                color: {colors["text"]};
                background: transparent;
            }}

            QLabel#accountBrand {{
                color: {colors["accent"]};
                font-size: 25pt;
                font-weight: 900;
                letter-spacing: 5px;
            }}

            QLabel#brandSubtitle {{
                color: {colors["muted"]};
                font-size: 7pt;
                font-weight: 700;
                letter-spacing: 3px;
            }}

            QLabel#modeBadge {{
                color: {colors["accent"]};
                background: {colors["secondary"]};
                border: 1px solid {colors["border"]};
                border-radius: 9px;
                padding: 7px 11px;
                font-size: 8pt;
                font-weight: 700;
            }}

            QFrame#accountDivider {{
                background: {colors["border"]};
                border: none;
            }}

            QLabel#accountHeading,
            QLabel#welcomeTitle {{
                color: {colors["heading"]};
                font-size: 22pt;
                font-weight: 800;
            }}

            QLabel#accountSubtitle {{
                color: {colors["muted"]};
                font-size: 10pt;
            }}

            QLabel#welcomeEyebrow,
            QLabel#identityTitle {{
                color: {colors["accent"]};
                font-size: 9pt;
                font-weight: 800;
            }}

            QLabel#welcomeNote,
            QLabel#identitySubtitle,
            QLabel#accountFooter {{
                color: {colors["footer"]};
            }}

            QLabel#accountStatus {{
                color: {colors["accent"]};
                padding: 3px;
            }}

            QLabel#profileValue {{
                color: {colors["text"]};
                padding: 8px;
            }}

            QLabel#profileAvatar {{
                color: white;
                background: {colors["button"]};
                border: 1px solid {colors["accent"]};
                border-radius: 29px;
                font-size: 23pt;
                font-weight: 800;
            }}

            QFrame#identityCard {{
                background: {colors["card"]};
                border: 1px solid {colors["border"]};
                border-radius: 14px;
            }}

            QLineEdit, QTextEdit {{
                background: {colors["field"]};
                color: {colors["field_text"]};
                border: 1px solid {colors["field_border"]};
                border-radius: 9px;
                padding: 11px;
                selection-background-color: {colors["button"]};
                font-size: 10pt;
            }}

            QLineEdit:focus, QTextEdit:focus {{
                background: {colors["field_focus"]};
                border: 1px solid {colors["accent"]};
            }}

            QLineEdit::placeholder, QTextEdit::placeholder {{
                color: {colors["muted"]};
            }}

            QFormLayout QLabel {{
                color: {colors["muted"]};
                font-size: 9pt;
                font-weight: 600;
            }}

            QPushButton {{
                background: {colors["button"]};
                color: white;
                border: 1px solid {colors["button"]};
                border-radius: 9px;
                padding: 12px;
                font-size: 10pt;
                font-weight: 700;
            }}

            QPushButton:hover {{
                background: {colors["button_hover"]};
            }}

            QPushButton#secondaryButton {{
                background: {colors["secondary"]};
                color: {colors["secondary_text"]};
                border: 1px solid {colors["border"]};
            }}

            QPushButton#continueButton {{
                background: {colors["button"]};
                color: white;
            }}

            QScrollArea, QScrollArea QWidget {{
                background: transparent;
                border: none;
            }}

            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
                margin: 2px;
            }}

            QScrollBar::handle:vertical {{
                background: {colors["border"]};
                min-height: 25px;
                border-radius: 4px;
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0;
            }}
        """)

        self.update()
'''

source, count = re.subn(
    r"    def apply_style\\(self\\):.*\\Z",
    style.rstrip() + "\n",
    source,
    count=1,
    flags=re.S,
)
if count != 1:
    raise RuntimeError("Could not safely replace account stylesheet.")

FILE.write_text(source, encoding="utf-8")
print("Account theme replacement applied.")
