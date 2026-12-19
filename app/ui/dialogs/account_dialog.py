import math
import os
import random
import shutil

from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QSettings
from PySide6.QtGui import (
    QColor, QPainter, QLinearGradient, QRadialGradient, QPalette,
    QPen, QPixmap, QPainterPath
)
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QStackedWidget, QTextEdit,
    QMessageBox, QFrame, QGraphicsOpacityEffect, QFileDialog,
    QScrollArea, QGridLayout, QSizePolicy
)

from app.core.accounts.account_store import AccountStore


class AnimatedAccountDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase = 0.0
        random.seed(42)
        self._particles = [
            (
                random.random(), random.random(),
                random.uniform(1.0, 2.8),
                random.uniform(0.12, 0.42),
                random.uniform(0, math.tau)
            )
            for _ in range(45)
        ]

        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self.animate_background)
        self.animation_timer.start(55)

    def animate_background(self):
        self._phase += 0.012
        self.update()

    def paintEvent(self, event):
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


class AnimatedStack(QStackedWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.opacity_effect.setOpacity(1.0)
        self.setGraphicsEffect(self.opacity_effect)

        self._animation = None
        self._target_page = None
        self._page_scrolls = {}

    def add_page(self, page):
        page.ensurePolished()
        page.adjustSize()

        scroll = QScrollArea()
        scroll.setObjectName("accountPageScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        scroll.setWidget(page)

        page_height = page.sizeHint().height()
        if page_height > 0:
            page.setMinimumHeight(page_height)

        self._page_scrolls[page] = scroll
        super().addWidget(scroll)
        return scroll

    def setCurrentWidget(self, widget):
        target = self._page_scrolls.get(widget, widget)
        super().setCurrentWidget(target)

    def show_page(self, page):
        target = self._page_scrolls.get(page, page)

        if self.currentWidget() is target:
            return

        if self._animation:
            self._animation.stop()

        self._target_page = page

        animation = QPropertyAnimation(
            self.opacity_effect, b"opacity", self
        )
        animation.setDuration(130)
        animation.setStartValue(self.opacity_effect.opacity())
        animation.setEndValue(0.15)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(self._finish_page_transition)

        self._animation = animation
        animation.start()

    def _finish_page_transition(self):
        if self._target_page is not None:
            self.setCurrentWidget(self._target_page)

        animation = QPropertyAnimation(
            self.opacity_effect, b"opacity", self
        )
        animation.setDuration(220)
        animation.setStartValue(0.15)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._animation = animation
        animation.start()


class AnimatedButton(QPushButton):

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(44)


class AccountDialog(AnimatedAccountDialog):

    AVATAR_COLORS = [
        ("#287FE0", "#51C5F5"),
        ("#7952DB", "#B28AFF"),
        ("#D94F82", "#FF9CBB"),
        ("#168B79", "#58D8B4"),
        ("#D17A32", "#FFC16D"),
        ("#3456A4", "#8BB7FF"),
        ("#8C4DAD", "#D49BF4"),
        ("#397AAB", "#8BE0E9"),
        ("#B34D50", "#F59C85"),
        ("#536B42", "#A9C978"),
        ("#555C83", "#A8B1E5"),
        ("#A66B38", "#E9B77E"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)

        self.store = AccountStore()
        self.current_account = None
        self.signed_out = False
        self.selected_avatar_path = ""
        self._avatar_buttons = []

        self.setWindowTitle("Zorvex AI - Account")
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowCloseButtonHint | Qt.WindowType.WindowMinimizeButtonHint)
        self.setMinimumSize(650, 720)
        self.resize(760, 850)

        self.build_ui()
        self.apply_style()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)

        self.shell = QFrame()
        self.shell.setObjectName("accountShell")
        shell_layout = QVBoxLayout(self.shell)
        shell_layout.setContentsMargins(28, 22, 28, 20)
        shell_layout.setSpacing(13)

        header = QHBoxLayout()
        brand_box = QVBoxLayout()
        brand_box.setSpacing(1)

        brand = QLabel("ZORVEX")
        brand.setObjectName("accountBrand")
        subtitle = QLabel("ARTIFICIAL INTELLIGENCE")
        subtitle.setObjectName("brandSubtitle")

        brand_box.addWidget(brand)
        brand_box.addWidget(subtitle)

        badge = QLabel("PERSONAL WORKSPACE")
        badge.setObjectName("modeBadge")

        header.addLayout(brand_box)
        header.addStretch()
        header.addWidget(badge, alignment=Qt.AlignmentFlag.AlignTop)
        shell_layout.addLayout(header)

        divider = QFrame()
        divider.setObjectName("accountDivider")
        divider.setFixedHeight(1)
        shell_layout.addWidget(divider)

        self.stack = AnimatedStack()
        shell_layout.addWidget(self.stack, 1)

        footer = QLabel("YOUR ACCOUNT. YOUR WORKSPACE. YOUR ZORVEX.")
        footer.setObjectName("accountFooter")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        shell_layout.addWidget(footer)

        root.addWidget(self.shell)

        self.build_welcome_page()
        self.build_register_page()
        self.build_login_page()
        self.build_profile_page()
        self.stack.setCurrentWidget(self.welcome_page)

    def create_heading(self, title, subtitle):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(3, 7, 3, 8)
        layout.setSpacing(5)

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
        label.setMinimumHeight(22)
        return label

    def create_button(self, text, callback, secondary=False):
        button = AnimatedButton(text)
        if secondary:
            button.setObjectName("secondaryButton")
        button.clicked.connect(callback)
        return button

    def build_welcome_page(self):
        self.welcome_page = QWidget()
        layout = QVBoxLayout(self.welcome_page)
        layout.setContentsMargins(8, 12, 8, 12)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        eyebrow = QLabel("55 BRAINS. ONE INTELLIGENCE.")
        eyebrow.setObjectName("welcomeEyebrow")
        eyebrow.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Your account.\nYour workspace.")
        title.setObjectName("welcomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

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
        layout.addSpacing(18)

        layout.addWidget(self.create_button(
            "Create an account",
            lambda: self.stack.show_page(self.register_page)
        ))
        layout.addWidget(self.create_button(
            "Sign in",
            lambda: self.stack.show_page(self.login_page),
            secondary=True
        ))

        note = QLabel("Your account data is stored locally on this device.")
        note.setObjectName("welcomeNote")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(note)
        layout.addStretch()

        self.stack.add_page(self.welcome_page)

    def build_register_page(self):
        self.register_page = QWidget()
        layout = QVBoxLayout(self.register_page)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)

        layout.addWidget(self.create_heading(
            "Create your account",
            "Set up your personal Zorvex identity."
        ))

        form = QFormLayout()
        form.setSpacing(10)

        self.register_display_name = QLineEdit()
        self.register_display_name.setPlaceholderText("Your display name")
        self.register_display_name.setMaxLength(40)

        self.register_username = QLineEdit()
        self.register_username.setPlaceholderText("Choose a username")

        self.register_email = QLineEdit()
        self.register_email.setPlaceholderText("you@example.com")

        self.register_password = QLineEdit()
        self.register_password.setPlaceholderText("At least 10 characters")
        self.register_password.setEchoMode(QLineEdit.EchoMode.Password)

        self.register_confirm = QLineEdit()
        self.register_confirm.setPlaceholderText("Confirm your password")
        self.register_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_confirm.returnPressed.connect(self.register_account)

        form.addRow("Display name", self.register_display_name)
        form.addRow("Username", self.register_username)
        form.addRow("Email address", self.register_email)
        form.addRow("Password", self.register_password)
        form.addRow("Confirm password", self.register_confirm)
        layout.addLayout(form)

        self.register_status = self.create_status_label("accountStatus")
        layout.addWidget(self.register_status)

        layout.addWidget(self.create_button(
            "Create account", self.register_account
        ))
        layout.addWidget(self.create_button(
            "Back to welcome",
            lambda: self.stack.show_page(self.welcome_page),
            secondary=True
        ))
        layout.addStretch()
        self.stack.add_page(self.register_page)

    def build_login_page(self):
        self.login_page = QWidget()
        layout = QVBoxLayout(self.login_page)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(12)

        layout.addWidget(self.create_heading(
            "Welcome back",
            "Sign in to access your Zorvex workspace."
        ))

        form = QFormLayout()
        form.setSpacing(12)

        self.login_identity = QLineEdit()
        self.login_identity.setPlaceholderText("Email address or username")

        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText("Your password")
        self.login_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_password.returnPressed.connect(self.login_account)

        form.addRow("Account identity", self.login_identity)
        form.addRow("Password", self.login_password)
        layout.addLayout(form)

        self.login_status = self.create_status_label("accountStatus")
        layout.addWidget(self.login_status)

        layout.addWidget(self.create_button("Sign in", self.login_account))
        layout.addWidget(self.create_button(
            "Back to welcome",
            lambda: self.stack.show_page(self.welcome_page),
            secondary=True
        ))
        layout.addStretch()
        self.stack.add_page(self.login_page)

    def build_profile_page(self):
        self.profile_page = QWidget()
        outer = QVBoxLayout(self.profile_page)
        outer.setContentsMargins(2, 3, 2, 3)
        outer.setSpacing(9)

        outer.addWidget(self.create_heading(
            "Your profile",
            "Choose a profile image and personalise your Zorvex identity."
        ))

        self.cover = QFrame()
        self.cover.setObjectName("profileCover")
        self.cover.setMinimumHeight(90)
        self.cover.setMaximumHeight(105)
        outer.addWidget(self.cover)

        identity_card = QFrame()
        identity_card.setObjectName("identityCard")
        identity_layout = QHBoxLayout(identity_card)
        identity_layout.setContentsMargins(14, 10, 14, 10)
        identity_layout.setSpacing(13)

        self.profile_avatar = QLabel("Z")
        self.profile_avatar.setObjectName("profileAvatar")
        self.profile_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.profile_avatar.setFixedSize(76, 76)

        identity_text = QVBoxLayout()
        identity_text.setSpacing(3)

        self.identity_name = QLabel("Your Zorvex profile")
        self.identity_name.setObjectName("identityTitle")

        self.identity_username = QLabel("@username")
        self.identity_username.setObjectName("identitySubtitle")

        identity_text.addWidget(self.identity_name)
        identity_text.addWidget(self.identity_username)
        identity_text.addStretch()

        identity_layout.addWidget(self.profile_avatar)
        identity_layout.addLayout(identity_text, 1)
        outer.addWidget(identity_card)

        gallery_heading = QLabel("CHOOSE A PROFILE IMAGE")
        gallery_heading.setObjectName("sectionHeading")
        outer.addWidget(gallery_heading)

        gallery_scroll = QScrollArea()
        gallery_scroll.setObjectName("avatarGalleryScroll")
        gallery_scroll.setWidgetResizable(True)
        gallery_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        gallery_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        gallery_scroll.setMaximumHeight(145)

        gallery_widget = QWidget()
        gallery_layout = QGridLayout(gallery_widget)
        gallery_layout.setContentsMargins(4, 4, 4, 4)
        gallery_layout.setSpacing(8)

        self._avatar_buttons = []
        for index in range(len(self.AVATAR_COLORS)):
            button = QPushButton()
            button.setObjectName("avatarChoice")
            button.setFixedSize(58, 58)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip("Profile image " + str(index + 1))
            button.clicked.connect(
                lambda checked=False, i=index: self.select_preset_avatar(i)
            )
            gallery_layout.addWidget(button, index // 6, index % 6)
            self._avatar_buttons.append(button)
            self._paint_avatar_button(button, index)

        gallery_scroll.setWidget(gallery_widget)
        outer.addWidget(gallery_scroll)

        upload_row = QHBoxLayout()
        upload_button = self.create_button(
            "Upload from computer", self.upload_profile_image,
            secondary=True
        )
        upload_row.addWidget(upload_button)
        upload_row.addStretch()
        outer.addLayout(upload_row)

        form = QFormLayout()
        form.setSpacing(8)

        self.profile_display_name = QLineEdit()
        self.profile_display_name.setPlaceholderText("Display name")
        self.profile_display_name.setMaxLength(40)

        self.profile_username = QLabel()
        self.profile_username.setObjectName("profileValue")

        self.profile_email = QLabel()
        self.profile_email.setObjectName("profileValue")

        self.profile_bio = QTextEdit()
        self.profile_bio.setPlaceholderText("Write a short bio...")
        self.profile_bio.setMaximumHeight(65)

        form.addRow("Display name", self.profile_display_name)
        form.addRow("Username", self.profile_username)
        form.addRow("Email address", self.profile_email)
        form.addRow("About you", self.profile_bio)
        outer.addLayout(form)

        self.profile_status = self.create_status_label("accountStatus")
        outer.addWidget(self.profile_status)

        buttons = QHBoxLayout()
        save_button = self.create_button("Save profile", self.save_profile)
        continue_button = self.create_button(
            "Continue to Zorvex AI", self.continue_to_app
        )
        continue_button.setObjectName("continueButton")

        buttons.addWidget(save_button)
        buttons.addWidget(continue_button)
        outer.addLayout(buttons)

        outer.addWidget(self.create_button(
            "Sign out", self.sign_out, secondary=True
        ))

        self.stack.add_page(self.profile_page)

    def _paint_avatar_button(self, button, index):
        pixmap = self.make_avatar_pixmap(index, 96)
        button.setIcon(pixmap)
        button.setIconSize(pixmap.size())

    def make_avatar_pixmap(self, index, size=160):
        first, second = self.AVATAR_COLORS[index % len(self.AVATAR_COLORS)]
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        path = QPainterPath()
        path.addEllipse(2, 2, size - 4, size - 4)
        painter.setClipPath(path)

        gradient = QLinearGradient(0, 0, size, size)
        gradient.setColorAt(0, QColor(first))
        gradient.setColorAt(1, QColor(second))
        painter.fillRect(0, 0, size, size, gradient)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 48))
        painter.drawEllipse(int(size * .12), int(size * .08),
                            int(size * .48), int(size * .48))
        painter.drawEllipse(int(size * .55), int(size * .55),
                            int(size * .55), int(size * .55))

        painter.setPen(QColor("#FFFFFF"))
        font = painter.font()
        font.setBold(True)
        font.setPixelSize(int(size * .43))
        painter.setFont(font)
        painter.drawText(
            pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "Z"
        )
        painter.end()
        return pixmap

    def _profile_image_directory(self):
        path = os.path.join(
            os.path.expanduser("~"), ".zorvex", "profile_images"
        )
        os.makedirs(path, exist_ok=True)
        return path

    def select_preset_avatar(self, index):
        if not self.current_account:
            return

        destination = os.path.join(
            self._profile_image_directory(),
            f"preset_{index + 1}.png"
        )

        if not os.path.exists(destination):
            self.make_avatar_pixmap(index, 512).save(destination, "PNG")

        self.selected_avatar_path = destination
        self._show_profile_image(destination)

        for i, button in enumerate(self._avatar_buttons):
            button.setProperty("selected", i == index)
            button.style().unpolish(button)
            button.style().polish(button)

        self.profile_status.setText("Profile image selected. Save to apply it.")

    def upload_profile_image(self):
        if not self.current_account:
            return

        source, _ = QFileDialog.getOpenFileName(
            self,
            "Choose a profile image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if not source:
            return

        try:
            pixmap = QPixmap(source)
            if pixmap.isNull():
                raise ValueError("That image could not be opened.")

            destination = os.path.join(
                self._profile_image_directory(),
                self.current_account["id"] + "_uploaded" +
                os.path.splitext(source)[1].lower()
            )
            shutil.copy2(source, destination)

            self.selected_avatar_path = destination
            self._show_profile_image(destination)

            for button in self._avatar_buttons:
                button.setProperty("selected", False)
                button.style().unpolish(button)
                button.style().polish(button)

            self.profile_status.setText(
                "Image selected. Save your profile to apply it."
            )
        except Exception as error:
            QMessageBox.warning(self, "Image error", str(error))

    def _show_profile_image(self, path):
        pixmap = QPixmap(path)
        if pixmap.isNull():
            return

        self.profile_avatar.setPixmap(
            pixmap.scaled(
                76, 76,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
        )

    def register_account(self):
        display_name = self.register_display_name.text().strip()
        username = self.register_username.text().strip()
        email = self.register_email.text().strip()
        password = self.register_password.text()
        confirmation = self.register_confirm.text()

        if not all((display_name, username, email, password, confirmation)):
            self.register_status.setText("Please complete every field.")
            return

        if password != confirmation:
            self.register_status.setText("The passwords do not match.")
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
                display_name=display_name
            )
            if not account:
                self.register_status.setText("Account creation failed.")
                return

            self.load_profile(account)
            if self.current_account:
                self.signed_out = False
                self.stack.show_page(self.profile_page)
        except Exception as error:
            self.register_status.setText(str(error))

    def login_account(self):
        identity = self.login_identity.text().strip()
        password = self.login_password.text()

        if not identity or not password:
            self.login_status.setText(
                "Enter your email or username and password."
            )
            return

        try:
            account = self.store.authenticate(identity, password)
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

    def load_profile(self, account):
        profile = self.store.get_profile(account["id"])
        if not profile:
            self.current_account = None
            QMessageBox.warning(
                self, "Profile unavailable",
                "The account profile could not be loaded."
            )
            return

        self.current_account = profile
        self.profile_display_name.setText(
            profile.get("display_name") or ""
        )
        self.profile_username.setText(profile.get("username") or "")
        self.profile_email.setText(profile.get("email") or "")
        self.profile_bio.setPlainText(profile.get("bio") or "")

        self.identity_name.setText(
            profile.get("display_name") or "Your Zorvex profile"
        )
        self.identity_username.setText(
            "@" + (profile.get("username") or "")
        )

        self.selected_avatar_path = profile.get("avatar_path") or ""
        if self.selected_avatar_path and os.path.isfile(
            self.selected_avatar_path
        ):
            self._show_profile_image(self.selected_avatar_path)
        else:
            self.profile_avatar.setPixmap(QPixmap())
            self.profile_avatar.setText(
                (profile.get("display_name") or "Z")[:1].upper()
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
                avatar_path=self.selected_avatar_path
            )

            if result:
                updated = self.store.get_profile(
                    self.current_account["id"]
                )
                if updated:
                    self.current_account = updated

                self.identity_name.setText(display_name)
                self.profile_status.setText(
                    "Your profile has been saved."
                )
            else:
                self.profile_status.setText(
                    "The profile could not be updated."
                )
        except Exception as error:
            self.profile_status.setText(str(error))

    def continue_to_app(self):
        if not self.current_account:
            QMessageBox.warning(
                self, "Account required",
                "Please sign in or create an account first."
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

    def apply_style(self):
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

