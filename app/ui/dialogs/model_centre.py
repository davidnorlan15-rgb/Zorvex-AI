
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QListWidget, QListWidgetItem,
    QComboBox, QProgressBar, QMessageBox, QTextEdit,
    QFrame, QSizePolicy
)

from app.core.ai.model_manager import OllamaModelManager, OllamaError


# 55 catalogue entries, grouped by primary use.
MODEL_DATA = [
    # General conversation: 12
    ("qwen3:0.6b", "General conversation", "Very lightweight general assistant."),
    ("qwen3:1.7b", "General conversation", "Compact general-purpose assistant."),
    ("qwen3:4b", "General conversation", "Balanced general assistant."),
    ("qwen3:8b", "General conversation", "Larger general-purpose assistant."),
    ("qwen2.5:1.5b", "General conversation", "Compact multilingual assistant."),
    ("qwen2.5:3b", "General conversation", "Your currently installed model family."),
    ("qwen2.5:7b", "General conversation", "General chat and instruction following."),
    ("llama3.2:1b", "General conversation", "Small general-purpose model."),
    ("llama3.2:3b", "General conversation", "Compact general-purpose model."),
    ("llama3.1:8b", "General conversation", "General assistant with a larger context."),
    ("gemma3:1b", "General conversation", "Lightweight Google model."),
    ("mistral:7b", "General conversation", "General-purpose Mistral model."),

    # Coding: 10
    ("qwen2.5-coder:0.5b", "Coding", "Small code assistant."),
    ("qwen2.5-coder:1.5b", "Coding", "Compact coding assistant."),
    ("qwen2.5-coder:3b", "Coding", "Coding and code explanation."),
    ("qwen2.5-coder:7b", "Coding", "More capable coding model."),
    ("qwen2.5-coder:14b", "Coding", "Larger coding model."),
    ("deepseek-coder:1.3b", "Coding", "Compact code generation model."),
    ("deepseek-coder:6.7b", "Coding", "Code generation and reasoning."),
    ("codellama:7b", "Coding", "Code generation and explanation."),
    ("codellama:13b", "Coding", "Larger Code Llama model."),
    ("granite-code:8b", "Coding", "IBM Granite coding model."),

    # Reasoning: 9
    ("deepseek-r1:1.5b", "Reasoning", "Compact reasoning model."),
    ("deepseek-r1:7b", "Reasoning", "Reasoning and problem solving."),
    ("deepseek-r1:8b", "Reasoning", "Reasoning model variant."),
    ("deepseek-r1:14b", "Reasoning", "Larger reasoning model."),
    ("deepseek-r1:32b", "Reasoning", "Large reasoning model."),
    ("phi4:14b", "Reasoning", "Microsoft reasoning-focused model."),
    ("phi4-mini", "Reasoning", "Compact Phi reasoning model."),
    ("phi4-mini-reasoning", "Reasoning", "Compact reasoning variant."),
    ("magistral:24b", "Reasoning", "Reasoning-focused model."),

    # Writing and creativity: 7
    ("mistral-nemo:12b", "Writing and creativity", "Writing and general assistance."),
    ("gemma2:2b", "Writing and creativity", "Compact writing assistant."),
    ("gemma2:9b", "Writing and creativity", "Writing and instruction following."),
    ("dolphin3:8b", "Writing and creativity", "Conversational assistant."),
    ("aya-expanse:8b", "Writing and creativity", "Multilingual generation."),
    ("solar:10.7b", "Writing and creativity", "General writing and reasoning."),
    ("command-r:35b", "Writing and creativity", "Long-form language tasks."),

    # Vision: 6
    ("gemma3:4b", "Vision", "Image and text understanding."),
    ("gemma3:12b", "Vision", "Larger multimodal model."),
    ("qwen2.5vl:3b", "Vision", "Image understanding."),
    ("qwen2.5vl:7b", "Vision", "Vision-language assistant."),
    ("llava:7b", "Vision", "Visual question answering."),
    ("minicpm-v:8b", "Vision", "Multimodal image understanding."),

    # Research and knowledge: 5
    ("qwen3:14b", "Research and knowledge", "Knowledge and analysis."),
    ("qwen3:30b", "Research and knowledge", "Larger knowledge model."),
    ("llama3.3:70b", "Research and knowledge", "Large language model."),
    ("granite3.3:8b", "Research and knowledge", "Instruction and knowledge tasks."),
    ("gpt-oss:20b", "Research and knowledge", "Open-weight reasoning model."),

    # Translation and languages: 3
    ("aya:8b", "Translation and languages", "Multilingual language model."),
    ("qwen2:7b", "Translation and languages", "Multilingual assistant."),
    ("qwen2.5:14b", "Translation and languages", "Multilingual generation."),

    # Audio and speech: 3
    ("gemma3n:e2b", "Audio and speech", "Efficient multimodal model."),
    ("gemma3n:e4b", "Audio and speech", "Larger efficient multimodal model."),
    ("granite-speech", "Audio and speech", "Speech-oriented model candidate."),
]


class ModelWorker(QThread):
    progress = Signal(dict)
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, manager, model_name):
        super().__init__()
        self.manager = manager
        self.model_name = model_name

    def run(self):
        try:
            self.manager.pull_model(
                self.model_name,
                self.progress.emit,
            )
            self.completed.emit(self.model_name)
        except Exception as error:
            self.failed.emit(str(error))


class ModelCentre(QDialog):

    def __init__(self, main_window, parent=None):
        super().__init__(parent or main_window)

        self.window = main_window
        self.manager = self.window.model_selector.manager
        self.worker = None
        self.models = []
        self.catalogue = MODEL_DATA

        self.setWindowTitle("Zorvex AI · Model Centre")
        self.setMinimumSize(850, 600)
        self.resize(1050, 720)

        self.build_ui()
        self.apply_theme()
        self.refresh_models()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(13)

        heading = QHBoxLayout()

        title_box = QVBoxLayout()
        title = QLabel("Model Centre")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Discover, install, manage and switch AI models."
        )
        subtitle.setObjectName("muted")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        heading.addLayout(title_box)
        heading.addStretch()

        self.connection_label = QLabel("Checking Ollama...")
        self.connection_label.setObjectName("connection")
        heading.addWidget(self.connection_label)

        root.addLayout(heading)

        stats = QHBoxLayout()

        self.installed_label = QLabel("Installed: checking")
        self.catalogue_label = QLabel(
            f"Catalogue: {len(self.catalogue)} models"
        )
        self.version_label = QLabel("Ollama: checking")

        for label in (
            self.installed_label,
            self.catalogue_label,
            self.version_label,
        ):
            label.setObjectName("statCard")
            stats.addWidget(label)

        root.addLayout(stats)

        filters = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search models...")
        self.search.textChanged.connect(self.filter_models)

        self.category = QComboBox()
        self.category.addItem("All categories")
        for category in dict.fromkeys(
            item[1] for item in self.catalogue
        ):
            self.category.addItem(category)

        self.category.currentTextChanged.connect(
            self.filter_models
        )

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_models)

        filters.addWidget(self.search, 1)
        filters.addWidget(self.category)
        filters.addWidget(self.refresh_button)

        root.addLayout(filters)

        content = QHBoxLayout()
        content.setSpacing(14)

        self.model_list = QListWidget()
        self.model_list.setMinimumWidth(390)
        self.model_list.currentItemChanged.connect(
            self.show_model_details
        )
        content.addWidget(self.model_list, 5)

        details_frame = QFrame()
        details_frame.setObjectName("detailsFrame")
        details_layout = QVBoxLayout(details_frame)
        details_layout.setContentsMargins(18, 18, 18, 18)
        details_layout.setSpacing(12)

        self.detail_name = QLabel("Select a model")
        self.detail_name.setObjectName("detailTitle")
        self.detail_name.setWordWrap(True)

        self.detail_category = QLabel("Model information")
        self.detail_category.setObjectName("muted")

        self.detail_description = QTextEdit()
        self.detail_description.setReadOnly(True)
        self.detail_description.setMaximumHeight(160)

        self.detail_status = QLabel("Select a catalogue entry.")
        self.detail_status.setObjectName("connection")
        self.detail_status.setWordWrap(True)

        self.install_button = QPushButton("Install model")
        self.install_button.clicked.connect(self.install_selected)

        self.use_button = QPushButton("Use in chat")
        self.use_button.clicked.connect(self.use_selected)

        self.delete_button = QPushButton("Remove installed model")
        self.delete_button.clicked.connect(self.remove_selected)

        for button in (
            self.install_button,
            self.use_button,
            self.delete_button,
        ):
            button.setMinimumHeight(40)

        details_layout.addWidget(self.detail_name)
        details_layout.addWidget(self.detail_category)
        details_layout.addWidget(self.detail_description)
        details_layout.addWidget(self.detail_status)
        details_layout.addStretch()
        details_layout.addWidget(self.install_button)
        details_layout.addWidget(self.use_button)
        details_layout.addWidget(self.delete_button)

        content.addWidget(details_frame, 4)
        root.addLayout(content, 1)

        self.progress_label = QLabel("Ready")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        root.addWidget(self.progress_label)
        root.addWidget(self.progress)

        footer = QHBoxLayout()
        footer.addStretch()

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)
        footer.addWidget(close_button)

        root.addLayout(footer)

    def apply_theme(self):
        self.setStyleSheet("""
            QDialog {
                background: #0B1220;
                color: #EAF2FF;
                font-family: "Segoe UI";
            }

            QLabel {
                color: #EAF2FF;
            }

            QLabel#pageTitle {
                color: #58AFFF;
                font-size: 25px;
                font-weight: 800;
            }

            QLabel#muted {
                color: #8EA4C0;
            }

            QLabel#connection {
                color: #55B8FF;
                font-weight: 700;
            }

            QLabel#statCard {
                background: #14243A;
                border: 1px solid #294968;
                border-radius: 9px;
                padding: 12px;
                color: #CDE2FF;
            }

            QFrame#detailsFrame {
                background: #111F34;
                border: 1px solid #294968;
                border-radius: 12px;
            }

            QLabel#detailTitle {
                color: #62B3FF;
                font-size: 18px;
                font-weight: 800;
            }

            QLineEdit, QTextEdit, QComboBox {
                background: #14243A;
                color: #EDF5FF;
                border: 1px solid #294968;
                border-radius: 8px;
                padding: 9px;
            }

            QListWidget {
                background: #101B2D;
                color: #EAF2FF;
                border: 1px solid #294968;
                border-radius: 10px;
                padding: 6px;
                outline: none;
            }

            QListWidget::item {
                padding: 12px;
                border-radius: 7px;
                margin: 2px;
            }

            QListWidget::item:selected {
                background: #20518A;
                color: white;
            }

            QListWidget::item:hover {
                background: #1B304B;
            }

            QPushButton {
                background: #1B304B;
                color: #EAF2FF;
                border: 1px solid #315779;
                border-radius: 8px;
                padding: 9px 13px;
                font-weight: 700;
            }

            QPushButton:hover {
                background: #28517B;
                border-color: #58AFFF;
            }

            QPushButton:disabled {
                color: #71839A;
                background: #172234;
            }

            QProgressBar {
                background: #182A40;
                border: none;
                border-radius: 5px;
                height: 12px;
                text-align: center;
                color: white;
            }

            QProgressBar::chunk {
                background: #318DE5;
                border-radius: 5px;
            }
        """)

    def refresh_models(self):
        self.refresh_button.setEnabled(False)
        self.connection_label.setText("Checking Ollama...")

        try:
            self.models = self.manager.list_models()
            version = self.manager.get_version()

            self.connection_label.setText("● Ollama connected")
            self.installed_label.setText(
                f"Installed: {len(self.models)}"
            )
            self.version_label.setText(f"Ollama: {version}")

            self.filter_models()

        except OllamaError as error:
            self.connection_label.setText("● Ollama unavailable")
            self.detail_status.setText(str(error))
            QMessageBox.warning(self, "Ollama unavailable", str(error))

        finally:
            self.refresh_button.setEnabled(True)

    def filter_models(self, *args):
        query = self.search.text().lower().strip()
        category = self.category.currentText()

        installed = {model["name"] for model in self.models}

        self.model_list.clear()

        for name, group, description in self.catalogue:
            if category != "All categories" and group != category:
                continue

            if query and query not in (
                name + " " + group + " " + description
            ).lower():
                continue

            status = "INSTALLED" if name in installed else "NOT INSTALLED"
            item = QListWidgetItem(
                f"{name}\n{group}  ·  {status}"
            )
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.model_list.addItem(item)

        # Also show installed models not in the curated catalogue.
        known = {entry[0] for entry in self.catalogue}

        for model in self.models:
            name = model["name"]

            if name in known:
                continue

            if query and query not in name.lower():
                continue

            item = QListWidgetItem(
                f"{name}\nInstalled local model"
            )
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.model_list.addItem(item)

        if self.model_list.count():
            self.model_list.setCurrentRow(0)

    def selected_name(self):
        item = self.model_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def show_model_details(self, current, previous=None):
        if not current:
            return

        name = current.data(Qt.ItemDataRole.UserRole)
        entry = next(
            (item for item in self.catalogue if item[0] == name),
            None,
        )

        installed = name in {model["name"] for model in self.models}

        self.detail_name.setText(name)
        self.detail_category.setText(
            entry[1] if entry else "Installed local model"
        )
        self.detail_description.setPlainText(
            entry[2] if entry else "Detected on your Ollama installation."
        )

        if installed:
            self.detail_status.setText("Installed locally and available to use.")
        else:
            self.detail_status.setText(
                "Not installed. Download requires an internet connection "
                "and sufficient available storage."
            )

        self.install_button.setEnabled(not installed and not self.is_busy())
        self.use_button.setEnabled(installed and not self.is_busy())
        self.delete_button.setEnabled(installed and not self.is_busy())

    def is_busy(self):
        return self.worker is not None and self.worker.isRunning()

    def set_busy(self, busy):
        self.search.setEnabled(not busy)
        self.category.setEnabled(not busy)
        self.refresh_button.setEnabled(not busy)

        if busy:
            self.install_button.setEnabled(False)
            self.use_button.setEnabled(False)
            self.delete_button.setEnabled(False)
        else:
            self.show_model_details(self.model_list.currentItem())

    def install_selected(self):
        name = self.selected_name()
        if not name or self.is_busy():
            return

        self.progress.setValue(0)
        self.progress_label.setText(f"Preparing download: {name}")
        self.set_busy(True)

        self.worker = ModelWorker(self.manager, name)
        self.worker.progress.connect(self.update_progress)
        self.worker.completed.connect(self.install_completed)
        self.worker.failed.connect(self.install_failed)
        self.worker.start()

    def update_progress(self, data):
        status = data.get("status", "Downloading")
        total = data.get("total", 0)
        completed = data.get("completed", 0)

        if total:
            percent = int(completed * 100 / total)
            self.progress.setValue(percent)
            self.progress_label.setText(
                f"{status} · {self.manager.format_size(completed)} "
                f"/ {self.manager.format_size(total)} · {percent}%"
            )
        else:
            self.progress_label.setText(status)

    def install_completed(self, name):
        self.worker = None
        self.set_busy(False)
        self.progress.setValue(100)
        self.progress_label.setText(f"Installed {name}")
        self.refresh_models()

    def install_failed(self, error):
        self.worker = None
        self.set_busy(False)
        self.progress_label.setText("Download failed")
        QMessageBox.warning(self, "Model download failed", error)
        self.refresh_models()

    def use_selected(self):
        name = self.selected_name()
        if not name:
            return

        combo = self.window.model_selector.combo
        index = combo.findData(name)

        if index < 0:
            index = combo.findText(name)

        if index >= 0:
            combo.setCurrentIndex(index)
            self.window.settings.setValue("preferred_model", name)
            self.window.status_label.setText(
                f"● Selected model: {name}"
            )
            self.close()
        else:
            QMessageBox.warning(
                self,
                "Model unavailable",
                "Refresh the model selector and try again.",
            )

    def remove_selected(self):
        name = self.selected_name()
        if not name or self.is_busy():
            return

        answer = QMessageBox.question(
            self,
            "Remove model",
            f"Remove {name} from this computer?\n\n"
            "This deletes its local model files.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.manager.delete_model(name)

            if self.window.settings.value("preferred_model") == name:
                self.window.settings.remove("preferred_model")

            self.window.model_selector.refresh()
            self.progress_label.setText(f"Removed {name}")
            self.refresh_models()

        except OllamaError as error:
            QMessageBox.warning(self, "Could not remove model", str(error))
