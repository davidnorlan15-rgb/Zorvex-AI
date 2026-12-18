
import sys
import json
import urllib.request
from datetime import datetime

from PySide6.QtCore import (
    Qt, QSettings, QThread, Signal, QTimer, QByteArray,
    QPropertyAnimation, QEasingCurve, QSize
)
from PySide6.QtGui import (
    QFont, QKeySequence, QShortcut, QIcon, QPixmap, QPainter,
    QPalette, QColor
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QTextBrowser, QScrollArea, QFrame, QSizePolicy,
    QMessageBox, QGraphicsOpacityEffect, QInputDialog,
    QPushButton, QDialog, QCheckBox, QComboBox,
    QSlider, QDialogButtonBox
)

from app.core.storage.database.chat_store import ChatStore
from app.ui.dialogs.workspace_hub import WorkspaceHub
from app.ui.dialogs.settings_dialog import SettingsDialog
from app.ui.dialogs.gesture_settings_dialog import GestureSettingsDialog
from app.ui.effects import AnimatedButton, AnimationManager
from app.ui.voice_controller import VoiceController
from app.core.accounts.account_manager import AccountManager
from app.ui.model_selector import ModelSelector


OLLAMA_URL = "http://127.0.0.1:11434"


# ==================================================
# SVG ICON SYSTEM
# ==================================================

ICON_PATHS = {
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    "sparkles": '<path d="m12 3 2 6 6 2-6 2-2 6-2-6-6-2 6-2 2-6Z"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
    "brain": '<path d="M12 18V5a3 3 0 0 0-5.8-1A4 4 0 0 0 4 11a4 4 0 0 0 3 7h5Z"/><path d="M12 18V5a3 3 0 0 1 5.8-1A4 4 0 0 1 20 11a4 4 0 0 1-3 7h-5Z"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h8"/>',
    "tasks": '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="m7 9 2 2 4-4M7 16h10"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a8 8 0 0 0 0-6l1.4-1.1-1.4-2.4-1.7.7a8 8 0 0 0-1.7-1L15.7 3h-2.8l-.3 1.8a8 8 0 0 0-1.7 1l-1.7-.7-1.4 2.4L9.2 9a8 8 0 0 0 0 6l-1.4 1.1 1.4 2.4 1.7-.7a8 8 0 0 0 1.7 1l.3 1.8h2.8l.3-1.8a8 8 0 0 0 1.7-1l1.7.7 1.4-2.4Z"/>',
    "image": '<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
    "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
    "edit": '<path d="m15 5 4 4M4 20l4-.8L19 8a2.8 2.8 0 0 0-4-4L4 15Z"/>',
    "refresh": '<path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.5 9A7 7 0 0 1 18 6l2 6M4 12l2 6a7 7 0 0 0 12.5-3"/>',
    "trash": '<path d="M3 6h18M8 6V4h8v2m3 0-1 14H6L5 6m4 4v6m6-6v6"/>',
    "mic": '<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3m-4 0h8"/>',
    "stop": '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    "broom": '<path d="m15 4 5 5M3 21l9-9m-4 4 4 4M14 3l7 7"/>',
    "desktop": '<rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8m-4-4v4"/>',
}


def svg_icon(name, color="#9295a5", size=64):
    path = ICON_PATHS.get(name)

    if not path:
        return QIcon()

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="{size}" height="{size}" viewBox="0 0 24 24">
        <g fill="none" stroke="{color}" stroke-width="1.8"
           stroke-linecap="round" stroke-linejoin="round">
            {path}
        </g>
    </svg>
    """

    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()

    return QIcon(pixmap)


def apply_button_icon(button):
    name = button.objectName()
    text = button.text().strip()

    button_icons = {
        "newChatButton": ("plus", "#ffffff"),
        "clearChatButton": ("broom", "#8b5cf6"),
        "voiceButton": ("mic", "#8b5cf6"),
        "stopButton": ("stop", "#ffffff"),
        "sendButton": ("send", "#ffffff"),
        "messageDeleteButton": ("trash", "#ef646f"),
        "deleteChatButton": ("trash", "#9295a5"),
    }

    text_icons = {
        "AI Control Center": "sparkles",
        "Projects": "folder",
        "Memory Center": "brain",
        "File Intelligence": "file",
        "Task Monitor": "tasks",
        "Image Studio": "image",
        "Desktop Control": "desktop",
        "Settings": "settings",
        "Copy": "copy",
        "Edit": "edit",
        "Regenerate": "refresh",
    }

    icon_name = None
    color = "#9295a5"

    if name in button_icons:
        icon_name, color = button_icons[name]
    elif name in ("navButton", "messageActionButton"):
        icon_name = text_icons.get(text)

    if icon_name:
        button.setIcon(svg_icon(icon_name, color))
        button.setIconSize(QSize(18, 18))


def apply_icons_to_widget(widget):
    for button in widget.findChildren(QPushButton):
        apply_button_icon(button)

    if isinstance(widget, QPushButton):
        apply_button_icon(widget)

    for line_edit in widget.findChildren(QLineEdit):
        if not hasattr(line_edit, "_zorvex_search_action"):
            line_edit._zorvex_search_action = line_edit.addAction(
                svg_icon("search"),
                QLineEdit.ActionPosition.LeadingPosition
            )


# ==================================================
# OLLAMA WORKER
# ==================================================

class OllamaWorker(QThread):
    chunk_received = Signal(str)
    completed = Signal(str)
    failed = Signal(str)
    stopped = Signal(str)

    def __init__(self, model, messages):
        super().__init__()
        self.model = model
        self.messages = messages
        self._response = None
        self._stop_requested = False

    def stop(self):
        self._stop_requested = True

        try:
            if self._response:
                self._response.close()
        except Exception:
            pass

    def run(self):
        response_parts = []

        try:
            payload = json.dumps({
                "model": self.model,
                "messages": self.messages,
                "stream": True
            }).encode("utf-8")

            request = urllib.request.Request(
                f"{OLLAMA_URL}/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )

            with urllib.request.urlopen(request, timeout=600) as response:
                self._response = response

                for line in response:
                    if self._stop_requested:
                        break

                    if not line.strip():
                        continue

                    data = json.loads(line.decode("utf-8"))
                    content = data.get("message", {}).get("content", "")

                    if content:
                        response_parts.append(content)
                        self.chunk_received.emit(content)

                    if data.get("done"):
                        break

            result = "".join(response_parts)

            if self._stop_requested:
                self.stopped.emit(result)
            else:
                self.completed.emit(result)

        except Exception as error:
            if self._stop_requested:
                self.stopped.emit("".join(response_parts))
            else:
                self.failed.emit(str(error))

        finally:
            self._response = None


# ==================================================
# MESSAGE INPUT
# ==================================================

class MessageInput(QTextEdit):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.setPlaceholderText("Ask Zorvex AI anything...")
        self.setMinimumHeight(65)
        self.setMaximumHeight(150)
        self.setAcceptRichText(False)

    def keyPressEvent(self, event):
        if (
            event.key() in (Qt.Key_Return, Qt.Key_Enter)
            and not (event.modifiers() & Qt.ShiftModifier)
        ):
            self.callback()
            return

        super().keyPressEvent(event)


# ==================================================
# AUTO-RESIZING MESSAGE BROWSER
# ==================================================

class AutoHeightTextBrowser(QTextBrowser):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setOpenExternalLinks(False)
        self.setOpenLinks(False)
        self.setReadOnly(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAutoFillBackground(False)

        self.document().setDocumentMargin(0)
        self._resize_pending = False

    def set_markdown_content(self, content):
        self.setMarkdown(content)
        self.schedule_height_update()

    def schedule_height_update(self):
        if self._resize_pending:
            return

        self._resize_pending = True
        QTimer.singleShot(0, self.update_document_height)

    def update_document_height(self):
        self._resize_pending = False
        document = self.document()
        document.setTextWidth(max(1, self.viewport().width()))

        required_height = max(
            38,
            int(document.documentLayout().documentSize().height() + 12)
        )

        if self.height() != required_height:
            self.setFixedHeight(required_height)

        self.updateGeometry()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.schedule_height_update()


# ==================================================
# MESSAGE CARD
# ==================================================

class MessageCard(QWidget):
    def __init__(self, role, content, timestamp="", callbacks=None):
        super().__init__()

        self.role = role
        self.content = content
        self.callbacks = callbacks or {}

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 3, 0, 3)
        outer.setSpacing(0)

        self.card = QFrame()
        self.card.setObjectName(
            "userMessageCard" if role == "user"
            else "assistantMessageCard"
        )
        self.card.setMaximumWidth(850)
        self.card.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Minimum)

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(7)

        name = QLabel("You" if role == "user" else "Zorvex AI")
        name.setObjectName("messageName")
        header.addWidget(name)
        header.addStretch()

        self.copy_button = AnimatedButton("Copy")
        self.copy_button.setObjectName("messageActionButton")
        self.copy_button.clicked.connect(self.copy_content)
        header.addWidget(self.copy_button)

        if role == "user":
            self.edit_button = AnimatedButton("Edit")
            self.edit_button.setObjectName("messageActionButton")
            self.edit_button.clicked.connect(
                lambda: self.call_action("edit")
            )
            header.addWidget(self.edit_button)

        if role == "assistant":
            self.regenerate_button = AnimatedButton("Regenerate")
            self.regenerate_button.setObjectName("messageActionButton")
            self.regenerate_button.clicked.connect(
                lambda: self.call_action("regenerate")
            )
            header.addWidget(self.regenerate_button)

        self.delete_button = AnimatedButton("×")
        self.delete_button.setObjectName("messageDeleteButton")
        self.delete_button.setFixedWidth(30)
        self.delete_button.clicked.connect(
            lambda: self.call_action("delete")
        )
        header.addWidget(self.delete_button)

        layout.addLayout(header)

        self.body = AutoHeightTextBrowser()
        self.body.setObjectName("messageBody")
        self.body.setMinimumWidth(100)
        self.body.setMaximumWidth(810)
        layout.addWidget(self.body)

        self.timestamp_label = QLabel()
        self.timestamp_label.setObjectName("messageTimestamp")
        formatted_time = self.format_timestamp(timestamp)
        self.timestamp_label.setText(formatted_time)

        if formatted_time:
            layout.addWidget(self.timestamp_label)

        if role == "user":
            outer.addStretch(1)
            outer.addWidget(self.card)
        else:
            outer.addWidget(self.card)
            outer.addStretch(1)

        self.update_content(content)
        apply_icons_to_widget(self)
        self.animate_appearance()

    def format_timestamp(self, timestamp):
        if not timestamp:
            return datetime.now().strftime("%H:%M")

        try:
            return datetime.fromisoformat(timestamp).strftime(
                "%d %b %Y · %H:%M"
            )
        except (ValueError, TypeError):
            return str(timestamp)

    def call_action(self, action):
        callback = self.callbacks.get(action)
        if callback:
            callback()

    def copy_content(self):
        QApplication.clipboard().setText(self.content)
        self.copy_button.setText("Copied")
        QTimer.singleShot(
            1600,
            lambda: self.copy_button.setText("Copy")
        )

    def update_content(self, content):
        self.content = content
        self.body.set_markdown_content(content)
        self.body.updateGeometry()
        self.card.updateGeometry()
        self.updateGeometry()

    def animate_appearance(self):
        effect = QGraphicsOpacityEffect(self.card)
        self.card.setGraphicsEffect(effect)

        self._animation = QPropertyAnimation(effect, b"opacity", self)
        self._animation.setDuration(280)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.start()


# ==================================================
# VOICE SETTINGS DIALOG
# ==================================================

class VoiceSettingsDialog(QDialog):
    def __init__(self, controller, settings, parent=None):
        super().__init__(parent)

        self.controller = controller
        self.settings = settings

        self.setWindowTitle("Zorvex AI Voice Settings")
        self.setMinimumWidth(430)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        heading = QLabel("Voice settings")
        heading.setStyleSheet("font-size: 17pt; font-weight: bold;")
        layout.addWidget(heading)

        description = QLabel(
            "Configure how Zorvex AI listens and speaks."
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        self.auto_speak = QCheckBox(
            "Automatically speak AI responses"
        )
        self.auto_speak.setChecked(
            self.settings.value("voice_auto_speak", True, type=bool)
        )
        layout.addWidget(self.auto_speak)

        layout.addWidget(QLabel("Voice"))

        self.voice_combo = QComboBox()
        self.voices = self.controller.get_voices()

        for voice_name, voice_id in self.voices:
            self.voice_combo.addItem(voice_name, voice_id)

        saved_voice = self.settings.value("voice_id", "")

        if saved_voice:
            index = self.voice_combo.findData(saved_voice)
            if index >= 0:
                self.voice_combo.setCurrentIndex(index)

        if not self.voices:
            self.voice_combo.addItem("System voice unavailable")
            self.voice_combo.setEnabled(False)

        layout.addWidget(self.voice_combo)

        layout.addWidget(QLabel("Speaking speed"))

        self.rate_slider = QSlider(Qt.Horizontal)
        self.rate_slider.setRange(100, 250)
        self.rate_slider.setValue(
            int(self.settings.value("voice_rate", 175))
        )
        layout.addWidget(self.rate_slider)

        self.rate_label = QLabel(str(self.rate_slider.value()))
        layout.addWidget(self.rate_label)
        self.rate_slider.valueChanged.connect(
            lambda value: self.rate_label.setText(str(value))
        )

        layout.addWidget(QLabel("Volume"))

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(
            int(self.settings.value("voice_volume", 100))
        )
        layout.addWidget(self.volume_slider)

        self.volume_label = QLabel(
            f"{self.volume_slider.value()}%"
        )
        layout.addWidget(self.volume_label)
        self.volume_slider.valueChanged.connect(
            lambda value: self.volume_label.setText(f"{value}%")
        )

        preview_row = QHBoxLayout()

        preview_button = QPushButton("Test voice")
        preview_button.clicked.connect(self.preview_voice)
        preview_row.addWidget(preview_button)

        stop_button = QPushButton("Stop speaking")
        stop_button.clicked.connect(self.controller.stop_speaking)
        preview_row.addWidget(stop_button)

        layout.addLayout(preview_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.save_settings)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def preview_voice(self):
        self.apply_voice_settings()
        self.controller.speak(
            "Hello. This is the Zorvex AI voice preview."
        )

    def apply_voice_settings(self):
        self.controller.set_rate(self.rate_slider.value())
        self.controller.set_volume(
            self.volume_slider.value() / 100
        )

        voice_id = self.voice_combo.currentData()

        if voice_id:
            self.controller.set_voice(voice_id)

    def save_settings(self):
        self.apply_voice_settings()

        self.settings.setValue(
            "voice_auto_speak",
            self.auto_speak.isChecked()
        )
        self.settings.setValue(
            "voice_rate",
            self.rate_slider.value()
        )
        self.settings.setValue(
            "voice_volume",
            self.volume_slider.value()
        )

        voice_id = self.voice_combo.currentData()

        if voice_id:
            self.settings.setValue("voice_id", voice_id)

        self.accept()


# ==================================================
# MAIN WINDOW
# ==================================================

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Zorvex AI")
        self.setMinimumSize(1050, 680)
        self.resize(1400, 900)

        self.store = ChatStore()
        self.settings = QSettings("NoltrixGroup", "ZorvexAI")
        self.account_manager = AccountManager(self)

        self.current_chat_id = None
        self.worker = None
        self.workspace = None

        self.current_response = ""
        self.response_card = None
        self.busy = False

        self.typing_timer = None
        self.typing_frame = 0
        self.welcome_widget = None

        self.voice_controller = None
        self.is_listening = False

        self.build_ui()

        # Model selector must be created after the header exists.
        self.model_selector = ModelSelector(self)

        self.account_manager.update_sidebar()
        apply_icons_to_widget(self)

        self.setup_voice()
        self.setup_shortcuts()
        self.refresh_history()
        self.show_welcome()
        self.apply_saved_settings()
        self.check_ollama()

    # ==================================================
    # USER INTERFACE
    # ==================================================

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main = QHBoxLayout(central)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        self.sidebar = QWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(270)

        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(18, 22, 18, 18)
        side.setSpacing(12)

        brand = QLabel("ZORVEX")
        brand.setObjectName("brand")
        side.addWidget(brand)

        brand_subtitle = QLabel("ARTIFICIAL INTELLIGENCE")
        brand_subtitle.setObjectName("brandSubtitle")
        side.addWidget(brand_subtitle)

        side.addSpacing(12)

        self.new_chat_button = AnimatedButton("New conversation")
        self.new_chat_button.setObjectName("newChatButton")
        self.new_chat_button.clicked.connect(self.new_chat)
        side.addWidget(self.new_chat_button)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search conversations...")
        self.search_box.setObjectName("searchBox")
        self.search_box.textChanged.connect(self.refresh_history)
        side.addWidget(self.search_box)

        history_heading = QLabel("YOUR CONVERSATIONS")
        history_heading.setObjectName("sectionHeading")
        side.addWidget(history_heading)

        self.history_scroll = QScrollArea()
        self.history_scroll.setWidgetResizable(True)
        self.history_scroll.setFrameShape(QFrame.NoFrame)
        self.history_scroll.setObjectName("historyScroll")

        self.history_container = QWidget()
        self.history_layout = QVBoxLayout(self.history_container)
        self.history_layout.setContentsMargins(0, 0, 0, 0)
        self.history_layout.setSpacing(5)
        self.history_layout.addStretch()

        self.history_scroll.setWidget(self.history_container)
        side.addWidget(self.history_scroll, 1)

        workspace_heading = QLabel("WORKSPACE")
        workspace_heading.setObjectName("sectionHeading")
        side.addWidget(workspace_heading)

        workspace_buttons = [
            ("AI Control Center", "AI Control Center"),
            ("Projects", "Projects"),
            ("Memory Center", "Memory"),
            ("File Intelligence", "Files"),
            ("Task Monitor", "Tasks"),
            ("Image Studio", "Image Studio"),
            ("Desktop Control", "Desktop Control"),
            ("Settings", "Settings")
        ]

        for label, tab in workspace_buttons:
            button = AnimatedButton(label)
            button.setObjectName("navButton")
            button.clicked.connect(
                lambda checked=False, selected=tab:
                self.open_workspace(selected)
            )
            side.addWidget(button)

        side.addSpacing(8)

        self.account_button = AnimatedButton("My Account")
        self.account_button.setObjectName("navButton")
        self.account_button.clicked.connect(
            self.account_manager.open_account
        )
        side.addWidget(self.account_button)

        self.social_button = AnimatedButton("Social Hub")
        self.social_button.setObjectName("navButton")
        self.social_button.clicked.connect(
            self.account_manager.open_social_hub
        )
        self.social_button.setEnabled(False)
        side.addWidget(self.social_button)

        footer = QLabel("NOLTRIX GROUP  •  ZORVEX AI")
        footer.setObjectName("sidebarFooter")
        side.addWidget(footer)

        main.addWidget(self.sidebar)

        # CHAT AREA

        self.chat_area = QWidget()
        self.chat_area.setObjectName("chatArea")

        chat = QVBoxLayout(self.chat_area)
        chat.setContentsMargins(0, 0, 0, 0)
        chat.setSpacing(0)

        self.header = QWidget()
        self.header.setObjectName("header")

        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(30, 17, 30, 17)

        self.header_title = QLabel("New conversation")
        self.header_title.setObjectName("headerTitle")
        header_layout.addWidget(self.header_title)
        header_layout.addStretch()

        self.clear_button = AnimatedButton("Clear chat")
        self.clear_button.setObjectName("clearChatButton")
        self.clear_button.clicked.connect(
            self.clear_current_conversation
        )
        header_layout.addWidget(self.clear_button)

        self.status_label = QLabel("Connecting...")
        self.status_label.setObjectName("statusLabel")
        header_layout.addWidget(self.status_label)

        chat.addWidget(self.header)

        # CONVERSATION AREA

        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setFrameShape(QFrame.NoFrame)
        self.chat_scroll.setObjectName("chatScroll")
        self.chat_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.chat_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.chat_container = QWidget()
        self.chat_container.setObjectName("chatContainer")

        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(35, 30, 35, 30)
        self.chat_layout.setSpacing(14)
        self.chat_layout.addStretch()

        self.chat_scroll.setWidget(self.chat_container)
        self.chat_scroll.viewport().setObjectName("chatViewport")
        chat.addWidget(self.chat_scroll, 1)

        # COMPOSER

        self.composer_outer = QWidget()
        self.composer_outer.setObjectName("composerOuter")

        composer_layout = QVBoxLayout(self.composer_outer)
        composer_layout.setContentsMargins(35, 15, 35, 12)
        composer_layout.setSpacing(9)

        self.input_frame = QFrame()
        self.input_frame.setObjectName("composerFrame")

        frame_layout = QVBoxLayout(self.input_frame)
        frame_layout.setContentsMargins(16, 12, 16, 12)
        frame_layout.setSpacing(8)

        self.message_input = MessageInput(self.send_message)
        self.message_input.setObjectName("messageInput")
        frame_layout.addWidget(self.message_input)

        controls = QHBoxLayout()

        hint = QLabel(
            "Enter to send · Shift + Enter for a new line"
        )
        hint.setObjectName("composerHint")
        controls.addWidget(hint)
        controls.addStretch()

        self.voice_button = AnimatedButton("Voice")
        self.voice_button.setObjectName("voiceButton")
        self.voice_button.clicked.connect(self.toggle_listening)
        controls.addWidget(self.voice_button)

        self.voice_settings_button = QPushButton("Voice settings")
        self.voice_settings_button.setObjectName("voiceSettingsButton")
        self.voice_settings_button.clicked.connect(
            self.open_voice_settings
        )
        controls.addWidget(self.voice_settings_button)

        self.stop_button = AnimatedButton("Stop")
        self.stop_button.setObjectName("stopButton")
        self.stop_button.clicked.connect(self.stop_generation)
        self.stop_button.hide()
        controls.addWidget(self.stop_button)

        self.send_button = AnimatedButton("Send")
        self.send_button.setObjectName("sendButton")
        self.send_button.clicked.connect(self.send_message)
        controls.addWidget(self.send_button)

        frame_layout.addLayout(controls)
        composer_layout.addWidget(self.input_frame)

        disclaimer = QLabel(
            "Zorvex AI can make mistakes. "
            "Verify important information."
        )
        disclaimer.setObjectName("disclaimer")
        disclaimer.setAlignment(Qt.AlignCenter)
        composer_layout.addWidget(disclaimer)

        chat.addWidget(self.composer_outer)
        main.addWidget(self.chat_area, 1)

    # ==================================================
    # VOICE INITIALIZATION AND CONTROLS
    # ==================================================

    def setup_voice(self):
        try:
            self.voice_controller = VoiceController(self)

            self.voice_controller.status_changed.connect(
                self.on_voice_status_changed
            )
            self.voice_controller.transcription_ready.connect(
                self.on_transcription_ready
            )
            self.voice_controller.error_occurred.connect(
                self.on_voice_error
            )
            self.voice_controller.speaking_changed.connect(
                self.on_speaking_changed
            )

            saved_rate = int(
                self.settings.value("voice_rate", 175)
            )
            saved_volume = int(
                self.settings.value("voice_volume", 100)
            )

            self.voice_controller.set_rate(saved_rate)
            self.voice_controller.set_volume(saved_volume / 100)

            saved_voice = self.settings.value("voice_id", "")

            if saved_voice:
                self.voice_controller.set_voice(saved_voice)

        except Exception as error:
            self.voice_controller = None
            self.status_label.setToolTip(
                f"Voice initialization failed: {error}"
            )

    def toggle_listening(self):
        if not self.voice_controller:
            QMessageBox.warning(
                self,
                "Voice unavailable",
                "The voice controller could not be initialized."
            )
            return

        if self.is_listening:
            self.voice_controller.stop_listening()
            self.voice_button.setText("Voice")
            self.is_listening = False
            return

        if self.busy:
            QMessageBox.information(
                self,
                "AI is responding",
                "Wait for the current response to finish before "
                "starting voice input."
            )
            return

        self.voice_controller.start_listening()
        self.is_listening = True
        self.voice_button.setText("Stop listening")

    def on_voice_status_changed(self, status):
        if status == "Listening...":
            self.status_label.setText("● Listening...")
        elif status == "Ready":
            self.is_listening = False
            self.voice_button.setText("Voice")
            self.status_label.setText("● Local AI ready")
        elif status == "Stopping microphone...":
            self.status_label.setText("● Stopping microphone...")
        else:
            self.status_label.setText(f"● {status}")

    def on_transcription_ready(self, text):
        if not text.strip():
            return

        existing = self.message_input.toPlainText().strip()

        if existing:
            self.message_input.setPlainText(
                existing + " " + text.strip()
            )
        else:
            self.message_input.setPlainText(text.strip())

        self.message_input.setFocus()
        self.status_label.setText(
            "● Voice transcription ready — review before sending"
        )

    def on_voice_error(self, error):
        self.status_label.setText("● Voice error")
        QMessageBox.warning(self, "Voice error", str(error))

    def on_speaking_changed(self, speaking):
        if speaking:
            self.status_label.setText("● Speaking...")
        elif not self.busy and not self.is_listening:
            self.status_label.setText("● Local AI ready")

    def open_voice_settings(self):
        if not self.voice_controller:
            QMessageBox.warning(
                self,
                "Voice unavailable",
                "The voice controller could not be initialized."
            )
            return

        dialog = VoiceSettingsDialog(
            self.voice_controller,
            self.settings,
            self
        )
        dialog.exec()

    def speak_response(self, text):
        if not self.voice_controller:
            return

        auto_speak = self.settings.value(
            "voice_auto_speak", True, type=bool
        )

        if auto_speak and text.strip():
            self.voice_controller.speak(text)

    # ==================================================
    # SHORTCUTS
    # ==================================================

    def setup_shortcuts(self):
        self.shortcut_new = QShortcut(QKeySequence("Ctrl+N"), self)
        self.shortcut_new.activated.connect(self.new_chat)

        self.shortcut_clear = QShortcut(
            QKeySequence("Ctrl+Shift+Backspace"), self
        )
        self.shortcut_clear.activated.connect(
            self.clear_current_conversation
        )

        self.shortcut_regenerate = QShortcut(
            QKeySequence("Ctrl+R"), self
        )
        self.shortcut_regenerate.activated.connect(
            self.regenerate_last_response
        )

        self.shortcut_focus = QShortcut(QKeySequence("Ctrl+L"), self)
        self.shortcut_focus.activated.connect(
            self.message_input.setFocus
        )

    # ==================================================
    # WORKSPACE AND SETTINGS
    # ==================================================

    def open_workspace(self, tab):
        if tab == "Desktop Control":
            dialog = GestureSettingsDialog(self)
            dialog.exec()
            return

        if tab == "Settings":
            dialog = SettingsDialog(
                self.settings,
                self.apply_saved_settings,
                self
            )
            dialog.exec()
            return

        if self.workspace is None:
            self.workspace = WorkspaceHub(self, tab)
        else:
            for index in range(self.workspace.tabs.count()):
                if self.workspace.tabs.tabText(index) == tab:
                    self.workspace.tabs.setCurrentIndex(index)
                    break

        self.workspace.show()
        AnimationManager.fade_in(self.workspace, duration=300)
        self.workspace.raise_()
        self.workspace.activateWindow()

    # ==================================================
    # SETTINGS AND THEMES
    # ==================================================

    def apply_saved_settings(self):
        theme = self.settings.value("theme", "Dark")
        accent_name = self.settings.value("accent", "Purple")
        font_size = int(self.settings.value("font_size", 10))

        accents = {
            "Purple": "#8b5cf6",
            "Blue": "#3b82f6",
            "Cyan": "#06b6d4",
            "Green": "#22c55e",
            "Orange": "#f97316",
            "Red": "#ef4444"
        }

        accent = accents.get(accent_name, "#8b5cf6")

        if theme == "Light":
            background = "#f5f6fa"
            sidebar = "#ffffff"
            surface = "#ffffff"
            user_surface = "#ece9ff"
            text = "#202331"
            muted = "#818797"
            border = "#e5e7ed"
            hover = "#f0efff"
        else:
            background = "#15161b"
            sidebar = "#1b1c22"
            surface = "#202129"
            user_surface = "#302b43"
            text = "#f0f0f5"
            muted = "#9295a5"
            border = "#30313c"
            hover = "#292a34"

        self.setStyleSheet(f"""
        QMainWindow {{
            background-color: {background};
            color: {text};
        }}

        QWidget {{
            color: {text};
            font-size: {font_size}pt;
        }}

        QWidget#sidebar {{
            background-color: {sidebar};
            border-right: 1px solid {border};
        }}

        QLabel#brand {{
            color: {accent};
            font-size: 23pt;
            font-weight: 800;
            letter-spacing: 2px;
        }}

        QLabel#brandSubtitle,
        QLabel#sidebarFooter {{
            color: {muted};
            font-size: 8pt;
        }}

        QLabel#sectionHeading {{
            color: {muted};
            font-size: 8pt;
            font-weight: bold;
            padding-top: 8px;
        }}

        QWidget#chatArea,
        QWidget#chatContainer,
        QWidget#chatViewport,
        QWidget#composerOuter {{
            background-color: {background};
        }}

        QScrollArea#chatScroll {{
            background-color: {background};
            border: none;
        }}

        QScrollArea#chatScroll QWidget#qt_scrollarea_viewport {{
            background-color: {background};
            border: none;
        }}

        QScrollArea#historyScroll {{
            background-color: transparent;
            border: none;
        }}

        QWidget#header {{
            background-color: {sidebar};
            border-bottom: 1px solid {border};
        }}

        QLabel#headerTitle {{
            font-size: 12pt;
            font-weight: bold;
        }}

        QLabel#statusLabel {{
            color: {accent};
            font-size: 9pt;
            font-weight: bold;
        }}

        QComboBox#modelSelector {{
            background-color: {surface};
            color: {text};
            border: 1px solid {border};
            border-radius: 8px;
            padding: 8px 10px;
            min-width: 150px;
        }}

        QComboBox#modelSelector:hover {{
            border: 1px solid {accent};
        }}

        QComboBox#modelSelector QAbstractItemView {{
            background-color: {surface};
            color: {text};
            selection-background-color: {accent};
            selection-color: white;
            border: 1px solid {border};
        }}

        QPushButton#modelRefreshButton {{
            background-color: {hover};
            color: {text};
            border: 1px solid {border};
            border-radius: 8px;
            padding: 8px 10px;
        }}

        QPushButton#modelRefreshButton:hover {{
            border: 1px solid {accent};
        }}

        QPushButton {{
            border: none;
            border-radius: 9px;
            padding: 9px 12px;
        }}

        QPushButton#newChatButton,
        QPushButton#sendButton {{
            background-color: {accent};
            color: white;
            font-weight: bold;
            padding: 11px 16px;
        }}

        QPushButton#newChatButton:hover,
        QPushButton#sendButton:hover {{
            background-color: {accent};
            border: 1px solid white;
        }}

        QPushButton#navButton,
        QPushButton#historyButton {{
            background-color: transparent;
            color: {text};
            text-align: left;
            padding: 10px;
        }}

        QPushButton#navButton:hover,
        QPushButton#historyButton:hover {{
            background-color: {hover};
        }}

        QPushButton#deleteChatButton,
        QPushButton#messageDeleteButton {{
            background-color: transparent;
            color: {muted};
            font-size: 14pt;
        }}

        QPushButton#deleteChatButton:hover,
        QPushButton#messageDeleteButton:hover {{
            background-color: #6b252b;
            color: white;
        }}

        QLineEdit {{
            background-color: {background};
            color: {text};
            border: 1px solid {border};
            border-radius: 9px;
            padding: 11px;
        }}

        QLineEdit:focus {{
            border: 1px solid {accent};
        }}

        QScrollArea {{
            border: none;
            background-color: {background};
        }}

        QFrame#userMessageCard {{
            background-color: {user_surface};
            border: 1px solid {border};
            border-radius: 15px;
        }}

        QFrame#assistantMessageCard {{
            background-color: {surface};
            border: 1px solid {border};
            border-radius: 15px;
        }}

        QLabel#messageName {{
            color: {accent};
            font-weight: bold;
        }}

        QTextBrowser#messageBody {{
            background-color: transparent;
            border: none;
            color: {text};
            selection-background-color: {accent};
        }}

        QTextBrowser#messageBody QWidget {{
            background-color: transparent;
        }}

        QLabel#messageTimestamp {{
            color: {muted};
            font-size: 8pt;
        }}

        QPushButton#messageActionButton {{
            background-color: {hover};
            color: {muted};
            padding: 5px 8px;
            font-size: 8pt;
        }}

        QPushButton#messageActionButton:hover {{
            color: {accent};
        }}

        QFrame#composerFrame {{
            background-color: {surface};
            border: 1px solid {border};
            border-radius: 16px;
        }}

        QTextEdit#messageInput {{
            background-color: transparent;
            border: none;
            color: {text};
            padding: 5px;
        }}

        QLabel#composerHint,
        QLabel#disclaimer {{
            color: {muted};
            font-size: 8pt;
        }}

        QPushButton#voiceButton,
        QPushButton#clearChatButton,
        QPushButton#voiceSettingsButton {{
            background-color: {hover};
            color: {text};
            padding: 10px 15px;
        }}

        QPushButton#stopButton {{
            background-color: #a9323e;
            color: white;
            font-weight: bold;
            padding: 10px 18px;
        }}

        QLabel#welcomeTitle {{
            font-size: 29pt;
            font-weight: bold;
            color: {accent};
        }}

        QLabel#welcomeSubtitle {{
            color: {muted};
            font-size: 12pt;
        }}

        QPushButton#suggestionButton {{
            background-color: {surface};
            color: {text};
            border: 1px solid {border};
            border-radius: 12px;
            padding: 13px;
            text-align: left;
        }}

        QPushButton#suggestionButton:hover {{
            border: 1px solid {accent};
            background-color: {hover};
        }}
        """)

        def set_widget_background(widget, color, fill=True):
            if widget is None:
                return

            palette = widget.palette()
            qcolor = QColor(color)

            palette.setColor(QPalette.ColorRole.Window, qcolor)
            palette.setColor(QPalette.ColorRole.Base, qcolor)
            palette.setColor(QPalette.ColorRole.AlternateBase, qcolor)

            widget.setPalette(palette)
            widget.setAutoFillBackground(fill)
            widget.setAttribute(
                Qt.WidgetAttribute.WA_StyledBackground,
                True
            )
            widget.setStyleSheet(
                f"background-color: {color};"
            )

        set_widget_background(self.chat_area, background)
        set_widget_background(self.chat_scroll, background)
        set_widget_background(self.chat_scroll.viewport(), background)
        set_widget_background(self.chat_container, background)
        set_widget_background(self.composer_outer, background)

        for browser in self.chat_container.findChildren(QTextBrowser):
            browser.setAutoFillBackground(False)
            browser.setAttribute(
                Qt.WidgetAttribute.WA_TranslucentBackground,
                True
            )

            browser_palette = browser.palette()
            browser_palette.setColor(
                QPalette.ColorRole.Base,
                QColor(0, 0, 0, 0)
            )
            browser_palette.setColor(
                QPalette.ColorRole.Window,
                QColor(0, 0, 0, 0)
            )
            browser.setPalette(browser_palette)

            browser.setStyleSheet(f"""
                QTextBrowser {{
                    background-color: transparent;
                    color: {text};
                    border: none;
                }}
            """)

            browser.viewport().setAutoFillBackground(False)
            browser.viewport().setAttribute(
                Qt.WidgetAttribute.WA_TranslucentBackground,
                True
            )

            viewport_palette = browser.viewport().palette()
            viewport_palette.setColor(
                QPalette.ColorRole.Base,
                QColor(0, 0, 0, 0)
            )
            viewport_palette.setColor(
                QPalette.ColorRole.Window,
                QColor(0, 0, 0, 0)
            )
            browser.viewport().setPalette(viewport_palette)
            browser.viewport().setStyleSheet(
                "background-color: transparent;"
            )

        app = QApplication.instance()

        if app:
            app.setFont(QFont(app.font().family(), font_size))

        for widget in (
            self.chat_area,
            self.chat_scroll,
            self.chat_scroll.viewport(),
            self.chat_container,
            self.composer_outer
        ):
            widget.update()
            widget.repaint()

        self.update()

    # ==================================================
    # OLLAMA AND MODEL SELECTION
    # ==================================================

    def get_models(self):
        try:
            return self.model_selector.manager.get_model_names()
        except Exception:
            return []

    def check_ollama(self):
        self.model_selector.refresh()

    def get_selected_model(self):
        return self.model_selector.get_selected_model()

    # ==================================================
    # CONVERSATIONS
    # ==================================================

    def new_chat(self):
        if self.busy:
            return

        self.current_chat_id = self.store.create_conversation()
        self.header_title.setText("New conversation")
        self.clear_chat_view()
        self.show_welcome()
        self.refresh_history()
        self.message_input.setFocus()

    def refresh_history(self):
        search = (
            self.search_box.text().strip()
            if hasattr(self, "search_box")
            else ""
        )

        conversations = self.store.get_conversations(search)

        while self.history_layout.count() > 1:
            item = self.history_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        for conversation in conversations:
            chat_id = conversation["id"]
            title = conversation["title"] or "New conversation"

            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(3)

            button = AnimatedButton(title)
            button.setObjectName("historyButton")
            button.setToolTip(title)
            button.clicked.connect(
                lambda checked=False, cid=chat_id:
                self.open_conversation(cid)
            )
            row_layout.addWidget(button, 1)

            delete = AnimatedButton("×")
            delete.setObjectName("deleteChatButton")
            delete.setFixedWidth(30)
            delete.clicked.connect(
                lambda checked=False, cid=chat_id:
                self.delete_conversation(cid)
            )
            row_layout.addWidget(delete)

            apply_icons_to_widget(row)
            self.history_layout.insertWidget(
                self.history_layout.count() - 1,
                row
            )

    def open_conversation(self, chat_id):
        if self.busy:
            return

        self.current_chat_id = chat_id
        conversation = self.store.get_conversation(chat_id)

        if conversation:
            self.header_title.setText(
                conversation.get("title", "Conversation")
            )

        self.clear_chat_view()
        messages = self.store.get_messages(chat_id)

        if not messages:
            self.show_welcome()
            return

        for message in messages:
            self.add_message_widget(
                message["role"],
                message["content"],
                message.get("created_at", ""),
                message.get("id")
            )

        self.scroll_to_bottom()

    def delete_conversation(self, chat_id):
        if self.busy:
            return

        answer = QMessageBox.question(
            self,
            "Delete conversation",
            "Permanently delete this conversation and its messages?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        self.store.delete_conversation(chat_id)

        if self.current_chat_id == chat_id:
            self.current_chat_id = None
            self.header_title.setText("New conversation")
            self.clear_chat_view()
            self.show_welcome()

        self.refresh_history()

    def clear_current_conversation(self):
        if self.busy:
            QMessageBox.information(
                self,
                "Generation in progress",
                "Stop the current response before clearing this conversation."
            )
            return

        if self.current_chat_id is None:
            self.clear_chat_view()
            self.show_welcome()
            return

        answer = QMessageBox.question(
            self,
            "Clear conversation",
            "Delete all messages in this conversation? "
            "The conversation will remain in your history.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        self.store.clear_conversation(self.current_chat_id)
        self.clear_chat_view()
        self.show_welcome()
        self.refresh_history()

    # ==================================================
    # CHAT DISPLAY
    # ==================================================

    def clear_chat_view(self):
        while self.chat_layout.count():
            item = self.chat_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self.welcome_widget = None
        self.response_card = None
        self.chat_layout.addStretch()

    def show_welcome(self):
        self.welcome_widget = QWidget()
        self.welcome_widget.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        layout = QVBoxLayout(self.welcome_widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.addStretch()

        title = QLabel("Zorvex AI")
        title.setObjectName("welcomeTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(
            "Your intelligent workspace.\n"
            "What would you like to work on today?"
        )
        subtitle.setObjectName("welcomeSubtitle")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        layout.addSpacing(24)

        suggestions = [
            "Explain a difficult topic",
            "Help me write something",
            "Generate Python code",
            "Plan a new project"
        ]

        for suggestion in suggestions:
            button = AnimatedButton(suggestion)
            button.setObjectName("suggestionButton")
            button.clicked.connect(
                lambda checked=False, prompt=suggestion:
                self.use_suggestion(prompt)
            )
            layout.addWidget(button)

        layout.addStretch()

        self.chat_layout.insertWidget(
            self.chat_layout.count() - 1,
            self.welcome_widget
        )

        AnimationManager.fade_in(
            self.welcome_widget,
            duration=450
        )

    def use_suggestion(self, prompt):
        self.message_input.setPlainText(prompt)
        self.message_input.setFocus()
        self.send_message()

    def add_message_widget(
        self, role, content, timestamp="", message_id=None
    ):
        show_timestamp = self.settings.value(
            "timestamps", True, type=bool
        )

        callbacks = {}

        if message_id is not None:
            callbacks = {
                "edit": lambda mid=message_id:
                self.edit_message(mid),

                "regenerate": lambda mid=message_id:
                self.regenerate_from_message(mid),

                "delete": lambda mid=message_id:
                self.delete_message(mid)
            }

        card = MessageCard(
            role,
            content,
            timestamp if show_timestamp else "",
            callbacks
        )

        if self.welcome_widget:
            self.welcome_widget.deleteLater()
            self.welcome_widget = None

        self.chat_layout.insertWidget(
            self.chat_layout.count() - 1,
            card
        )

        self.apply_message_browser_theme(card)

        return card

    def apply_message_browser_theme(self, card):
        theme = self.settings.value("theme", "Dark")

        if theme == "Light":
            text = "#202331"
        else:
            text = "#f0f0f5"

        browser = card.body
        browser.setAutoFillBackground(False)
        browser.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True
        )

        palette = browser.palette()
        palette.setColor(
            QPalette.ColorRole.Base,
            QColor(0, 0, 0, 0)
        )
        palette.setColor(
            QPalette.ColorRole.Window,
            QColor(0, 0, 0, 0)
        )
        browser.setPalette(palette)

        browser.setStyleSheet(f"""
            QTextBrowser {{
                background-color: transparent;
                color: {text};
                border: none;
            }}
        """)

        browser.viewport().setAutoFillBackground(False)
        browser.viewport().setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True
        )

        viewport_palette = browser.viewport().palette()
        viewport_palette.setColor(
            QPalette.ColorRole.Base,
            QColor(0, 0, 0, 0)
        )
        viewport_palette.setColor(
            QPalette.ColorRole.Window,
            QColor(0, 0, 0, 0)
        )
        browser.viewport().setPalette(viewport_palette)
        browser.viewport().setStyleSheet(
            "background-color: transparent;"
        )

    def reload_current_conversation(self):
        if self.current_chat_id is None:
            return

        self.clear_chat_view()
        messages = self.store.get_messages(self.current_chat_id)

        if not messages:
            self.show_welcome()
            return

        for message in messages:
            self.add_message_widget(
                message["role"],
                message["content"],
                message.get("created_at", ""),
                message.get("id")
            )

        self.scroll_to_bottom()

    def scroll_to_bottom(self):
        bar = self.chat_scroll.verticalScrollBar()
        QTimer.singleShot(
            80,
            lambda: bar.setValue(bar.maximum())
        )

    # ==================================================
    # MESSAGE ACTIONS
    # ==================================================

    def edit_message(self, message_id):
        if self.busy or self.current_chat_id is None:
            return

        messages = self.store.get_messages(self.current_chat_id)

        selected = next(
            (
                message for message in messages
                if message["id"] == message_id
            ),
            None
        )

        if not selected or selected["role"] != "user":
            return

        new_text, accepted = QInputDialog.getMultiLineText(
            self,
            "Edit your message",
            "Update your message:",
            selected["content"]
        )

        new_text = new_text.strip()

        if not accepted or not new_text:
            return

        self.store.update_message(message_id, new_text)
        self.store.delete_messages_after(
            self.current_chat_id, message_id
        )

        self.reload_current_conversation()
        self.start_generation()

    def delete_message(self, message_id):
        if self.busy:
            return

        answer = QMessageBox.question(
            self,
            "Delete message",
            "Delete this message?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        self.store.delete_message(message_id)
        self.reload_current_conversation()

    def regenerate_from_message(self, message_id):
        if self.busy or self.current_chat_id is None:
            return

        messages = self.store.get_messages(self.current_chat_id)

        selected = next(
            (
                message for message in messages
                if message["id"] == message_id
            ),
            None
        )

        if not selected or selected["role"] != "assistant":
            return

        self.store.delete_messages_after(
            self.current_chat_id,
            message_id - 1
        )

        self.reload_current_conversation()
        self.start_generation()

    def regenerate_last_response(self):
        if self.busy or self.current_chat_id is None:
            return

        messages = self.store.get_messages(self.current_chat_id)

        assistant_messages = [
            message for message in messages
            if message["role"] == "assistant"
        ]

        if assistant_messages:
            self.regenerate_from_message(
                assistant_messages[-1]["id"]
            )

    # ==================================================
    # AI CONTEXT
    # ==================================================

    def build_ai_context(self, chat_id):
        messages = []

        system_prompt = (
            "You are Zorvex AI, a helpful and capable "
            "local AI assistant developed by Noltrix Group. "
            "Be clear, accurate, and honest. "
            "Use Markdown formatting when useful. "
            "If you do not know something, say so. "
            "Never claim to have performed an action "
            "that you have not performed."
        )

        try:
            from app.ui.dialogs.workspace_hub import WorkspaceDB

            with WorkspaceDB().connect() as db:
                memories = db.execute("""
                    SELECT title, content
                    FROM memories
                    ORDER BY id DESC
                    LIMIT 12
                """).fetchall()

            if memories:
                memory_text = "\n".join(
                    f"- {memory['title']}: {memory['content']}"
                    for memory in memories
                )

                system_prompt += (
                    "\n\nRelevant saved workspace memories:\n"
                    + memory_text
                )

        except Exception:
            pass

        messages.append({
            "role": "system",
            "content": system_prompt
        })

        history = self.store.get_messages(chat_id)

        for message in history[-20:]:
            if message["role"] in ("user", "assistant"):
                messages.append({
                    "role": message["role"],
                    "content": message["content"]
                })

        return messages

    # ==================================================
    # SEND AND GENERATE
    # ==================================================

    def send_message(self):
        if self.busy:
            return

        text = self.message_input.toPlainText().strip()

        if not text:
            return

        model = self.get_selected_model()

        if not model:
            QMessageBox.warning(
                self,
                "Ollama unavailable",
                "Zorvex AI could not find an installed local model.\n\n"
                "Open Ollama and try again."
            )
            self.check_ollama()
            return

        if self.current_chat_id is None:
            self.current_chat_id = self.store.create_conversation(
                text[:40]
            )
            self.header_title.setText(text[:40])
        else:
            conversation = self.store.get_conversation(
                self.current_chat_id
            )

            if (
                conversation
                and conversation.get("title") == "New conversation"
            ):
                self.store.update_conversation_title(
                    self.current_chat_id,
                    text[:40]
                )
                self.header_title.setText(text[:40])

        chat_id = self.current_chat_id

        self.store.add_message(chat_id, "user", text)
        self.message_input.clear()

        self.reload_current_conversation()
        self.refresh_history()
        self.start_generation()

    def start_generation(self):
        if self.busy or self.current_chat_id is None:
            return

        model = self.get_selected_model()

        if not model:
            QMessageBox.warning(
                self,
                "Ollama unavailable",
                "No installed Ollama model was found."
            )
            self.check_ollama()
            return

        context = self.build_ai_context(self.current_chat_id)
        self.current_response = ""

        self.response_card = self.add_message_widget(
            "assistant",
            "Zorvex AI is thinking..."
        )

        self.busy = True

        self.send_button.setEnabled(False)
        self.message_input.setEnabled(False)
        self.voice_button.setEnabled(False)
        self.stop_button.show()

        self.status_label.setText(f"● Generating with {model}")
        self.start_typing_indicator()

        self.worker = OllamaWorker(model, context)

        self.worker.chunk_received.connect(self.receive_chunk)
        self.worker.completed.connect(self.finish_response)
        self.worker.failed.connect(self.handle_error)
        self.worker.stopped.connect(self.handle_stopped)
        self.worker.finished.connect(self.worker_thread_finished)

        self.worker.start()

    # ==================================================
    # TYPING INDICATOR
    # ==================================================

    def start_typing_indicator(self):
        self.typing_frame = 0
        self.typing_timer = QTimer(self)
        self.typing_timer.timeout.connect(
            self.update_typing_indicator
        )
        self.typing_timer.start(450)

    def update_typing_indicator(self):
        if not self.busy or not self.response_card:
            return

        if self.current_response:
            return

        self.typing_frame = (self.typing_frame + 1) % 4
        dots = "." * self.typing_frame

        self.response_card.update_content(
            f"**Zorvex AI is thinking{dots}**"
        )

    def stop_typing_indicator(self):
        if self.typing_timer:
            self.typing_timer.stop()
            self.typing_timer.deleteLater()
            self.typing_timer = None

    # ==================================================
    # STREAMING AND RESPONSE HANDLING
    # ==================================================

    def receive_chunk(self, chunk):
        if not self.response_card:
            return

        self.stop_typing_indicator()
        self.current_response += chunk

        self.response_card.update_content(self.current_response)
        self.scroll_to_bottom()

    def finish_response(self, response):
        final_response = response.strip()

        if not final_response:
            final_response = (
                "(The model returned an empty response.)"
            )

        if self.current_chat_id is not None:
            self.store.add_message(
                self.current_chat_id,
                "assistant",
                final_response
            )

        if self.response_card:
            self.response_card.update_content(final_response)

        self.finish_generation()
        self.check_ollama()
        self.refresh_history()
        self.scroll_to_bottom()

        self.speak_response(final_response)

    def handle_stopped(self, partial_response):
        partial_response = partial_response.strip()

        if partial_response and self.current_chat_id is not None:
            stopped_text = (
                partial_response + "\n\n*(Generation stopped.)*"
            )

            self.store.add_message(
                self.current_chat_id,
                "assistant",
                stopped_text
            )

            if self.response_card:
                self.response_card.update_content(stopped_text)

        elif self.response_card:
            self.response_card.update_content("Generation stopped.")

        self.finish_generation()
        self.refresh_history()
        self.scroll_to_bottom()

    def handle_error(self, error):
        error_message = (
            "Zorvex AI could not generate a response.\n\n"
            "Ollama error:\n" + error
        )

        if self.response_card:
            self.response_card.update_content(error_message)

        if self.current_chat_id is not None:
            self.store.add_message(
                self.current_chat_id,
                "assistant",
                error_message
            )

        self.finish_generation()
        self.check_ollama()
        self.refresh_history()

    def stop_generation(self):
        if not self.busy or not self.worker:
            return

        self.stop_button.setEnabled(False)
        self.status_label.setText("● Stopping response...")
        self.worker.stop()

    def finish_generation(self):
        self.stop_typing_indicator()

        self.busy = False

        self.send_button.setEnabled(True)
        self.message_input.setEnabled(True)
        self.voice_button.setEnabled(True)

        self.stop_button.hide()
        self.stop_button.setEnabled(True)

        self.message_input.setFocus()
        self.status_label.setText("● Local AI ready")
        self.response_card = None

    def worker_thread_finished(self):
        self.worker = None

    # ==================================================
    # CLOSE
    # ==================================================

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(
                self,
                "AI response running",
                "Please stop or wait for the current AI "
                "response before closing Zorvex AI."
            )
            event.ignore()
            return

        if self.voice_controller:
            try:
                self.voice_controller.stop_listening()
                self.voice_controller.stop_speaking()
            except Exception:
                pass

        event.accept()
