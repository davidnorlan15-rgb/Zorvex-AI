

import math
import random

from PySide6.QtCore import (
    Qt,
    QTimer,
    QPropertyAnimation,
    QEasingCurve,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QLinearGradient,
    QRadialGradient,
    QPen,
)
from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QTextEdit,
    QMessageBox,
    QFrame,
    QGraphicsOpacityEffect,
)

from app.core.accounts.account_store import AccountStore


# =========================================================
# ANIMATED BACKGROUND
# =========================================================

class AnimatedAccountDialog(QDialog):
    """Dialog background with subtle animated ambient particles."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self._phase = 0.0

        random.seed(42)
        self._particles = [
            (
                random.random(),
                random.random(),
                random.uniform(1.0, 2.8),
                random.uniform(0.12, 0.42),
                random.uniform(0, math.tau),
            )
            for _ in range(65)
        ]

        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self.animate_background)
        self.animation_timer.start(45)

    def animate_background(self):
        self._phase += 0.012
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()

        background = QLinearGradient(
            0, 0, rect.width(), rect.height()
        )
        background.setColorAt(0.0, QColor("#080c18"))
        background.setColorAt(0.5, QColor("#101329"))
        background.setColorAt(1.0, QColor("#090d1b"))

        painter.fillRect(rect, background)

        # Ambient violet lighting.
        glow = QRadialGradient(
            rect.width() * 0.52,
            rect.height() * 0.35,
            rect.width() * 0.8,
        )
        glow.setColorAt(0.0, QColor(111, 72, 210, 38))
        glow.setColorAt(0.5, QColor(83, 54, 165, 13))
        glow.setColorAt(1.0, QColor(8, 12, 24, 0))

        painter.fillRect(rect, glow)

        # Moving particles.
        for px, py, radius, speed, offset in self._particles:
            x = px * rect.width()
            y = (
                py * rect.height()
                + self._phase * speed * 90
            ) % max(1, rect.height())

            alpha = int(
                35 + 65 * (
                    (math.sin(self._phase * 2 + offset) + 1) / 2
                )
            )

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(177, 151, 255, alpha))
            painter.drawEllipse(
                int(x),
                int(y),
                int(radius),
                int(radius),
            )

        painter.end()


# =========================================================
# ANIMATED STACK
# =========================================================

class AnimatedStack(QStackedWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.opacity_effect.setOpacity(1.0)
        self.setGraphicsEffect(self.opacity_effect)

        self._animation = None
        self._target_page = None

    def show_page(self, page):
        if self.currentWidget() is page:
            return

        if self._animation:
            self._animation.stop()

        self._target_page = page

        animation = QPropertyAnimation(
            self.opacity_effect,
            b"opacity",
            self,
        )
        animation.setDuration(130)
        animation.setStartValue(
            self.opacity_effect.opacity()
        )
        animation.setEndValue(0.18)
        animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )
        animation.finished.connect(
            self._finish_page_transition
        )

        self._animation = animation
        animation.start()

    def _finish_page_transition(self):
        if self._target_page is not None:
            self.setCurrentWidget(self._target_page)

        animation = QPropertyAnimation(
            self.opacity_effect,
            b"opacity",
            self,
        )
        animation.setDuration(230)
        animation.setStartValue(0.18)
        animation.setEndValue(1.0)
        animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._animation = animation
        animation.start()


# =========================================================
# BUTTON
# =========================================================

class AnimatedButton(QPushButton):

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(46)


# =========================================================
# ACCOUNT DIALOG
# =========================================================

class AccountDialog(AnimatedAccountDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.store = AccountStore()
        self.current_account = None
        self.signed_out = False

        self.setWindowTitle("Zorvex Accounts")
        self.setMinimumSize(560, 650)
        self.resize(620, 740)

        self.build_ui()
        self.apply_style()

    # -----------------------------------------------------
    # MAIN UI
    # -----------------------------------------------------

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)

        self.shell = QFrame()
        self.shell.setObjectName("accountShell")

        shell_layout = QVBoxLayout(self.shell)
        shell_layout.setContentsMargins(30, 25, 30, 20)
        shell_layout.setSpacing(15)

        # Brand header.
        header = QHBoxLayout()

        brand_container = QVBoxLayout()
        brand_container.setSpacing(1)

        brand = QLabel("ZORVEX")
        brand.setObjectName("accountBrand")

        brand_subtitle = QLabel("ARTIFICIAL INTELLIGENCE")
        brand_subtitle.setObjectName("brandSubtitle")

        brand_container.addWidget(brand)
        brand_container.addWidget(brand_subtitle)

        mode = QLabel("LOCAL MODE")
        mode.setObjectName("modeBadge")

        header.addLayout(brand_container)
        header.addStretch()
        header.addWidget(mode, alignment=Qt.AlignmentFlag.AlignTop)

        shell_layout.addLayout(header)

        divider = QFrame()
        divider.setObjectName("accountDivider")
        divider.setFixedHeight(1)
        shell_layout.addWidget(divider)

        # Pages.
        self.stack = AnimatedStack()
        shell_layout.addWidget(self.stack, 1)

        # Footer.
        footer = QLabel(
            "SECURE LOCAL ACCOUNT  •  ZORVEX AI"
        )
        footer.setObjectName("accountFooter")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        shell_layout.addWidget(footer)

        root.addWidget(self.shell)

        self.build_welcome_page()
        self.build_register_page()
        self.build_login_page()
        self.build_profile_page()

        self.stack.setCurrentWidget(self.welcome_page)

    # -----------------------------------------------------
    # REUSABLE COMPONENTS
    # -----------------------------------------------------

    def create_heading(self, title, subtitle):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 8, 0, 12)
        layout.setSpacing(7)

        heading = QLabel(title)
        heading.setObjectName("accountHeading")

        description = QLabel(subtitle)
        description.setObjectName("accountSubtitle")
        description.setWordWrap(True)

        layout.addWidget(heading)
        layout.addWidget(description)

        return container

    def create_status_label(self, name):
        label = QLabel("")
        label.setObjectName(name)
        label.setWordWrap(True)
        label.setMinimumHeight(24)
        return label

    def create_button(self, text, callback, secondary=False):
        button = AnimatedButton(text)

        if secondary:
            button.setObjectName("secondaryButton")

        button.clicked.connect(callback)
        return button

    # -----------------------------------------------------
    # WELCOME PAGE
    # -----------------------------------------------------

    def build_welcome_page(self):
        self.welcome_page = QWidget()

        layout = QVBoxLayout(self.welcome_page)
        layout.setContentsMargins(5, 10, 5, 10)
        layout.setSpacing(17)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        eyebrow = QLabel("YOUR PERSONAL AI ENVIRONMENT")
        eyebrow.setObjectName("welcomeEyebrow")
        eyebrow.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel(
            "Your account.\nYour workspace."
        )
        title.setObjectName("welcomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setWordWrap(True)

        subtitle = QLabel(
            "One account to personalise your Zorvex AI "
            "experience and manage your workspace."
        )
        subtitle.setObjectName("accountSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)

        layout.addStretch()
        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(22)

        create_button = self.create_button(
            "Create an account",
            lambda: self.stack.show_page(self.register_page),
        )

        login_button = self.create_button(
            "Sign in",
            lambda: self.stack.show_page(self.login_page),
            secondary=True,
        )

        layout.addWidget(create_button)
        layout.addWidget(login_button)

        layout.addSpacing(12)

        note = QLabel(
            "Your account data is stored locally on this device."
        )
        note.setObjectName("welcomeNote")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note.setWordWrap(True)

        layout.addWidget(note)
        layout.addStretch()

        self.stack.addWidget(self.welcome_page)

    # -----------------------------------------------------
    # REGISTRATION PAGE
    # -----------------------------------------------------

    def build_register_page(self):
        self.register_page = QWidget()

        layout = QVBoxLayout(self.register_page)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(12)

        layout.addWidget(
            self.create_heading(
                "Create your account",
                "Set up your personal Zorvex identity."
            )
        )

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.register_display_name = QLineEdit()
        self.register_display_name.setPlaceholderText(
            "How should Zorvex identify you?"
        )
        self.register_display_name.setMaxLength(40)

        self.register_username = QLineEdit()
        self.register_username.setPlaceholderText(
            "Choose a username"
        )

        self.register_email = QLineEdit()
        self.register_email.setPlaceholderText(
            "you@example.com"
        )

        self.register_password = QLineEdit()
        self.register_password.setPlaceholderText(
            "At least 10 characters"
        )
        self.register_password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.register_confirm = QLineEdit()
        self.register_confirm.setPlaceholderText(
            "Enter your password again"
        )
        self.register_confirm.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.register_confirm.returnPressed.connect(
            self.register_account
        )

        form.addRow("Display name", self.register_display_name)
        form.addRow("Username", self.register_username)
        form.addRow("Email address", self.register_email)
        form.addRow("Password", self.register_password)
        form.addRow("Confirm password", self.register_confirm)

        layout.addLayout(form)

        self.register_status = self.create_status_label(
            "accountStatus"
        )
        layout.addWidget(self.register_status)

        create_button = self.create_button(
            "Create account",
            self.register_account,
        )
        layout.addWidget(create_button)

        back_button = self.create_button(
            "Back to welcome",
            lambda: self.stack.show_page(self.welcome_page),
            secondary=True,
        )
        layout.addWidget(back_button)

        layout.addStretch()

        self.stack.addWidget(self.register_page)

    # -----------------------------------------------------
    # LOGIN PAGE
    # -----------------------------------------------------

    def build_login_page(self):
        self.login_page = QWidget()

        layout = QVBoxLayout(self.login_page)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(14)

        layout.addWidget(
            self.create_heading(
                "Welcome back",
                "Sign in to access your Zorvex workspace."
            )
        )

        form = QFormLayout()
        form.setSpacing(14)

        self.login_identity = QLineEdit()
        self.login_identity.setPlaceholderText(
            "Email address or username"
        )

        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText(
            "Your password"
        )
        self.login_password.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.login_password.returnPressed.connect(
            self.login_account
        )

        form.addRow("Account identity", self.login_identity)
        form.addRow("Password", self.login_password)

        layout.addLayout(form)

        self.login_status = self.create_status_label(
            "accountStatus"
        )
        layout.addWidget(self.login_status)

        login_button = self.create_button(
            "Sign in",
            self.login_account,
        )
        layout.addWidget(login_button)

        back_button = self.create_button(
            "Back to welcome",
            lambda: self.stack.show_page(self.welcome_page),
            secondary=True,
        )
        layout.addWidget(back_button)

        layout.addStretch()

        self.stack.addWidget(self.login_page)

    # -----------------------------------------------------
    # PROFILE PAGE
    # -----------------------------------------------------

    def build_profile_page(self):
        self.profile_page = QWidget()

        layout = QVBoxLayout(self.profile_page)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(12)

        layout.addWidget(
            self.create_heading(
                "Your profile",
                "Your Zorvex identity and personal details."
            )
        )

        identity_card = QFrame()
        identity_card.setObjectName("identityCard")

        identity_layout = QHBoxLayout(identity_card)
        identity_layout.setContentsMargins(15, 12, 15, 12)

        avatar = QLabel("Z")
        avatar.setObjectName("profileAvatar")
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setFixedSize(58, 58)

        identity_text = QVBoxLayout()
        identity_text.setSpacing(4)

        identity_title = QLabel("ZORVEX ACCOUNT")
        identity_title.setObjectName("identityTitle")

        identity_description = QLabel(
            "Personal workspace profile"
        )
        identity_description.setObjectName("identitySubtitle")

        identity_text.addWidget(identity_title)
        identity_text.addWidget(identity_description)

        identity_layout.addWidget(avatar)
        identity_layout.addLayout(identity_text, 1)

        layout.addWidget(identity_card)

        self.profile_display_name = QLineEdit()
        self.profile_display_name.setPlaceholderText(
            "Display name"
        )
        self.profile_display_name.setMaxLength(40)

        self.profile_username = QLabel()
        self.profile_username.setObjectName("profileValue")

        self.profile_email = QLabel()
        self.profile_email.setObjectName("profileValue")

        self.profile_bio = QTextEdit()
        self.profile_bio.setPlaceholderText(
            "Write a short profile description..."
        )
        self.profile_bio.setMaximumHeight(90)

        form = QFormLayout()
        form.setSpacing(11)

        form.addRow("Display name", self.profile_display_name)
        form.addRow("Username", self.profile_username)
        form.addRow("Email address", self.profile_email)
        form.addRow("About you", self.profile_bio)

        layout.addLayout(form)

        self.profile_status = self.create_status_label(
            "accountStatus"
        )
        layout.addWidget(self.profile_status)

        save_button = self.create_button(
            "Save profile",
            self.save_profile,
        )
        layout.addWidget(save_button)

        continue_button = self.create_button(
            "Continue to Zorvex AI",
            self.continue_to_app,
        )
        continue_button.setObjectName("continueButton")
        layout.addWidget(continue_button)

        logout_button = self.create_button(
            "Sign out",
            self.sign_out,
            secondary=True,
        )
        layout.addWidget(logout_button)

        layout.addStretch()

        self.stack.addWidget(self.profile_page)

    # =====================================================
    # REGISTRATION
    # =====================================================

    def register_account(self):
        display_name = self.register_display_name.text().strip()
        username = self.register_username.text().strip()
        email = self.register_email.text().strip()
        password = self.register_password.text()
        confirmation = self.register_confirm.text()

        if not all((
            display_name,
            username,
            email,
            password,
            confirmation,
        )):
            self.register_status.setText(
                "Please complete every field."
            )
            return

        if password != confirmation:
            self.register_status.setText(
                "The passwords do not match."
            )
            return

        if len(password) < 10:
            self.register_status.setText(
                "Your password must contain at least 10 characters."
            )
            return

        if len(display_name) > 40:
            self.register_status.setText(
                "Display names must be 40 characters or fewer."
            )
            return

        try:
            account = self.store.create_account(
                username=username,
                email=email,
                password=password,
                display_name=display_name,
            )

            if not account:
                self.register_status.setText(
                    "Account creation failed. That username or "
                    "email may already be registered."
                )
                return

            self.load_profile(account)

            if self.current_account:
                self.signed_out = False
                self.stack.show_page(self.profile_page)

        except Exception as error:
            self.register_status.setText(str(error))

    # =====================================================
    # LOGIN
    # =====================================================

    def login_account(self):
        identity = self.login_identity.text().strip()
        password = self.login_password.text()

        if not identity or not password:
            self.login_status.setText(
                "Enter your email or username and password."
            )
            return

        try:
            account = self.store.authenticate(
                identity,
                password,
            )

            if not account:
                self.login_status.setText(
                    "The login details were not recognised."
                )
                return

            self.load_profile(account)

            if self.current_account:
                self.signed_out = False
                self.stack.show_page(self.profile_page)

        except Exception as error:
            self.login_status.setText(str(error))

    # =====================================================
    # PROFILE
    # =====================================================

    def load_profile(self, account):
        profile = self.store.get_profile(account["id"])

        if not profile:
            self.current_account = None

            QMessageBox.warning(
                self,
                "Profile unavailable",
                "The account profile could not be loaded.",
            )
            return

        self.current_account = profile

        self.profile_display_name.setText(
            profile.get("display_name") or ""
        )

        self.profile_username.setText(
            profile.get("username") or ""
        )

        self.profile_email.setText(
            profile.get("email") or ""
        )

        self.profile_bio.setPlainText(
            profile.get("bio") or ""
        )

        self.profile_status.setText("")

    def save_profile(self):
        if not self.current_account:
            return

        display_name = self.profile_display_name.text().strip()
        bio = self.profile_bio.toPlainText().strip()

        if not display_name:
            self.profile_status.setText(
                "Display name cannot be empty."
            )
            return

        if len(display_name) > 40:
            self.profile_status.setText(
                "Display names must be 40 characters or fewer."
            )
            return

        if len(bio) > 300:
            self.profile_status.setText(
                "Your bio must be 300 characters or fewer."
            )
            return

        try:
            result = self.store.update_profile(
                self.current_account["id"],
                display_name=display_name,
                bio=bio,
            )

            if result:
                updated = self.store.get_profile(
                    self.current_account["id"]
                )

                if updated:
                    self.current_account = updated

                self.profile_status.setText(
                    "Profile saved successfully."
                )
            else:
                self.profile_status.setText(
                    "The profile could not be updated."
                )

        except Exception as error:
            self.profile_status.setText(str(error))

    # =====================================================
    # SESSION
    # =====================================================

    def continue_to_app(self):
        if not self.current_account:
            QMessageBox.warning(
                self,
                "Account required",
                "Please sign in or create an account first.",
            )
            return

        self.signed_out = False
        self.accept()

    def sign_out(self):
        self.signed_out = True
        self.current_account = None

        self.login_identity.clear()
        self.login_password.clear()
        self.login_status.clear()

        self.register_display_name.clear()
        self.register_username.clear()
        self.register_email.clear()
        self.register_password.clear()
        self.register_confirm.clear()
        self.register_status.clear()

        self.stack.show_page(self.welcome_page)

    # =====================================================
    # STYLING
    # =====================================================

    def apply_style(self):
        self.setStyleSheet("""
            QDialog {
                color: #F1F1FA;
                background: transparent;
            }

            QFrame#accountShell {
                background-color: rgba(10, 15, 31, 238);
                border: 1px solid rgba(151, 124, 255, 65);
                border-radius: 20px;
            }

            QLabel {
                color: #F1F1FA;
                background: transparent;
            }

            QLabel#accountBrand {
                color: #A98BFF;
                font-size: 25pt;
                font-weight: 900;
                letter-spacing: 5px;
            }

            QLabel#brandSubtitle {
                color: #737C9D;
                font-size: 7pt;
                font-weight: 700;
                letter-spacing: 3px;
            }

            QLabel#modeBadge {
                color: #BBA8FF;
                background-color: rgba(128, 88, 232, 35);
                border: 1px solid rgba(155, 125, 255, 75);
                border-radius: 10px;
                padding: 7px 11px;
                font-size: 8pt;
                font-weight: 700;
                letter-spacing: 1px;
            }

            QFrame#accountDivider {
                background-color: rgba(148, 130, 205, 55);
                border: none;
            }

            QLabel#accountHeading {
                color: #FFFFFF;
                font-size: 21pt;
                font-weight: 800;
            }

            QLabel#accountSubtitle {
                color: #A4AAC0;
                font-size: 10pt;
            }

            QLabel#welcomeEyebrow {
                color: #A98BFF;
                font-size: 8pt;
                font-weight: 800;
                letter-spacing: 2px;
            }

            QLabel#welcomeTitle {
                color: #FFFFFF;
                font-size: 27pt;
                font-weight: 800;
            }

            QLabel#welcomeNote {
                color: #737C98;
                font-size: 8pt;
            }

            QLabel#accountStatus {
                color: #C1ADFF;
                font-size: 9pt;
                padding: 3px;
            }

            QLabel#accountFooter {
                color: #68728D;
                font-size: 8pt;
                font-weight: 600;
                letter-spacing: 1px;
            }

            QLabel#identityTitle {
                color: #C1AEFF;
                font-size: 10pt;
                font-weight: 800;
                letter-spacing: 1px;
            }

            QLabel#identitySubtitle {
                color: #9099B2;
                font-size: 9pt;
            }

            QLabel#profileValue {
                color: #D8D9E8;
                padding: 8px;
            }

            QLabel#profileAvatar {
                color: white;
                background-color: #7650D5;
                border: 1px solid #AA8AFF;
                border-radius: 29px;
                font-size: 23pt;
                font-weight: 800;
            }

            QFrame#identityCard {
                background-color: rgba(31, 34, 57, 185);
                border: 1px solid rgba(147, 125, 215, 65);
                border-radius: 14px;
            }

            QLineEdit, QTextEdit {
                background-color: rgba(26, 31, 51, 230);
                color: #F4F2FF;
                border: 1px solid #343B58;
                border-radius: 10px;
                padding: 11px;
                selection-background-color: #8058E8;
                font-size: 10pt;
            }

            QLineEdit {
                min-height: 23px;
            }

            QTextEdit {
                padding: 10px;
            }

            QLineEdit:hover, QTextEdit:hover {
                border: 1px solid #62538D;
            }

            QLineEdit:focus, QTextEdit:focus {
                border: 1px solid #A080FF;
                background-color: #20243B;
            }

            QLineEdit::placeholder, QTextEdit::placeholder {
                color: #747D99;
            }

            QFormLayout QLabel {
                color: #B8BCD0;
                font-size: 9pt;
                font-weight: 600;
            }

            QPushButton {
                background-color: #7952DB;
                color: white;
                border: 1px solid #A68AFF;
                border-radius: 11px;
                padding: 12px;
                font-size: 10pt;
                font-weight: 700;
            }

            QPushButton:hover {
                background-color: #906AF0;
                border: 1px solid #C2AEFF;
            }

            QPushButton:pressed {
                background-color: #603DBD;
            }

            QPushButton#secondaryButton {
                background-color: rgba(35, 40, 62, 225);
                color: #DAD8E9;
                border: 1px solid #414761;
            }

            QPushButton#secondaryButton:hover {
                background-color: #303651;
                border: 1px solid #7766A7;
            }

            QPushButton#continueButton {
                background-color: #30235D;
                border: 1px solid #9675F4;
            }

            QPushButton#continueButton:hover {
                background-color: #44317D;
                border: 1px solid #C2ADFF;
            }
        """)
