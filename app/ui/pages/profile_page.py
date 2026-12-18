
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QLabel, QPushButton, QLineEdit, QTextEdit,
    QComboBox, QCheckBox, QScrollArea, QMessageBox,
    QGroupBox, QFormLayout
)

from app.core.accounts.account_store import AccountStore


class AvatarPreview(QWidget):
    """Custom vector-drawn profile avatar preview."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = {}
        self.setMinimumSize(220, 250)
        self.setMaximumHeight(280)

    def set_config(self, config):
        self.config = dict(config or {})
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        painter.fillRect(rect, QColor("#171B26"))

        background_colors = {
            "default": "#252B3A",
            "midnight": "#111827",
            "ocean": "#123B50",
            "violet": "#38265A",
            "forest": "#1D4436",
            "sunset": "#70402F",
        }

        bg = background_colors.get(
            self.config.get("background", "default"),
            "#252B3A"
        )

        avatar_area = rect.adjusted(18, 12, -18, -12)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(bg))
        painter.drawRoundedRect(avatar_area, 18, 18)

        center_x = rect.width() / 2
        center_y = rect.height() / 2 + 5

        skin_colors = {
            "default": "#C88F6B",
            "light": "#F0C9A8",
            "medium": "#C88F6B",
            "tan": "#A96E4D",
            "deep": "#70452F",
        }

        skin = QColor(
            skin_colors.get(
                self.config.get("skin_tone", "default"),
                "#C88F6B"
            )
        )

        hair_colors = {
            "#303030": "#303030",
            "#5B3A29": "#5B3A29",
            "#B87B38": "#B87B38",
            "#D7D7D7": "#D7D7D7",
            "#8B5CF6": "#8B5CF6",
            "#2563EB": "#2563EB",
        }

        hair = QColor(
            hair_colors.get(
                self.config.get("hair_color", "#303030"),
                "#303030"
            )
        )

        outfit = QColor(
            self.config.get("outfit_color", "#6655AA")
        )

        # Avatar frame
        frame_colors = {
            "silver": "#BFC7D5",
            "gold": "#D6AD55",
            "purple": "#A78BFA",
            "cyan": "#67D8E8",
        }

        frame = self.config.get("frame", "none")

        if frame in frame_colors:
            painter.setPen(
                QPen(QColor(frame_colors[frame]), 5)
            )
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(
                avatar_area.adjusted(5, 5, -5, -5),
                16, 16
            )

        # Body and clothing
        painter.setPen(Qt.NoPen)
        painter.setBrush(outfit)

        painter.drawRoundedRect(
            int(center_x - 55),
            int(center_y + 48),
            110,
            105,
            35,
            35
        )

        # Neck
        painter.setBrush(skin)

        painter.drawRoundedRect(
            int(center_x - 15),
            int(center_y + 28),
            30,
            35,
            8,
            8
        )

        # Head
        painter.setBrush(skin)

        painter.drawEllipse(
            int(center_x - 42),
            int(center_y - 58),
            84,
            96
        )

        # Hair
        hair_style = self.config.get("hair", "default")

        if hair_style != "none":
            painter.setBrush(hair)

            if hair_style == "long":
                painter.drawRoundedRect(
                    int(center_x - 46),
                    int(center_y - 65),
                    92,
                    115,
                    35,
                    35
                )

                painter.setBrush(skin)

                painter.drawEllipse(
                    int(center_x - 42),
                    int(center_y - 58),
                    84,
                    96
                )

                painter.setBrush(hair)

                painter.drawChord(
                    int(center_x - 44),
                    int(center_y - 70),
                    88,
                    65,
                    0,
                    180 * 16
                )

            elif hair_style == "curly":
                for dx, dy in [
                    (-35, -47),
                    (-15, -63),
                    (10, -65),
                    (32, -48),
                    (-43, -25),
                    (42, -25)
                ]:
                    painter.drawEllipse(
                        int(center_x + dx - 14),
                        int(center_y + dy - 14),
                        28,
                        28
                    )

            else:
                painter.drawChord(
                    int(center_x - 44),
                    int(center_y - 72),
                    88,
                    72,
                    0,
                    180 * 16
                )

        # Eyes
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#252525"))

        painter.drawEllipse(
            int(center_x - 20),
            int(center_y - 12),
            6,
            7
        )

        painter.drawEllipse(
            int(center_x + 14),
            int(center_y - 12),
            6,
            7
        )

        # Smile
        painter.setPen(
            QPen(QColor("#754B3B"), 2)
        )

        painter.drawArc(
            int(center_x - 12),
            int(center_y + 1),
            24,
            16,
            200 * 16,
            140 * 16
        )

        # Accessories
        accessories = self.config.get("accessories", [])

        if "glasses" in accessories:
            painter.setPen(
                QPen(QColor("#252525"), 3)
            )
            painter.setBrush(Qt.NoBrush)

            painter.drawEllipse(
                int(center_x - 30),
                int(center_y - 20),
                25,
                20
            )

            painter.drawEllipse(
                int(center_x + 5),
                int(center_y - 20),
                25,
                20
            )

            painter.drawLine(
                int(center_x - 5),
                int(center_y - 10),
                int(center_x + 5),
                int(center_y - 10)
            )

        if "headphones" in accessories:
            painter.setPen(
                QPen(QColor("#C4CBD8"), 5)
            )

            painter.drawArc(
                int(center_x - 49),
                int(center_y - 70),
                98,
                95,
                0,
                180 * 16
            )

        painter.end()


class ProfilePage(QWidget):
    """Permanent in-window Zorvex AI profile and avatar editor."""

    def __init__(self, account, on_back=None, parent=None):
        super().__init__(parent)

        self.account = dict(account or {})
        self.account_id = self.account.get("id")
        self.on_back = on_back
        self.store = AccountStore()

        self.avatar_config = self.store.get_avatar_config(
            self.account_id
        )

        self.setObjectName("profilePage")

        self.build_ui()
        self.load_profile()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(18)

        # Header
        header = QHBoxLayout()

        back_button = QPushButton("Back to chat")
        back_button.setObjectName("profileBackButton")
        back_button.clicked.connect(self.go_back)

        heading_layout = QVBoxLayout()

        title = QLabel("My Profile")
        title.setObjectName("profileTitle")

        subtitle = QLabel(
            "Manage your Zorvex identity, avatar and privacy."
        )
        subtitle.setObjectName("profileSubtitle")

        heading_layout.addWidget(title)
        heading_layout.addWidget(subtitle)

        header.addWidget(back_button, 0, Qt.AlignLeft)
        header.addSpacing(18)
        header.addLayout(heading_layout)
        header.addStretch()

        root.addLayout(header)

        # Scrollable content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(18)

        # Profile information
        details_card = QGroupBox("Profile information")
        details_form = QFormLayout(details_card)
        details_form.setSpacing(12)

        self.display_name_input = QLineEdit()
        self.display_name_input.setPlaceholderText(
            "Your display name"
        )

        self.bio_input = QTextEdit()
        self.bio_input.setPlaceholderText(
            "Write a short description about yourself..."
        )
        self.bio_input.setMaximumHeight(90)

        self.username_label = QLabel("-")
        self.zorvex_id_label = QLabel("-")

        details_form.addRow(
            "Display name",
            self.display_name_input
        )
        details_form.addRow(
            "Username",
            self.username_label
        )
        details_form.addRow(
            "Zorvex ID",
            self.zorvex_id_label
        )
        details_form.addRow(
            "Bio",
            self.bio_input
        )

        content_layout.addWidget(details_card)

        # Avatar creator
        avatar_card = QGroupBox("Avatar creator")
        avatar_layout = QHBoxLayout(avatar_card)
        avatar_layout.setSpacing(24)

        self.avatar_preview = AvatarPreview()
        avatar_layout.addWidget(self.avatar_preview, 1)

        controls = QWidget()
        controls_layout = QFormLayout(controls)
        controls_layout.setSpacing(10)

        self.style_combo = self.make_combo([
            ("Default", "default"),
            ("Minimal", "minimal"),
            ("Studio", "studio"),
        ])

        self.background_combo = self.make_combo([
            ("Default", "default"),
            ("Midnight", "midnight"),
            ("Ocean", "ocean"),
            ("Violet", "violet"),
            ("Forest", "forest"),
            ("Sunset", "sunset"),
        ])

        self.frame_combo = self.make_combo([
            ("No frame", "none"),
            ("Silver", "silver"),
            ("Gold", "gold"),
            ("Purple", "purple"),
            ("Cyan", "cyan"),
        ])

        self.hair_combo = self.make_combo([
            ("Default", "default"),
            ("Short", "short"),
            ("Long", "long"),
            ("Curly", "curly"),
            ("No hair", "none"),
        ])

        self.skin_combo = self.make_combo([
            ("Default", "default"),
            ("Light", "light"),
            ("Medium", "medium"),
            ("Tan", "tan"),
            ("Deep", "deep"),
        ])

        self.hair_color_combo = self.make_combo([
            ("Dark", "#303030"),
            ("Brown", "#5B3A29"),
            ("Blonde", "#B87B38"),
            ("Silver", "#D7D7D7"),
            ("Purple", "#8B5CF6"),
            ("Blue", "#2563EB"),
        ])

        self.outfit_combo = self.make_combo([
            ("Default", "default"),
            ("Casual", "casual"),
            ("Formal", "formal"),
            ("Hoodie", "hoodie"),
            ("Jacket", "jacket"),
        ])

        self.outfit_color_combo = self.make_combo([
            ("Purple", "#6655AA"),
            ("Blue", "#315C9B"),
            ("Black", "#252A35"),
            ("Green", "#39765C"),
            ("Red", "#A94444"),
            ("Grey", "#737B89"),
        ])

        controls_layout.addRow(
            "Avatar style",
            self.style_combo
        )
        controls_layout.addRow(
            "Background",
            self.background_combo
        )
        controls_layout.addRow(
            "Avatar frame",
            self.frame_combo
        )
        controls_layout.addRow(
            "Hair style",
            self.hair_combo
        )
        controls_layout.addRow(
            "Hair colour",
            self.hair_color_combo
        )
        controls_layout.addRow(
            "Skin tone",
            self.skin_combo
        )
        controls_layout.addRow(
            "Outfit",
            self.outfit_combo
        )
        controls_layout.addRow(
            "Outfit colour",
            self.outfit_color_combo
        )

        self.glasses_check = QCheckBox("Glasses")
        self.headphones_check = QCheckBox("Headphones")

        accessory_layout = QHBoxLayout()
        accessory_layout.addWidget(self.glasses_check)
        accessory_layout.addWidget(self.headphones_check)

        accessory_widget = QWidget()
        accessory_widget.setLayout(accessory_layout)

        controls_layout.addRow(
            "Accessories",
            accessory_widget
        )

        avatar_layout.addWidget(controls, 2)
        content_layout.addWidget(avatar_card)

        # Privacy settings
        privacy_card = QGroupBox("Privacy settings")
        privacy_form = QFormLayout(privacy_card)
        privacy_form.setSpacing(12)

        self.visibility_combo = self.make_combo([
            ("Public profile", "public"),
            ("Private profile", "private"),
        ])

        self.requests_check = QCheckBox(
            "Allow friend requests"
        )

        self.online_check = QCheckBox(
            "Show my online status"
        )

        privacy_form.addRow(
            "Profile visibility",
            self.visibility_combo
        )
        privacy_form.addRow(
            "",
            self.requests_check
        )
        privacy_form.addRow(
            "",
            self.online_check
        )

        content_layout.addWidget(privacy_card)

        # Action buttons
        actions = QHBoxLayout()

        self.reset_button = QPushButton("Reset avatar")
        self.reset_button.clicked.connect(
            self.reset_avatar
        )

        self.save_button = QPushButton("Save changes")
        self.save_button.setObjectName("profileSaveButton")
        self.save_button.clicked.connect(
            self.save_changes
        )

        actions.addWidget(self.reset_button)
        actions.addStretch()
        actions.addWidget(self.save_button)

        content_layout.addLayout(actions)

        self.status_label = QLabel("")
        self.status_label.setObjectName("profileStatus")
        content_layout.addWidget(self.status_label)

        content_layout.addStretch()

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        self.connect_avatar_controls()
        self.apply_styles()

    def apply_styles(self):
        self.setStyleSheet("""
            QWidget#profilePage {
                background-color: #11151E;
                color: #E8EAF0;
            }

            QWidget#profilePage QLabel {
                color: #E8EAF0;
                background-color: transparent;
            }

            QLabel#profileTitle {
                font-size: 25px;
                font-weight: 700;
                color: #F4F5F8;
            }

            QLabel#profileSubtitle {
                color: #B3BDCE;
                font-size: 12px;
            }

            QGroupBox {
                background-color: #191F2B;
                border: 1px solid #354054;
                border-radius: 12px;
                margin-top: 12px;
                padding: 16px;
                font-weight: 600;
                color: #F0F2F7;
            }

            QGroupBox::title {
                color: #F0F2F7;
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 6px;
            }

            QGroupBox QLabel {
                color: #DCE3EF;
                background-color: transparent;
            }

            QLineEdit,
            QTextEdit,
            QComboBox {
                background-color: #111722;
                border: 1px solid #354054;
                border-radius: 7px;
                padding: 8px;
                color: #F0F2F7;
                selection-background-color: #5149A4;
                selection-color: #FFFFFF;
                min-height: 20px;
            }

            QLineEdit:focus,
            QTextEdit:focus,
            QComboBox:focus {
                border: 1px solid #7770D8;
            }

            QLineEdit::placeholder,
            QTextEdit::placeholder {
                color: #8995A8;
            }

            QComboBox QAbstractItemView {
                background-color: #191F2B;
                color: #F0F2F7;
                selection-background-color: #5149A4;
                selection-color: #FFFFFF;
                border: 1px solid #354054;
            }

            QPushButton {
                background-color: #252D3C;
                color: #F0F2F7;
                border: 1px solid #46536A;
                border-radius: 7px;
                padding: 9px 14px;
            }

            QPushButton:hover {
                background-color: #354258;
                color: #FFFFFF;
            }

            QPushButton:pressed {
                background-color: #202938;
            }

            QPushButton#profileSaveButton {
                background-color: #6258C8;
                color: #FFFFFF;
                border: none;
                font-weight: 600;
                padding: 10px 22px;
            }

            QPushButton#profileSaveButton:hover {
                background-color: #7168D8;
                color: #FFFFFF;
            }

            QPushButton#profileBackButton {
                background-color: #191F2B;
                color: #E8EAF0;
                border: 1px solid #46536A;
            }

            QCheckBox {
                spacing: 8px;
                color: #E0E5EF;
                background-color: transparent;
            }

            QCheckBox:hover {
                color: #FFFFFF;
            }

            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }

            QLabel#profileStatus {
                color: #8BC9A3;
                font-weight: 600;
            }

            QScrollArea {
                background-color: transparent;
                border: none;
            }

            QScrollArea QWidget {
                background-color: transparent;
            }

            QScrollBar:vertical {
                background-color: #151B26;
                width: 10px;
                margin: 2px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical {
                background-color: #46536A;
                min-height: 30px;
                border-radius: 5px;
            }

            QScrollBar::handle:vertical:hover {
                background-color: #63728D;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

    def make_combo(self, items):
        combo = QComboBox()

        for label, value in items:
            combo.addItem(label, value)

        return combo

    def connect_avatar_controls(self):
        controls = [
            self.style_combo,
            self.background_combo,
            self.frame_combo,
            self.hair_combo,
            self.skin_combo,
            self.hair_color_combo,
            self.outfit_combo,
            self.outfit_color_combo,
        ]

        for control in controls:
            control.currentIndexChanged.connect(
                self.update_avatar_preview
            )

        self.glasses_check.stateChanged.connect(
            self.update_avatar_preview
        )

        self.headphones_check.stateChanged.connect(
            self.update_avatar_preview
        )

    def load_profile(self):
        profile = self.store.get_profile(
            self.account_id
        ) or {}

        self.display_name_input.setText(
            profile.get("display_name") or ""
        )

        self.bio_input.setPlainText(
            profile.get("bio") or ""
        )

        self.username_label.setText(
            profile.get("username") or "-"
        )

        self.zorvex_id_label.setText(
            profile.get("zorvex_id") or "-"
        )

        visibility = profile.get(
            "profile_visibility",
            "public"
        )

        self.set_combo_value(
            self.visibility_combo,
            visibility
        )

        self.requests_check.setChecked(
            bool(
                profile.get(
                    "friend_requests_enabled",
                    True
                )
            )
        )

        self.online_check.setChecked(
            bool(
                profile.get(
                    "show_online_status",
                    True
                )
            )
        )

        self.load_avatar_controls()

    def set_combo_value(self, combo, value):
        index = combo.findData(value)

        if index >= 0:
            combo.setCurrentIndex(index)

    def load_avatar_controls(self):
        config = self.avatar_config or {}

        self.set_combo_value(
            self.style_combo,
            config.get("style", "default")
        )

        self.set_combo_value(
            self.background_combo,
            config.get("background", "default")
        )

        self.set_combo_value(
            self.frame_combo,
            config.get("frame", "none")
        )

        self.set_combo_value(
            self.hair_combo,
            config.get("hair", "default")
        )

        self.set_combo_value(
            self.skin_combo,
            config.get("skin_tone", "default")
        )

        self.set_combo_value(
            self.hair_color_combo,
            config.get("hair_color", "#303030")
        )

        self.set_combo_value(
            self.outfit_combo,
            config.get("outfit", "default")
        )

        self.set_combo_value(
            self.outfit_color_combo,
            config.get("outfit_color", "#6655AA")
        )

        accessories = config.get("accessories", [])

        self.glasses_check.setChecked(
            "glasses" in accessories
        )

        self.headphones_check.setChecked(
            "headphones" in accessories
        )

        self.update_avatar_preview()

    def update_avatar_preview(self, *_):
        accessories = []

        if self.glasses_check.isChecked():
            accessories.append("glasses")

        if self.headphones_check.isChecked():
            accessories.append("headphones")

        self.avatar_config = {
            "style": self.style_combo.currentData(),
            "background": self.background_combo.currentData(),
            "frame": self.frame_combo.currentData(),
            "hair": self.hair_combo.currentData(),
            "hair_color": self.hair_color_combo.currentData(),
            "skin_tone": self.skin_combo.currentData(),
            "outfit": self.outfit_combo.currentData(),
            "outfit_color": self.outfit_color_combo.currentData(),
            "accessories": accessories,
            "effects": self.avatar_config.get("effects", []),
        }

        self.avatar_preview.set_config(
            self.avatar_config
        )

    def save_changes(self):
        display_name = (
            self.display_name_input.text().strip()
        )

        bio = self.bio_input.toPlainText().strip()

        if not display_name:
            QMessageBox.warning(
                self,
                "Display name required",
                "Please enter a display name."
            )
            return

        try:
            self.store.update_profile(
                self.account_id,
                display_name=display_name,
                bio=bio
            )

            self.store.save_avatar_config(
                self.account_id,
                self.avatar_config
            )

            self.store.update_privacy_settings(
                self.account_id,
                profile_visibility=(
                    self.visibility_combo.currentData()
                ),
                friend_requests_enabled=(
                    self.requests_check.isChecked()
                ),
                show_online_status=(
                    self.online_check.isChecked()
                )
            )

            self.account = (
                self.store.get_profile(self.account_id)
                or self.account
            )

            self.status_label.setText(
                "Your profile and avatar have been saved."
            )

            self.profile_saved()

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Could not save profile",
                str(exc)
            )

    def profile_saved(self):
        window = self.window()
        manager = getattr(
            window,
            "account_manager",
            None
        )

        if manager:
            manager.current_account = (
                self.store.get_profile(self.account_id)
                or manager.current_account
            )

            manager.update_sidebar()

    def reset_avatar(self):
        answer = QMessageBox.question(
            self,
            "Reset avatar",
            "Reset your avatar to its default appearance?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.avatar_config = (
                self.store.reset_avatar_config(
                    self.account_id
                )
            )

            self.load_avatar_controls()

            self.status_label.setText(
                "Avatar restored to its default appearance."
            )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Could not reset avatar",
                str(exc)
            )

    def go_back(self):
        if callable(self.on_back):
            self.on_back()
