
import json
import urllib.request

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QStackedWidget,
    QFrame,
    QComboBox,
    QSpinBox,
    QCheckBox,
    QSlider,
    QMessageBox,
    QLineEdit,
)


class SettingsDialog(QDialog):
    def __init__(self, settings, apply_callback=None, parent=None):
        super().__init__(parent)

        self.settings = settings
        self.apply_callback = apply_callback

        self.setWindowTitle("Zorvex AI — Settings")
        self.setMinimumSize(900, 620)
        self.resize(1080, 730)

        self.categories = [
            ("General", "Application preferences"),
            ("Appearance", "Theme and interface colours"),
            ("AI Models", "Local model configuration"),
            ("Chat", "Conversation preferences"),
            ("Voice", "Speech and listening preferences"),
            ("Privacy", "Local data information"),
        ]

        self.build_ui()
        self.load_settings()
        self.apply_styles()

    # --------------------------------------------------
    # MAIN UI
    # --------------------------------------------------

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header.setObjectName("settingsHeader")

        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(30, 23, 30, 20)
        header_layout.setSpacing(5)

        eyebrow = QLabel("ZORVEX AI / PREFERENCES")
        eyebrow.setObjectName("settingsEyebrow")

        title = QLabel("Settings")
        title.setObjectName("settingsTitle")

        subtitle = QLabel(
            "Configure your workspace and AI experience."
        )
        subtitle.setObjectName("settingsSubtitle")

        header_layout.addWidget(eyebrow)
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)

        root.addWidget(header)

        content = QHBoxLayout()
        content.setContentsMargins(22, 20, 22, 18)
        content.setSpacing(22)

        # Navigation sidebar.
        sidebar = QWidget()
        sidebar.setObjectName("settingsSidebar")
        sidebar.setFixedWidth(235)

        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(12)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search settings...")
        self.search.textChanged.connect(self.filter_categories)

        side_layout.addWidget(self.search)

        self.category_list = QListWidget()
        self.category_list.setObjectName("settingsCategoryList")

        for name, description in self.categories:
            item = QListWidgetItem(name)
            item.setToolTip(description)
            item.setSizeHint(QSize(190, 46))
            self.category_list.addItem(item)

        self.category_list.currentRowChanged.connect(
            self.change_page
        )

        side_layout.addWidget(self.category_list, 1)
        content.addWidget(sidebar)

        # Pages.
        self.stack = QStackedWidget()
        self.stack.setObjectName("settingsStack")

        self.create_general_page()
        self.create_appearance_page()
        self.create_models_page()
        self.create_chat_page()
        self.create_voice_page()
        self.create_privacy_page()

        content.addWidget(self.stack, 1)
        root.addLayout(content, 1)

        # Footer.
        footer = QWidget()
        footer.setObjectName("settingsFooter")

        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(25, 13, 25, 15)
        footer_layout.setSpacing(10)

        self.save_status = QLabel(
            "Your preferences are stored locally."
        )
        self.save_status.setObjectName("settingsSaveStatus")

        footer_layout.addWidget(self.save_status)
        footer_layout.addStretch()

        self.cancel_button = QPushButton("Close")
        self.cancel_button.clicked.connect(self.reject)

        self.save_button = QPushButton("Save changes")
        self.save_button.setObjectName("settingsSaveButton")
        self.save_button.clicked.connect(self.save_settings)

        footer_layout.addWidget(self.cancel_button)
        footer_layout.addWidget(self.save_button)

        root.addWidget(footer)

        self.category_list.setCurrentRow(0)

    # --------------------------------------------------
    # REUSABLE PAGE COMPONENTS
    # --------------------------------------------------

    def create_page(self, title, description):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 5, 8, 8)
        layout.setSpacing(16)

        heading = QLabel(title)
        heading.setObjectName("settingsPageTitle")

        subtitle = QLabel(description)
        subtitle.setObjectName("settingsPageDescription")
        subtitle.setWordWrap(True)

        layout.addWidget(heading)
        layout.addWidget(subtitle)

        self.stack.addWidget(page)

        return page, layout

    def create_card(self, parent_layout, title, description=""):
        card = QFrame()
        card.setObjectName("settingsCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(19, 17, 19, 17)
        layout.setSpacing(10)

        heading = QLabel(title)
        heading.setObjectName("settingsCardTitle")
        layout.addWidget(heading)

        if description:
            detail = QLabel(description)
            detail.setObjectName("settingsCardDescription")
            detail.setWordWrap(True)
            layout.addWidget(detail)

        parent_layout.addWidget(card)

        return layout

    # --------------------------------------------------
    # GENERAL
    # --------------------------------------------------

    def create_general_page(self):
        page, layout = self.create_page(
            "General",
            "Basic application information and preferences."
        )

        card = self.create_card(
            layout,
            "Zorvex AI",
            "55 BRAINS. ONE INTELLIGENCE."
        )

        version = QLabel("Version 0.1.0 · Development")
        version.setObjectName("settingsMuted")
        card.addWidget(version)

        company = QLabel("Developed by Noltrix Group")
        company.setObjectName("settingsMuted")
        card.addWidget(company)

        startup = self.create_card(
            layout,
            "Workspace behaviour",
            "Choose how the application presents its interface."
        )

        self.animations_check = QCheckBox(
            "Enable interface animations"
        )
        startup.addWidget(self.animations_check)

        self.fullscreen_check = QCheckBox(
            "Open the main workspace fullscreen"
        )
        startup.addWidget(self.fullscreen_check)

        layout.addStretch()
        self.general_page = page

    # --------------------------------------------------
    # APPEARANCE
    # --------------------------------------------------

    def create_appearance_page(self):
        page, layout = self.create_page(
            "Appearance",
            "Personalise the Zorvex visual identity."
        )

        card = self.create_card(
            layout,
            "Application theme",
            "Choose the overall interface appearance."
        )

        form = QFormLayout()
        form.setSpacing(14)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])

        form.addRow("Theme", self.theme_combo)
        card.addLayout(form)

        accent_card = self.create_card(
            layout,
            "Accent colour",
            "Choose the colour used for highlights and controls."
        )

        self.accent_combo = QComboBox()
        self.accent_combo.addItems([
            "Blue",
            "Cyan",
            "Purple",
            "Green",
            "Orange",
            "Red",
        ])

        accent_card.addWidget(self.accent_combo)

        typography = self.create_card(
            layout,
            "Typography",
            "Adjust the general interface text size."
        )

        self.font_size = QSpinBox()
        self.font_size.setRange(8, 16)
        self.font_size.setSuffix(" pt")

        typography.addWidget(self.font_size)

        layout.addStretch()
        self.appearance_page = page

    # --------------------------------------------------
    # AI MODELS
    # --------------------------------------------------

    def create_models_page(self):
        page, layout = self.create_page(
            "AI Models",
            "Configure your preferred local AI model."
        )

        card = self.create_card(
            layout,
            "Preferred local model",
            "Choose an installed Ollama model. This does not "
            "install or download a model."
        )

        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        self.model_combo.setMinimumHeight(40)
        card.addWidget(self.model_combo)

        row = QHBoxLayout()

        self.refresh_models_button = QPushButton(
            "Refresh installed models"
        )
        self.refresh_models_button.clicked.connect(
            self.refresh_models
        )

        row.addWidget(self.refresh_models_button)
        row.addStretch()

        card.addLayout(row)

        info = self.create_card(
            layout,
            "Local AI connection",
            "Zorvex currently uses the Ollama local service."
        )

        endpoint = QLabel(
            "http://127.0.0.1:11434"
        )
        endpoint.setObjectName("settingsEndpoint")
        info.addWidget(endpoint)

        self.model_status = QLabel(
            "Model list has not been refreshed."
        )
        self.model_status.setObjectName("settingsMuted")
        info.addWidget(self.model_status)

        layout.addStretch()
        self.models_page = page

    def refresh_models(self):
        self.refresh_models_button.setEnabled(False)
        self.model_status.setText("Checking Ollama...")

        previous = self.model_combo.currentText().strip()

        self.model_combo.clear()

        try:
            request = urllib.request.Request(
                "http://127.0.0.1:11434/api/tags",
                headers={"User-Agent": "ZorvexAI"},
            )

            with urllib.request.urlopen(
                request,
                timeout=4,
            ) as response:
                data = json.loads(
                    response.read().decode("utf-8")
                )

            models = [
                model.get("name", "")
                for model in data.get("models", [])
                if model.get("name")
            ]

            if not models:
                self.model_combo.addItem(
                    "No installed models detected"
                )
                self.model_status.setText(
                    "Ollama is online, but no models were found."
                )
            else:
                self.model_combo.addItems(models)
                self.model_status.setText(
                    f"Ollama online · {len(models)} installed model(s)"
                )

            saved = self.settings.value(
                "preferred_model",
                "",
            )

            preferred = previous or saved

            if preferred:
                index = self.model_combo.findText(preferred)

                if index >= 0:
                    self.model_combo.setCurrentIndex(index)
                elif self.model_combo.isEditable():
                    self.model_combo.setCurrentText(preferred)

        except Exception as error:
            self.model_combo.addItem(
                "Ollama unavailable"
            )
            self.model_status.setText(
                "Could not connect to Ollama. Start the service "
                "and refresh again."
            )
            self.model_status.setToolTip(str(error))

        finally:
            self.refresh_models_button.setEnabled(True)

    # --------------------------------------------------
    # CHAT
    # --------------------------------------------------

    def create_chat_page(self):
        page, layout = self.create_page(
            "Chat",
            "Choose how conversations behave and appear."
        )

        display = self.create_card(
            layout,
            "Conversation display",
            "Control additional information shown in chat."
        )

        self.timestamps_check = QCheckBox(
            "Show message timestamps"
        )
        display.addWidget(self.timestamps_check)

        behaviour = self.create_card(
            layout,
            "Response behaviour",
            "Choose whether Zorvex automatically reads "
            "completed responses aloud."
        )

        self.auto_speak_check = QCheckBox(
            "Automatically speak AI responses"
        )
        behaviour.addWidget(self.auto_speak_check)

        layout.addStretch()
        self.chat_page = page

    # --------------------------------------------------
    # VOICE
    # --------------------------------------------------

    def create_voice_page(self):
        page, layout = self.create_page(
            "Voice",
            "Configure speech output preferences."
        )

        card = self.create_card(
            layout,
            "Speaking speed",
            "Adjust the rate used by the installed system voice."
        )

        self.voice_rate = QSlider(Qt.Orientation.Horizontal)
        self.voice_rate.setRange(100, 250)
        self.voice_rate.setSingleStep(5)

        self.voice_rate_label = QLabel()
        self.voice_rate.valueChanged.connect(
            lambda value: self.voice_rate_label.setText(
                f"{value} words/minute setting"
            )
        )

        card.addWidget(self.voice_rate)
        card.addWidget(self.voice_rate_label)

        volume_card = self.create_card(
            layout,
            "Voice volume",
            "Set the playback volume for spoken responses."
        )

        self.voice_volume = QSlider(Qt.Orientation.Horizontal)
        self.voice_volume.setRange(0, 100)

        self.voice_volume_label = QLabel()
        self.voice_volume.valueChanged.connect(
            lambda value: self.voice_volume_label.setText(
                f"{value}%"
            )
        )

        volume_card.addWidget(self.voice_volume)
        volume_card.addWidget(self.voice_volume_label)

        note = QLabel(
            "Voice availability depends on the speech engine "
            "and voices installed on this computer. Use the "
            "Voice settings button in the chat composer to "
            "preview and select an available voice."
        )
        note.setObjectName("settingsMuted")
        note.setWordWrap(True)

        layout.addWidget(note)
        layout.addStretch()
        self.voice_page = page

    # --------------------------------------------------
    # PRIVACY
    # --------------------------------------------------

    def create_privacy_page(self):
        page, layout = self.create_page(
            "Privacy",
            "Understand how the current desktop application "
            "handles local information."
        )

        local = self.create_card(
            layout,
            "Local AI processing",
            "When using Ollama, prompts are sent to the local "
            "Ollama service running on this computer."
        )

        local_detail = QLabel(
            "Local endpoint: http://127.0.0.1:11434"
        )
        local_detail.setObjectName("settingsEndpoint")
        local.addWidget(local_detail)

        storage = self.create_card(
            layout,
            "Local application data",
            "Zorvex uses local application storage for "
            "accounts, preferences and conversation history."
        )

        storage_detail = QLabel(
            "Cloud providers, when configured, may process "
            "requests through their own services. Review the "
            "provider's privacy terms before connecting one."
        )
        storage_detail.setObjectName("settingsMuted")
        storage_detail.setWordWrap(True)
        storage.addWidget(storage_detail)

        layout.addStretch()
        self.privacy_page = page

    # --------------------------------------------------
    # NAVIGATION
    # --------------------------------------------------

    def change_page(self, index):
        if index < 0:
            return

        self.stack.setCurrentIndex(index)

    def filter_categories(self, value):
        query = value.strip().lower()
        first_visible = -1

        for index in range(self.category_list.count()):
            item = self.category_list.item(index)

            name = item.text().lower()
            description = item.toolTip().lower()

            visible = (
                query in name
                or query in description
            )

            item.setHidden(not visible)

            if visible and first_visible == -1:
                first_visible = index

        current = self.category_list.currentItem()

        if current is None or current.isHidden():
            self.category_list.setCurrentRow(first_visible)

    # --------------------------------------------------
    # LOAD
    # --------------------------------------------------

    def load_settings(self):
        self.theme_combo.setCurrentText(
            str(self.settings.value("theme", "Dark"))
        )

        self.accent_combo.setCurrentText(
            str(self.settings.value("accent", "Blue"))
        )

        self.font_size.setValue(
            int(self.settings.value("font_size", 10))
        )

        self.animations_check.setChecked(
            self.settings.value(
                "animations",
                True,
                type=bool,
            )
        )

        self.fullscreen_check.setChecked(
            self.settings.value(
                "fullscreen",
                True,
                type=bool,
            )
        )

        self.timestamps_check.setChecked(
            self.settings.value(
                "timestamps",
                True,
                type=bool,
            )
        )

        self.auto_speak_check.setChecked(
            self.settings.value(
                "voice_auto_speak",
                True,
                type=bool,
            )
        )

        self.voice_rate.setValue(
            int(self.settings.value("voice_rate", 175))
        )

        self.voice_volume.setValue(
            int(self.settings.value("voice_volume", 100))
        )

        self.refresh_models()

        preferred = self.settings.value(
            "preferred_model",
            "",
        )

        if preferred:
            index = self.model_combo.findText(preferred)

            if index >= 0:
                self.model_combo.setCurrentIndex(index)
            elif self.model_combo.isEditable():
                self.model_combo.setCurrentText(preferred)

    # --------------------------------------------------
    # SAVE
    # --------------------------------------------------

    def save_settings(self):
        self.settings.setValue(
            "theme",
            self.theme_combo.currentText(),
        )

        self.settings.setValue(
            "accent",
            self.accent_combo.currentText(),
        )

        self.settings.setValue(
            "font_size",
            self.font_size.value(),
        )

        self.settings.setValue(
            "animations",
            self.animations_check.isChecked(),
        )

        self.settings.setValue(
            "fullscreen",
            self.fullscreen_check.isChecked(),
        )

        self.settings.setValue(
            "timestamps",
            self.timestamps_check.isChecked(),
        )

        self.settings.setValue(
            "voice_auto_speak",
            self.auto_speak_check.isChecked(),
        )

        self.settings.setValue(
            "voice_rate",
            self.voice_rate.value(),
        )

        self.settings.setValue(
            "voice_volume",
            self.voice_volume.value(),
        )

        selected_model = self.model_combo.currentText().strip()

        if selected_model and selected_model not in (
            "Ollama unavailable",
            "No installed models detected",
        ):
            self.settings.setValue(
                "preferred_model",
                selected_model,
            )

        self.settings.sync()

        if self.apply_callback:
            self.apply_callback()

        main_window = self.parent()

        if (
            main_window is not None
            and hasattr(main_window, "model_selector")
        ):
            main_window.model_selector.refresh()

        self.save_status.setText(
            "Settings saved and applied."
        )

    # --------------------------------------------------
    # THEME
    # --------------------------------------------------

    def apply_styles(self):
        self.setStyleSheet("""
            QDialog {
                background: #080F1D;
                color: #EAF2FF;
            }

            QWidget {
                font-family: "Segoe UI";
                color: #EAF2FF;
                font-size: 10pt;
            }

            QWidget#settingsHeader {
                background: #0D192B;
                border-bottom: 1px solid #203A58;
            }

            QLabel#settingsEyebrow {
                color: #5EACEB;
                font-size: 8pt;
                font-weight: 800;
                letter-spacing: 2px;
            }

            QLabel#settingsTitle {
                color: #F4F8FF;
                font-size: 23pt;
                font-weight: 900;
            }

            QLabel#settingsSubtitle {
                color: #91A9C5;
                font-size: 10pt;
            }

            QWidget#settingsSidebar {
                background: transparent;
            }

            QListWidget#settingsCategoryList {
                background: transparent;
                border: none;
                outline: none;
            }

            QListWidget#settingsCategoryList::item {
                color: #B6C9DF;
                padding: 12px;
                border-radius: 9px;
                margin-bottom: 4px;
            }

            QListWidget#settingsCategoryList::item:hover {
                background: #172D45;
                color: #FFFFFF;
            }

            QListWidget#settingsCategoryList::item:selected {
                background: #173B5D;
                color: #7CC5FF;
                border: 1px solid #315F86;
                font-weight: 700;
            }

            QLabel#settingsPageTitle {
                color: #F4F8FF;
                font-size: 19pt;
                font-weight: 850;
            }

            QLabel#settingsPageDescription {
                color: #91A9C5;
                font-size: 9pt;
            }

            QFrame#settingsCard {
                background: #0F1D30;
                border: 1px solid #243F5C;
                border-radius: 13px;
            }

            QLabel#settingsCardTitle {
                color: #EAF4FF;
                font-size: 11pt;
                font-weight: 800;
            }

            QLabel#settingsCardDescription,
            QLabel#settingsMuted {
                color: #8DA5C0;
                font-size: 9pt;
            }

            QLabel#settingsEndpoint {
                color: #76C1FA;
                font-family: Consolas;
                font-size: 9pt;
            }

            QLineEdit,
            QComboBox,
            QSpinBox {
                background: #101F33;
                color: #EDF5FF;
                border: 1px solid #294A69;
                border-radius: 8px;
                padding: 9px;
                min-height: 20px;
            }

            QLineEdit:focus,
            QComboBox:focus,
            QSpinBox:focus {
                border: 1px solid #59B8F6;
            }

            QComboBox QAbstractItemView {
                background: #12243A;
                color: #EDF5FF;
                selection-background-color: #287FD4;
                border: 1px solid #315575;
            }

            QCheckBox {
                spacing: 10px;
                color: #DCEAFF;
                padding: 5px 0;
            }

            QCheckBox::indicator {
                width: 17px;
                height: 17px;
                border: 1px solid #49627D;
                border-radius: 4px;
                background: #101F33;
            }

            QCheckBox::indicator:checked {
                background: #287FD4;
                border: 1px solid #64B9F5;
            }

            QSlider::groove:horizontal {
                height: 6px;
                background: #263D56;
                border-radius: 3px;
            }

            QSlider::sub-page:horizontal {
                background: #399CF0;
                border-radius: 3px;
            }

            QSlider::handle:horizontal {
                background: #D9F0FF;
                border: 2px solid #399CF0;
                width: 16px;
                margin: -6px 0;
                border-radius: 8px;
            }

            QPushButton {
                background: #172C43;
                color: #DCEAFF;
                border: 1px solid #2D4A66;
                border-radius: 8px;
                padding: 9px 14px;
                font-weight: 650;
            }

            QPushButton:hover {
                background: #203D5A;
                border-color: #4CA6E8;
            }

            QPushButton#settingsSaveButton {
                background: #287FD4;
                color: #FFFFFF;
                border: 1px solid #4BA9F5;
                font-weight: 800;
                padding: 10px 18px;
            }

            QPushButton#settingsSaveButton:hover {
                background: #3998ED;
            }

            QWidget#settingsFooter {
                background: #0D192B;
                border-top: 1px solid #203A58;
            }

            QLabel#settingsSaveStatus {
                color: #8DA5C0;
                font-size: 9pt;
            }

            QScrollBar:vertical {
                background: #0D192B;
                width: 7px;
                border-radius: 3px;
            }

            QScrollBar::handle:vertical {
                background: #345674;
                border-radius: 3px;
                min-height: 25px;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }
        """)
