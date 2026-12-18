
import urllib.request
import json

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QListWidget,
    QListWidgetItem, QStackedWidget, QComboBox,
    QCheckBox, QSpinBox, QFrame, QFormLayout,
    QMessageBox
)


class SettingsDialog(QDialog):

    def __init__(self, settings, apply_callback, parent=None):
        super().__init__(parent)

        self.settings = settings
        self.apply_callback = apply_callback

        self.setWindowTitle("Zorvex AI Settings")
        self.setMinimumSize(850, 600)
        self.resize(1000, 690)

        self.pages = {}
        self.categories = [
            ("General", "Basic application preferences"),
            ("Appearance", "Theme, colours and typography"),
            ("AI Models", "Local AI model configuration"),
            ("Chat", "Conversation preferences"),
            ("Voice", "Voice assistant configuration"),
            ("Privacy", "Data and privacy information")
        ]

        self.build_ui()
        self.load_settings()
        self.apply_styles()

    # --------------------------------------------------
    # MAIN INTERFACE
    # --------------------------------------------------

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header.setObjectName("settingsHeader")

        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(28, 22, 28, 20)

        title = QLabel("Settings")
        title.setObjectName("settingsTitle")

        subtitle = QLabel(
            "Personalise your Zorvex AI experience."
        )
        subtitle.setObjectName("settingsSubtitle")

        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)

        root.addWidget(header)

        content = QHBoxLayout()
        content.setContentsMargins(20, 20, 20, 15)
        content.setSpacing(20)

        # SIDEBAR

        sidebar = QWidget()
        sidebar.setObjectName("settingsSidebar")
        sidebar.setFixedWidth(235)

        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(12)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search settings...")
        self.search.textChanged.connect(
            self.filter_categories
        )

        side_layout.addWidget(self.search)

        self.category_list = QListWidget()
        self.category_list.setObjectName("categoryList")

        for name, description in self.categories:
            item = QListWidgetItem(name)
            item.setToolTip(description)
            item.setSizeHint(QSize(190, 43))
            self.category_list.addItem(item)

        self.category_list.currentRowChanged.connect(
            self.change_page
        )

        side_layout.addWidget(self.category_list, 1)

        content.addWidget(sidebar)

        # PAGE AREA

        self.stack = QStackedWidget()
        self.stack.setObjectName("settingsPages")

        self.create_general_page()
        self.create_appearance_page()
        self.create_models_page()
        self.create_chat_page()
        self.create_voice_page()
        self.create_privacy_page()

        content.addWidget(self.stack, 1)

        root.addLayout(content, 1)

        # FOOTER

        footer = QWidget()
        footer.setObjectName("settingsFooter")

        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(25, 12, 25, 15)

        self.save_status = QLabel(
            "Changes are applied when you save."
        )
        self.save_status.setObjectName("saveStatus")

        footer_layout.addWidget(self.save_status)
        footer_layout.addStretch()

        self.save_button = QPushButton("Save changes")
        self.save_button.setObjectName("saveButton")
        self.save_button.clicked.connect(self.save_settings)

        self.close_button = QPushButton("Close")
        self.close_button.setObjectName("closeButton")
        self.close_button.clicked.connect(self.reject)

        footer_layout.addWidget(self.close_button)
        footer_layout.addWidget(self.save_button)

        root.addWidget(footer)

        self.category_list.setCurrentRow(0)

    # --------------------------------------------------
    # PAGE HELPERS
    # --------------------------------------------------

    def create_page(self, title, description):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 5, 12, 5)
        layout.setSpacing(15)

        heading = QLabel(title)
        heading.setObjectName("pageTitle")

        subtitle = QLabel(description)
        subtitle.setObjectName("pageDescription")
        subtitle.setWordWrap(True)

        layout.addWidget(heading)
        layout.addWidget(subtitle)

        self.stack.addWidget(page)

        return page, layout

    def create_card(self, parent_layout, title, description=""):
        card = QFrame()
        card.setObjectName("settingsCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)

        heading = QLabel(title)
        heading.setObjectName("cardTitle")

        layout.addWidget(heading)

        if description:
            detail = QLabel(description)
            detail.setObjectName("cardDescription")
            detail.setWordWrap(True)
            layout.addWidget(detail)

        parent_layout.addWidget(card)

        return layout

    def add_page(self, name, page):
        self.pages[name] = page

    # --------------------------------------------------
    # GENERAL
    # --------------------------------------------------

    def create_general_page(self):
        page, layout = self.create_page(
            "General",
            "Basic information and application preferences."
        )

        card = self.create_card(
            layout,
            "Zorvex AI",
            "Your intelligent desktop workspace, "
            "developed by Noltrix Group."
        )

        version = QLabel("Application version: Development")
        version.setObjectName("mutedLabel")
        card.addWidget(version)

        engine = QLabel("AI engine: Ollama local runtime")
        engine.setObjectName("mutedLabel")
        card.addWidget(engine)

        info = self.create_card(
            layout,
            "Application preferences",
            "Additional launch and notification preferences "
            "will be added as those features are implemented."
        )

        note = QLabel(
            "Your existing conversations and saved settings "
            "are managed locally by the application."
        )
        note.setWordWrap(True)
        note.setObjectName("mutedLabel")
        info.addWidget(note)

        layout.addStretch()
        self.add_page("General", page)

    # --------------------------------------------------
    # APPEARANCE
    # --------------------------------------------------

    def create_appearance_page(self):
        page, layout = self.create_page(
            "Appearance",
            "Customise the visual appearance of Zorvex AI."
        )

        card = self.create_card(
            layout,
            "Application theme",
            "Choose between dark and light appearance."
        )

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])

        card.addWidget(self.theme_combo)

        accent_card = self.create_card(
            layout,
            "Accent colour",
            "Choose the main highlight colour used throughout "
            "the application."
        )

        self.accent_combo = QComboBox()
        self.accent_combo.addItems([
            "Purple",
            "Blue",
            "Cyan",
            "Green",
            "Orange",
            "Red"
        ])

        accent_card.addWidget(self.accent_combo)

        font_card = self.create_card(
            layout,
            "Interface typography",
            "Adjust the application-wide text size."
        )

        self.font_size = QSpinBox()
        self.font_size.setRange(8, 16)
        self.font_size.setSuffix(" pt")

        font_card.addWidget(self.font_size)

        layout.addStretch()
        self.add_page("Appearance", page)

    # --------------------------------------------------
    # AI MODELS
    # --------------------------------------------------

    def create_models_page(self):
        page, layout = self.create_page(
            "AI Models",
            "Manage the local AI model used by Zorvex AI."
        )

        card = self.create_card(
            layout,
            "Preferred local model",
            "Select the model that should answer your messages. "
            "If no preference is selected, Zorvex AI uses "
            "the first installed model."
        )

        self.model_combo = QComboBox()
        self.model_combo.addItem(
            "Automatically select an installed model", ""
        )

        self.refresh_models_button = QPushButton(
            "Refresh installed models"
        )
        self.refresh_models_button.clicked.connect(
            self.refresh_models
        )

        card.addWidget(self.model_combo)
        card.addWidget(self.refresh_models_button)

        info = self.create_card(
            layout,
            "Local processing",
            "Zorvex AI currently communicates with Ollama "
            "through its local API."
        )

        local_label = QLabel(
            "Ollama address: http://127.0.0.1:11434"
        )
        local_label.setObjectName("mutedLabel")
        info.addWidget(local_label)

        layout.addStretch()
        self.add_page("AI Models", page)

    def refresh_models(self):
        current = self.model_combo.currentData()

        self.model_combo.clear()
        self.model_combo.addItem(
            "Automatically select an installed model", ""
        )

        try:
            request = urllib.request.Request(
                "http://127.0.0.1:11434/api/tags"
            )

            with urllib.request.urlopen(
                request, timeout=3
            ) as response:
                data = json.loads(
                    response.read().decode("utf-8")
                )

            models = [
                item.get("name")
                for item in data.get("models", [])
                if item.get("name")
            ]

            for model in models:
                self.model_combo.addItem(model, model)

            if current:
                index = self.model_combo.findData(current)

                if index >= 0:
                    self.model_combo.setCurrentIndex(index)

            self.save_status.setText(
                f"{len(models)} installed model(s) found."
            )

        except Exception:
            self.save_status.setText(
                "Could not connect to Ollama."
            )

    # --------------------------------------------------
    # CHAT
    # --------------------------------------------------

    def create_chat_page(self):
        page, layout = self.create_page(
            "Chat",
            "Configure how conversations are displayed."
        )

        card = self.create_card(
            layout,
            "Message display",
            "Choose which information appears alongside "
            "your conversation messages."
        )

        self.timestamps_check = QCheckBox(
            "Show message timestamps"
        )

        card.addWidget(self.timestamps_check)

        layout.addStretch()
        self.add_page("Chat", page)

    # --------------------------------------------------
    # VOICE
    # --------------------------------------------------

    def create_voice_page(self):
        page, layout = self.create_page(
            "Voice",
            "Voice assistant preferences."
        )

        card = self.create_card(
            layout,
            "Voice assistant",
            "Voice functionality is planned for a later "
            "development stage."
        )

        status = QLabel("Not connected yet")
        status.setObjectName("statusPill")
        card.addWidget(status)

        description = QLabel(
            "This section will eventually support speech "
            "recognition, spoken responses, voice selection, "
            "language preferences and microphone controls."
        )
        description.setWordWrap(True)
        description.setObjectName("mutedLabel")
        card.addWidget(description)

        layout.addStretch()
        self.add_page("Voice", page)

    # --------------------------------------------------
    # PRIVACY
    # --------------------------------------------------

    def create_privacy_page(self):
        page, layout = self.create_page(
            "Privacy",
            "Information about local data handling."
        )

        card = self.create_card(
            layout,
            "Local AI processing",
            "Your current AI model runs through Ollama "
            "on your computer."
        )

        label = QLabel(
            "Messages are sent to your local Ollama service "
            "for generation. The current application also "
            "stores conversations in its local database."
        )
        label.setWordWrap(True)
        label.setObjectName("mutedLabel")
        card.addWidget(label)

        note = self.create_card(
            layout,
            "Privacy controls",
            "More detailed controls for data retention, "
            "memory and application permissions will be "
            "introduced in a later development stage."
        )

        note_label = QLabel(
            "No additional privacy switches are shown here "
            "until their underlying functionality is implemented."
        )
        note_label.setWordWrap(True)
        note_label.setObjectName("mutedLabel")
        note.addWidget(note_label)

        layout.addStretch()
        self.add_page("Privacy", page)

    # --------------------------------------------------
    # NAVIGATION AND SEARCH
    # --------------------------------------------------

    def change_page(self, index):
        if index < 0:
            return

        self.stack.setCurrentIndex(index)

    def filter_categories(self, text):
        query = text.strip().lower()

        first_visible = -1

        for index in range(self.category_list.count()):
            item = self.category_list.item(index)

            name = item.text().lower()
            description = item.toolTip().lower()

            visible = (
                query in name or query in description
            )

            item.setHidden(not visible)

            if visible and first_visible == -1:
                first_visible = index

        current = self.category_list.currentItem()

        if current and current.isHidden():
            self.category_list.setCurrentRow(first_visible)

        elif first_visible >= 0 and not current:
            self.category_list.setCurrentRow(first_visible)

    # --------------------------------------------------
    # LOAD AND SAVE
    # --------------------------------------------------

    def load_settings(self):
        self.theme_combo.setCurrentText(
            str(self.settings.value("theme", "Dark"))
        )

        self.accent_combo.setCurrentText(
            str(self.settings.value("accent", "Purple"))
        )

        self.font_size.setValue(
            int(self.settings.value("font_size", 10))
        )

        self.timestamps_check.setChecked(
            self.settings.value(
                "timestamps", True, type=bool
            )
        )

        self.refresh_models()

        preferred = self.settings.value(
            "preferred_model", ""
        )

        index = self.model_combo.findData(preferred)

        if index >= 0:
            self.model_combo.setCurrentIndex(index)

    def save_settings(self):
        self.settings.setValue(
            "theme", self.theme_combo.currentText()
        )

        self.settings.setValue(
            "accent", self.accent_combo.currentText()
        )

        self.settings.setValue(
            "font_size", self.font_size.value()
        )

        self.settings.setValue(
            "timestamps", self.timestamps_check.isChecked()
        )

        self.settings.setValue(
            "preferred_model",
            self.model_combo.currentData() or ""
        )

        self.settings.sync()

        if self.apply_callback:
            self.apply_callback()

        self.save_status.setText(
            "Settings saved successfully."
        )

    # --------------------------------------------------
    # STYLING
    # --------------------------------------------------

    def apply_styles(self):
        self.setStyleSheet("""
        QDialog {
            background-color: #15161b;
            color: #f0f0f5;
        }

        QWidget#settingsHeader {
            background-color: #1b1c22;
            border-bottom: 1px solid #30313c;
        }

        QLabel#settingsTitle {
            font-size: 22pt;
            font-weight: bold;
            color: #ffffff;
        }

        QLabel#settingsSubtitle {
            color: #9295a5;
            font-size: 10pt;
        }

        QWidget#settingsSidebar {
            background-color: transparent;
        }

        QListWidget#categoryList {
            background-color: transparent;
            border: none;
            outline: none;
        }

        QListWidget#categoryList::item {
            padding: 10px;
            border-radius: 8px;
            margin-bottom: 4px;
            color: #b9bac6;
        }

        QListWidget#categoryList::item:hover {
            background-color: #252630;
        }

        QListWidget#categoryList::item:selected {
            background-color: #302746;
            color: #b99aff;
        }

        QWidget#settingsPages {
            background-color: transparent;
        }

        QLabel#pageTitle {
            font-size: 19pt;
            font-weight: bold;
            color: #ffffff;
        }

        QLabel#pageDescription {
            color: #9295a5;
            font-size: 9pt;
            margin-bottom: 8px;
        }

        QFrame#settingsCard {
            background-color: #202129;
            border: 1px solid #30313c;
            border-radius: 12px;
        }

        QLabel#cardTitle {
            font-size: 11pt;
            font-weight: bold;
            color: #f0f0f5;
        }

        QLabel#cardDescription,
        QLabel#mutedLabel {
            color: #9295a5;
            font-size: 9pt;
        }

        QLabel#statusPill {
            color: #eabf75;
            font-weight: bold;
            padding: 5px;
        }

        QLineEdit, QComboBox, QSpinBox {
            background-color: #191a20;
            border: 1px solid #383946;
            border-radius: 7px;
            padding: 9px;
            color: #f0f0f5;
            min-height: 20px;
        }

        QLineEdit:focus,
        QComboBox:focus,
        QSpinBox:focus {
            border: 1px solid #8b5cf6;
        }

        QComboBox QAbstractItemView {
            background-color: #202129;
            color: #f0f0f5;
            selection-background-color: #493477;
            border: 1px solid #383946;
        }

        QCheckBox {
            spacing: 10px;
            color: #e5e5ed;
        }

        QCheckBox::indicator {
            width: 17px;
            height: 17px;
        }

        QPushButton {
            background-color: #292a34;
            color: #e5e5ed;
            border: 1px solid #383946;
            border-radius: 8px;
            padding: 9px 14px;
        }

        QPushButton:hover {
            background-color: #353642;
        }

        QPushButton#saveButton {
            background-color: #8b5cf6;
            color: white;
            border: none;
            font-weight: bold;
            padding: 10px 18px;
        }

        QPushButton#saveButton:hover {
            background-color: #7746dc;
        }

        QWidget#settingsFooter {
            background-color: #1b1c22;
            border-top: 1px solid #30313c;
        }

        QLabel#saveStatus {
            color: #9295a5;
            font-size: 9pt;
        }
        """)
