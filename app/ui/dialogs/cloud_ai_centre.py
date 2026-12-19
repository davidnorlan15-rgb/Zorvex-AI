
from PySide6.QtCore import QThread, Signal

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QFrame,
)

from app.core.ai.cloud_provider_manager import (
    CloudProviderManager,
    CloudProviderError,
)


class ProviderWorker(QThread):
    completed = Signal(str, list)
    failed = Signal(str, str)

    def __init__(self, manager, provider):
        super().__init__()
        self.manager = manager
        self.provider = provider

    def run(self):
        try:
            models = self.manager.test_connection(
                self.provider
            )

            self.completed.emit(
                self.provider,
                models
            )

        except Exception as error:
            self.failed.emit(
                self.provider,
                str(error)
            )


class CloudAICentre(QDialog):

    def __init__(self, parent=None, manager=None):
        super().__init__(parent)

        self.manager = manager or CloudProviderManager()
        self.worker = None

        self.setWindowTitle(
            "Zorvex AI · Cloud AI Centre"
        )

        self.setMinimumSize(760, 580)
        self.resize(900, 650)

        self.build_ui()
        self.apply_theme()
        self.provider_changed()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        title = QLabel("Cloud AI Centre")
        title.setObjectName("title")
        root.addWidget(title)

        subtitle = QLabel(
            "Connect external AI providers and discover "
            "their available models."
        )
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        self.provider = QComboBox()
        self.provider.addItems([
            "OpenAI",
            "Google Gemini",
            "Anthropic",
        ])

        self.provider.currentTextChanged.connect(
            self.provider_changed
        )

        root.addWidget(QLabel("AI provider"))
        root.addWidget(self.provider)

        card = QFrame()
        card.setObjectName("providerCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(12)

        self.provider_title = QLabel()
        self.provider_title.setObjectName(
            "providerTitle"
        )
        card_layout.addWidget(self.provider_title)

        self.provider_description = QLabel()
        self.provider_description.setObjectName("muted")
        self.provider_description.setWordWrap(True)
        card_layout.addWidget(
            self.provider_description
        )

        card_layout.addWidget(QLabel("API key"))

        self.key_input = QLineEdit()
        self.key_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.key_input.setPlaceholderText(
            "Paste your API key"
        )
        card_layout.addWidget(self.key_input)

        buttons = QHBoxLayout()

        self.test_button = QPushButton(
            "Test connection"
        )
        self.test_button.clicked.connect(
            self.test_connection
        )
        buttons.addWidget(self.test_button)

        self.clear_button = QPushButton("Clear key")
        self.clear_button.clicked.connect(
            self.clear_key
        )
        buttons.addWidget(self.clear_button)

        card_layout.addLayout(buttons)

        self.status = QLabel("No provider connected.")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        card_layout.addWidget(self.status)

        root.addWidget(card)

        root.addWidget(
            QLabel("Available provider models")
        )

        self.models = QListWidget()
        self.models.setMinimumHeight(190)
        root.addWidget(self.models, 1)

        footer = QHBoxLayout()
        footer.addStretch()

        close = QPushButton("Close")
        close.clicked.connect(self.close)
        footer.addWidget(close)

        root.addLayout(footer)

    def apply_theme(self):
        self.setStyleSheet("""
            QDialog {
                background: #0A1220;
                color: #EAF2FF;
                font-family: "Segoe UI";
            }

            QLabel {
                color: #EAF2FF;
            }

            QLabel#title {
                color: #58AFFF;
                font-size: 25px;
                font-weight: 800;
            }

            QLabel#muted {
                color: #91A8C4;
            }

            QLabel#providerTitle {
                color: #62B5FF;
                font-size: 18px;
                font-weight: 800;
            }

            QLabel#status {
                color: #75C4FF;
                font-weight: 700;
            }

            QFrame#providerCard {
                background: #111F34;
                border: 1px solid #294968;
                border-radius: 12px;
            }

            QLineEdit, QComboBox {
                background: #172A43;
                color: #EDF5FF;
                border: 1px solid #315779;
                border-radius: 8px;
                padding: 10px;
            }

            QListWidget {
                background: #111F34;
                color: #EAF2FF;
                border: 1px solid #294968;
                border-radius: 9px;
                padding: 8px;
            }

            QListWidget::item {
                padding: 8px;
            }

            QPushButton {
                background: #1D3C5D;
                color: white;
                border: 1px solid #3B6F9D;
                border-radius: 8px;
                padding: 10px 14px;
                font-weight: 700;
            }

            QPushButton:hover {
                background: #285987;
                border-color: #66B8FF;
            }

            QPushButton:disabled {
                color: #71839A;
                background: #182538;
            }
        """)

    def provider_changed(self):
        provider = self.provider.currentText()

        descriptions = {
            "OpenAI": (
                "Connect GPT models using an OpenAI API key."
            ),
            "Google Gemini": (
                "Connect Gemini models using a Google AI API key."
            ),
            "Anthropic": (
                "Connect Claude models using an Anthropic API key."
            ),
        }

        self.provider_title.setText(provider)

        self.provider_description.setText(
            descriptions.get(provider, "")
        )

        self.key_input.clear()
        self.models.clear()

        if self.manager.has_key(provider):
            self.status.setText(
                "API key is available in this session."
            )
        else:
            self.status.setText(
                "Not connected. Enter your provider API key."
            )

        cached = self.manager.get_models(provider)

        for name in cached:
            self.models.addItem(name)

    def test_connection(self):
        provider = self.provider.currentText()
        key = self.key_input.text().strip()

        if key:
            try:
                self.manager.set_key(provider, key)

            except CloudProviderError as error:
                QMessageBox.warning(
                    self,
                    "Invalid key",
                    str(error)
                )
                return

        if not self.manager.has_key(provider):
            QMessageBox.information(
                self,
                "API key required",
                "Enter an API key for this provider first.",
            )
            return

        if self.worker and self.worker.isRunning():
            return

        self.test_button.setEnabled(False)
        self.status.setText(
            "Testing provider connection..."
        )
        self.models.clear()

        self.worker = ProviderWorker(
            self.manager,
            provider
        )

        self.worker.completed.connect(
            self.connection_completed
        )

        self.worker.failed.connect(
            self.connection_failed
        )

        self.worker.start()

    def connection_completed(self, provider, models):
        self.test_button.setEnabled(True)

        self.manager.set_models(provider, models)

        self.models.clear()

        for name in models:
            self.models.addItem(name)

        if models:
            self.status.setText(
                f"Connection successful. "
                f"{len(models)} models returned by {provider}."
            )
        else:
            self.status.setText(
                "Connected, but no available models were returned."
            )

    def connection_failed(self, provider, error):
        self.test_button.setEnabled(True)

        self.status.setText(
            f"Connection failed: {error}"
        )

    def clear_key(self):
        provider = self.provider.currentText()

        self.manager.clear_key(provider)

        self.key_input.clear()
        self.models.clear()

        self.status.setText(
            "API key and cached models cleared from this session."
        )

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.wait()

        super().closeEvent(event)
