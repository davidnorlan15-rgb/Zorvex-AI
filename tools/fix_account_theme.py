from pathlib import Path

path = Path("app/ui/dialogs/account_dialog.py")
source = path.read_text(encoding="utf-8-sig")

if "from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QSettings" not in source:
    source = source.replace(
        "from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve",
        "from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QSettings"
    )

paint_start = source.find("    def paintEvent(self, event):")
paint_end = source.find("\n\nclass AnimatedStack", paint_start)

if paint_start < 0 or paint_end < 0:
    raise RuntimeError("Could not safely locate AnimatedAccountDialog.paintEvent.")

new_paint = '''    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        theme = str(
            QSettings("NoltrixGroup", "ZorvexAI").value("theme", "Dark")
        ).strip().lower()

        light = theme in ("light", "light mode", "bright")
        rect = self.rect()

        gradient = QLinearGradient(0, 0, rect.width(), rect.height())

        if light:
            gradient.setColorAt(0, QColor("#EAF1FA"))
            gradient.setColorAt(0.5, QColor("#F8FAFD"))
            gradient.setColorAt(1, QColor("#E5EDF7"))
            glow_color = QColor(40, 127, 224, 20)
            particle_color = QColor(40, 110, 190, 25)
        else:
            gradient.setColorAt(0, QColor("#080D1A"))
            gradient.setColorAt(0.5, QColor("#11182B"))
            gradient.setColorAt(1, QColor("#090F1D"))
            glow_color = QColor(54, 111, 190, 28)
            particle_color = QColor(120, 175, 235, 35)

        painter.fillRect(rect, gradient)

        glow = QRadialGradient(
            rect.width() * 0.5,
            rect.height() * 0.35,
            rect.width() * 0.8
        )
        glow.setColorAt(0, glow_color)
        glow.setColorAt(1, QColor(0, 0, 0, 0))
        painter.fillRect(rect, glow)

        for px, py, radius, speed, offset in self._particles:
            x = px * rect.width()
            y = (
                py * rect.height() + self._phase * speed * 90
            ) % max(1, rect.height())

            alpha = int(
                18 + 28 * (
                    (math.sin(self._phase * 2 + offset) + 1) / 2
                )
            )

            color = QColor(particle_color)
            color.setAlpha(alpha)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(
                int(x), int(y), int(radius), int(radius)
            )

        painter.end()
'''

source = source[:paint_start] + new_paint + source[paint_end:]

style_start = source.find("    def apply_style(self):")

if style_start < 0:
    raise RuntimeError("Could not locate AccountDialog.apply_style.")

new_style = '''    def apply_style(self):
        theme = str(
            QSettings("NoltrixGroup", "ZorvexAI").value("theme", "Dark")
        ).strip().lower()

        light = theme in ("light", "light mode", "bright")

        if light:
            c = {
                "window": "#F1F5FA",
                "surface": "#FFFFFF",
                "surface2": "#EAF0F7",
                "surface3": "#DFE8F3",
                "text": "#17243A",
                "muted": "#65758D",
                "border": "#D6E0EC",
                "accent": "#287FE0",
                "hover": "#176BC7",
                "input": "#FFFFFF",
                "cover1": "#BBD9F5",
                "cover2": "#8CBDEB",
                "cover3": "#D6E8F8",
            }
        else:
            c = {
                "window": "#0B1424",
                "surface": "#101B2D",
                "surface2": "#172840",
                "surface3": "#203B5B",
                "text": "#EAF2FF",
                "muted": "#A4B5CC",
                "border": "#2A405D",
                "accent": "#55A8FF",
                "hover": "#3695F5",
                "input": "#13243A",
                "cover1": "#163A63",
                "cover2": "#245E91",
                "cover3": "#172B52",
            }

        self.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground, True
        )
        self.setAutoFillBackground(True)

        for page in (
            self.welcome_page,
            self.register_page,
            self.login_page,
            self.profile_page,
        ):
            page.setAttribute(
                Qt.WidgetAttribute.WA_StyledBackground, True
            )
            page.setAutoFillBackground(False)

        self.stack.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground, True
        )
        self.stack.setAutoFillBackground(False)

        self.setStyleSheet("""
            QDialog {
                background-color: %(window)s;
                color: %(text)s;
            }

            QWidget {
                color: %(text)s;
            }

            QWidget#accountPageScroll,
            QStackedWidget,
            QScrollArea,
            QScrollArea QWidget#qt_scrollarea_viewport {
                background: transparent;
                border: none;
            }

            QFrame#accountShell {
                background-color: %(surface)s;
                border: 1px solid %(border)s;
                border-radius: 18px;
            }

            QLabel {
                color: %(text)s;
                background: transparent;
            }

            QLabel#accountBrand {
                color: %(accent)s;
                font-size: 24pt;
                font-weight: 900;
                letter-spacing: 4px;
            }

            QLabel#brandSubtitle,
            QLabel#accountFooter,
            QLabel#welcomeNote,
            QLabel#identitySubtitle {
                color: %(muted)s;
                font-size: 8pt;
            }

            QLabel#modeBadge {
                color: %(accent)s;
                background-color: %(surface2)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 7px 10px;
                font-size: 8pt;
                font-weight: 700;
            }

            QFrame#accountDivider {
                background-color: %(border)s;
                border: none;
            }

            QLabel#accountHeading {
                color: %(text)s;
                font-size: 20pt;
                font-weight: 800;
            }

            QLabel#accountSubtitle {
                color: %(muted)s;
                font-size: 9pt;
            }

            QLabel#welcomeEyebrow,
            QLabel#identityTitle {
                color: %(accent)s;
                font-weight: 800;
                letter-spacing: 1px;
            }

            QLabel#welcomeTitle {
                color: %(text)s;
                font-size: 27pt;
                font-weight: 900;
            }

            QLabel#accountStatus {
                color: %(accent)s;
                font-size: 9pt;
                padding: 3px;
            }

            QLabel#profileValue {
                color: %(text)s;
                padding: 5px;
            }

            QLabel#profileAvatar {
                color: white;
                background-color: %(accent)s;
                border: 2px solid %(accent)s;
                border-radius: 38px;
                font-size: 24pt;
                font-weight: 800;
            }

            QFrame#identityCard {
                background-color: %(surface2)s;
                border: 1px solid %(border)s;
                border-radius: 13px;
            }

            QFrame#profileCover {
                border-radius: 12px;
                border: 1px solid %(border)s;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 %(cover1)s,
                    stop:0.55 %(cover2)s,
                    stop:1 %(cover3)s
                );
            }

            QLabel#sectionHeading {
                color: %(muted)s;
                font-size: 8pt;
                font-weight: 800;
                letter-spacing: 1px;
            }

            QPushButton#avatarChoice {
                background-color: %(surface2)s;
                border: 2px solid %(border)s;
                border-radius: 29px;
                padding: 2px;
            }

            QPushButton#avatarChoice:hover,
            QPushButton#avatarChoice[selected="true"] {
                border: 3px solid %(accent)s;
            }

            QScrollBar:vertical {
                background-color: %(surface2)s;
                width: 9px;
                margin: 3px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical {
                background-color: %(border)s;
                min-height: 35px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical:hover {
                background-color: %(accent)s;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QLineEdit,
            QTextEdit {
                background-color: %(input)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 10px;
                selection-background-color: %(accent)s;
                selection-color: #FFFFFF;
            }

            QLineEdit:focus,
            QTextEdit:focus {
                border: 1px solid %(accent)s;
            }

            QLineEdit::placeholder,
            QTextEdit::placeholder {
                color: %(muted)s;
            }

            QFormLayout QLabel {
                color: %(muted)s;
                font-size: 9pt;
                font-weight: 600;
            }

            QPushButton {
                background-color: %(accent)s;
                color: #FFFFFF;
                border: 1px solid %(accent)s;
                border-radius: 10px;
                padding: 11px;
                font-weight: 700;
            }

            QPushButton:hover {
                background-color: %(hover)s;
            }

            QPushButton#secondaryButton {
                background-color: %(surface2)s;
                color: %(text)s;
                border: 1px solid %(border)s;
            }

            QPushButton#secondaryButton:hover {
                background-color: %(surface3)s;
            }

            QPushButton#continueButton {
                background-color: %(accent)s;
                color: #FFFFFF;
            }
        """ % c)

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(c["window"]))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Base, QColor(c["input"]))
        palette.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Button, QColor(c["surface2"]))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(c["accent"]))
        palette.setColor(
            QPalette.ColorRole.HighlightedText, QColor("#FFFFFF")
        )

        self.setPalette(palette)
        self.update()
'''

source = source[:style_start] + new_style + "\n"

path.write_text(source, encoding="utf-8")
print("Account theme and page backgrounds updated.")