import sqlite3
import json
import urllib.request
import urllib.error
import base64
import os

from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor, QPalette, QPixmap
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QPushButton, QListWidget, QListWidgetItem,
    QLineEdit, QTextEdit, QComboBox, QCheckBox, QSpinBox,
    QMessageBox, QFileDialog, QFormLayout, QTableWidget,
    QTableWidgetItem, QHeaderView, QProgressBar,
    QSplitter, QFrame, QScrollArea, QApplication
)


CLOUDFLARE_MODEL = "@cf/black-forest-labs/flux-1-schnell"
KEYRING_SERVICE = "ZorvexAI.Cloudflare"


class WorkspaceDB:
    def __init__(self):
        root = Path(__file__).resolve().parents[3]
        data_dir = root / "data" / "workspace"
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path = data_dir / "workspace.db"
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS projects(
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                    description TEXT DEFAULT '', created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS memories(
                    id INTEGER PRIMARY KEY, title TEXT NOT NULL,
                    content TEXT NOT NULL, created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks(
                    id INTEGER PRIMARY KEY, title TEXT NOT NULL,
                    details TEXT DEFAULT '', status TEXT DEFAULT 'Pending',
                    priority TEXT DEFAULT 'Normal', created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS file_notes(
                    id INTEGER PRIMARY KEY, path TEXT NOT NULL,
                    summary TEXT DEFAULT '', created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS image_generations(
                    id INTEGER PRIMARY KEY, prompt TEXT NOT NULL,
                    negative_prompt TEXT DEFAULT '', provider TEXT NOT NULL,
                    image_path TEXT NOT NULL, created TEXT NOT NULL
                );
            """)

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db


class ImageGenerationWorker(QThread):
    completed = Signal(bytes, str)
    failed = Signal(str)

    def __init__(self, provider, prompt, negative_prompt, width, height,
                 steps, endpoint, api_key, account_id="", parent=None):
        super().__init__(parent)
        self.provider = provider
        self.prompt = prompt
        self.negative_prompt = negative_prompt
        self.width = width
        self.height = height
        self.steps = steps
        self.endpoint = endpoint
        self.api_key = api_key
        self.account_id = account_id

    def run(self):
        try:
            if self.provider == "Local Stable Diffusion":
                data = self.generate_local()
                name = "Local Stable Diffusion"
            elif self.provider == "Cloudflare Workers AI":
                data = self.generate_cloudflare()
                name = "Cloudflare Workers AI — FLUX.1 Schnell"
            elif self.provider == "Online OpenAI":
                data = self.generate_openai()
                name = "Online OpenAI"
            else:
                raise RuntimeError("Unknown image provider.")
            if not data:
                raise RuntimeError("The provider returned an empty image.")
            self.completed.emit(data, name)
        except Exception as exc:
            self.failed.emit(self.format_error(exc))

    @staticmethod
    def format_error(exc):
        if isinstance(exc, urllib.error.HTTPError):
            try:
                body = exc.read().decode("utf-8", errors="replace")
                try:
                    parsed = json.loads(body)
                    errors = parsed.get("errors") or []
                    detail = "; ".join(
                        str(x.get("message", x)) for x in errors
                    ) or parsed.get("message") or body[:1200]
                except Exception:
                    detail = body[:1200]
            except Exception:
                detail = str(exc)
            return f"HTTP {exc.code}: {detail}"
        if isinstance(exc, urllib.error.URLError):
            return f"Network connection failed: {exc.reason}"
        return str(exc)

    def request_json(self, url, payload, headers, timeout=600):
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            content_type = response.headers.get("Content-Type", "")
        if "image/" in content_type:
            return raw
        result = json.loads(raw.decode("utf-8"))
        return result

    def generate_local(self):
        endpoint = self.endpoint.strip().rstrip("/")
        if not endpoint:
            raise RuntimeError("Enter your local image server address.")
        payload = {
            "prompt": self.prompt,
            "negative_prompt": self.negative_prompt,
            "width": self.width,
            "height": self.height,
            "steps": self.steps,
            "batch_size": 1
        }
        result = self.request_json(
            endpoint + "/sdapi/v1/txt2img", payload,
            {"Content-Type": "application/json", "User-Agent": "ZorvexAI"}
        )
        images = result.get("images", [])
        if not images:
            raise RuntimeError("The local server returned no images.")
        value = images[0]
        if value.startswith("data:") and "," in value:
            value = value.split(",", 1)[1]
        return base64.b64decode(value)

    def generate_cloudflare(self):
        account = self.account_id.strip()
        token = self.api_key.strip()
        if not account or not token:
            raise RuntimeError(
                "Enter your Cloudflare Account ID and API token."
            )
        if len(self.prompt) > 2048:
            raise RuntimeError(
                "Cloudflare FLUX.1 Schnell accepts prompts up to 2,048 characters."
            )
        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            + account + "/ai/run/" + CLOUDFLARE_MODEL
        )
        # FLUX.1 Schnell accepts prompt and steps. Dimensions and negative
        # prompts are not supported by this model and are intentionally omitted.
        payload = {
            "prompt": self.prompt,
            "steps": min(8, max(1, self.steps))
        }
        result = self.request_json(
            url, payload,
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token,
                "User-Agent": "ZorvexAI"
            }
        )
        if isinstance(result, bytes):
            return result
        if result.get("success") is False:
            errors = result.get("errors") or []
            message = "; ".join(
                str(item.get("message", item)) for item in errors
            ) or "Cloudflare rejected the request."
            raise RuntimeError(message)
        image = (result.get("result") or {}).get("image")
        if not image:
            raise RuntimeError(
                "Cloudflare responded but did not include image data. "
                + str(result.get("errors", ""))[:600]
            )
        return base64.b64decode(image)

    def generate_openai(self):
        if not self.api_key.strip():
            raise RuntimeError("Enter your OpenAI API key before generating.")
        size = "1024x1024"
        if self.width > self.height:
            size = "1536x1024"
        elif self.height > self.width:
            size = "1024x1536"
        payload = {
            "model": "gpt-image-1",
            "prompt": self.prompt,
            "size": size,
            "n": 1
        }
        result = self.request_json(
            "https://api.openai.com/v1/images/generations", payload,
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.api_key.strip(),
                "User-Agent": "ZorvexAI"
            }
        )
        images = result.get("data", [])
        if not images or not images[0].get("b64_json"):
            raise RuntimeError("OpenAI returned no image data.")
        return base64.b64decode(images[0]["b64_json"])


class CloudflareVerifyWorker(QThread):
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, token, parent=None):
        super().__init__(parent)
        self.token = token

    def run(self):
        try:
            req = urllib.request.Request(
                "https://api.cloudflare.com/client/v4/user/tokens/verify",
                headers={
                    "Authorization": "Bearer " + self.token,
                    "User-Agent": "ZorvexAI"
                }
            )
            with urllib.request.urlopen(req, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))
            if data.get("success") and data.get("result", {}).get("status") == "active":
                self.completed.emit(
                    "Cloudflare token is valid and active. "
                    "The account ID and Workers AI permission will be checked "
                    "when you generate your first image."
                )
            else:
                raise RuntimeError(str(data.get("errors") or "Token is not active."))
        except Exception as exc:
            self.failed.emit(ImageGenerationWorker.format_error(exc))


class WorkspaceHub(QDialog):
    def __init__(self, parent=None, start_tab="AI Control Center"):
        super().__init__(parent)
        self.db = WorkspaceDB()
        self.image_worker = None
        self.cloudflare_verify_worker = None
        self.current_image_data = None
        self.current_image_path = None
        self._keyring = None

        root = Path(__file__).resolve().parents[3]
        self.image_directory = root / "data" / "workspace" / "generated_images"
        self.image_directory.mkdir(parents=True, exist_ok=True)

        self.setWindowTitle("Zorvex AI — Workspace")
        self.setModal(False)

        screen = parent.screen() if parent and parent.screen() else QApplication.primaryScreen()
        if screen:
            available = screen.availableGeometry()
            width = min(1100, max(700, available.width() - 60))
            height = min(760, max(500, available.height() - 60))
            self.resize(width, height)
            self.setMinimumSize(min(650, width), min(450, height))
            self.move(
                available.x() + (available.width() - width) // 2,
                available.y() + (available.height() - height) // 2
            )
        else:
            self.resize(1100, 760)
            self.setMinimumSize(650, 450)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.build_ai_tab()
        self.build_projects_tab()
        self.build_memory_tab()
        self.build_files_tab()
        self.build_tasks_tab()
        self.build_image_studio_tab()
        self.build_settings_tab()

        for i in range(self.tabs.count()):
            if self.tabs.tabText(i) == start_tab:
                self.tabs.setCurrentIndex(i)
                break
        self.apply_theme()

    # ---------------- THEME ----------------

    def apply_theme(self):
        parent = self.parent()
        settings = (
            parent.settings
            if parent and hasattr(parent, "settings")
            else None
        )

        theme = str(
            settings.value("theme", "Dark") if settings else "Dark"
        ).strip().lower()

        accent_name = str(
            settings.value("accent", "Blue") if settings else "Blue"
        ).strip().lower()

        font_size = int(
            settings.value("font_size", 10) if settings else 10
        )

        accents = {
            "purple": "#8055E8",
            "blue": "#287FE0",
            "cyan": "#00A9C7",
            "green": "#169B72",
            "orange": "#D98232",
            "red": "#D65362",
        }

        accent = accents.get(accent_name, accents["blue"])
        light = theme in ("light", "light mode", "bright")

        if light:
            c = {
                "background": "#F3F6FB",
                "surface": "#FFFFFF",
                "secondary": "#EAF0F8",
                "tertiary": "#DFE8F3",
                "text": "#17243A",
                "muted": "#65758D",
                "border": "#D6E0EC",
                "input": "#FFFFFF",
                "hover": "#E5EDF7",
                "selected": "#DCEAFF",
                "scroll": "#C8D7E8",
            }
        else:
            c = {
                "background": "#0A1020",
                "surface": "#101A2D",
                "secondary": "#172942",
                "tertiary": "#203B5B",
                "text": "#EAF2FF",
                "muted": "#8EA4C0",
                "border": "#263D5C",
                "input": "#111F34",
                "hover": "#203650",
                "selected": "#24466C",
                "scroll": "#345477",
            }

        c["accent"] = accent

        self.setProperty(
            "zorvexTheme",
            "light" if light else "dark"
        )

        self.setStyleSheet("""
            QDialog {
                background-color: %(background)s;
                color: %(text)s;
            }

            QWidget {
                color: %(text)s;
                font-family: "Segoe UI";
                font-size: %(font_size)dpt;
            }

            QTabWidget::pane {
                background: %(background)s;
                border: 1px solid %(border)s;
                border-radius: 12px;
                top: -1px;
            }

            QTabBar::tab {
                background: %(secondary)s;
                color: %(muted)s;
                padding: 12px 17px;
                margin-right: 4px;
                border: 1px solid %(border)s;
                border-bottom: none;
                border-top-left-radius: 9px;
                border-top-right-radius: 9px;
            }

            QTabBar::tab:selected {
                background: %(surface)s;
                color: %(accent)s;
                font-weight: 800;
            }

            QTabBar::tab:hover {
                background: %(hover)s;
            }

            QLabel {
                background: transparent;
                color: %(text)s;
            }

            QLineEdit, QTextEdit, QPlainTextEdit,
            QComboBox, QSpinBox {
                background: %(input)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 9px;
                selection-background-color: %(accent)s;
            }

            QLineEdit:focus, QTextEdit:focus,
            QPlainTextEdit:focus, QComboBox:focus,
            QSpinBox:focus {
                border: 1px solid %(accent)s;
            }

            QComboBox QAbstractItemView {
                background: %(surface)s;
                color: %(text)s;
                selection-background-color: %(accent)s;
                selection-color: white;
                border: 1px solid %(border)s;
            }

            QListWidget {
                background: %(surface)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 10px;
                padding: 7px;
            }

            QListWidget::item {
                padding: 11px;
                border-radius: 7px;
            }

            QListWidget::item:hover {
                background: %(hover)s;
            }

            QListWidget::item:selected {
                background: %(selected)s;
                color: %(text)s;
                border-left: 3px solid %(accent)s;
            }

            QTableWidget {
                background: %(surface)s;
                alternate-background-color: %(secondary)s;
                color: %(text)s;
                gridline-color: %(border)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
            }

            QHeaderView::section {
                background: %(secondary)s;
                color: %(text)s;
                padding: 10px;
                border: none;
                border-bottom: 1px solid %(border)s;
                font-weight: 700;
            }

            QPushButton {
                background: %(secondary)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 9px;
                padding: 9px 14px;
                font-weight: 600;
            }

            QPushButton:hover {
                background: %(tertiary)s;
                border-color: %(accent)s;
            }

            QPushButton:pressed {
                background: %(selected)s;
            }

            QPushButton:disabled {
                color: %(muted)s;
                background: %(surface)s;
            }

            QCheckBox {
                spacing: 9px;
                color: %(text)s;
            }

            QCheckBox::indicator {
                width: 17px;
                height: 17px;
            }

            QCheckBox::indicator:unchecked {
                border: 1px solid %(muted)s;
                border-radius: 4px;
                background: %(input)s;
            }

            QCheckBox::indicator:checked {
                border: 1px solid %(accent)s;
                border-radius: 4px;
                background: %(accent)s;
            }

            QProgressBar {
                background: %(secondary)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                border-radius: 6px;
                text-align: center;
                height: 15px;
            }

            QProgressBar::chunk {
                background: %(accent)s;
                border-radius: 5px;
            }

            QFrame#imagePreview {
                background: %(surface)s;
                border: 1px solid %(border)s;
                border-radius: 12px;
            }

            QScrollArea {
                border: none;
                background: transparent;
            }

            QScrollBar:vertical {
                background: %(background)s;
                width: 8px;
                margin: 2px;
            }

            QScrollBar::handle:vertical {
                background: %(scroll)s;
                border-radius: 4px;
                min-height: 25px;
            }

            QScrollBar::handle:vertical:hover {
                background: %(accent)s;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QToolTip {
                background: %(surface)s;
                color: %(text)s;
                border: 1px solid %(border)s;
                padding: 6px;
            }
        """ % {**c, "font_size": font_size})

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(c["background"]))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Base, QColor(c["input"]))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(c["secondary"]))
        palette.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Button, QColor(c["secondary"]))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(accent))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(c["muted"]))
        self.setPalette(palette)
        self.update()

    # ---------------- AI CONTROL CENTER ----------------

    def build_ai_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("AI CONTROL CENTER")
        title.setStyleSheet("font-size:20px;font-weight:bold")
        layout.addWidget(title)
        self.ollama_status = QLabel("Connection: not checked")
        layout.addWidget(self.ollama_status)
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        self.model_combo.addItem("(detect models)")
        layout.addWidget(QLabel("Preferred local model"))
        layout.addWidget(self.model_combo)
        row = QHBoxLayout()
        refresh = QPushButton("Detect Ollama / models")
        refresh.clicked.connect(self.detect_ollama)
        save = QPushButton("Save model preference")
        save.clicked.connect(self.save_model_preference)
        row.addWidget(refresh)
        row.addWidget(save)
        layout.addLayout(row)
        self.ai_diag = QTextEdit()
        self.ai_diag.setReadOnly(True)
        self.ai_diag.setPlaceholderText("Diagnostics will appear here.")
        layout.addWidget(self.ai_diag, 1)
        self.tabs.addTab(page, "AI Control Center")
        self.detect_ollama()

    def detect_ollama(self):
        self.model_combo.clear()
        try:
            req = urllib.request.Request(
                "http://127.0.0.1:11434/api/tags",
                headers={"User-Agent": "ZorvexAI"}
            )
            with urllib.request.urlopen(req, timeout=2) as response:
                data = json.loads(response.read().decode("utf-8"))
            models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
            self.ollama_status.setText("Connection: Ollama is reachable")
            self.ai_diag.setPlainText(
                "Ollama local endpoint responded successfully.\nInstalled models:\n"
                + ("\n".join(models) if models else "No models detected.")
            )
            self.model_combo.addItems(models)
        except Exception as exc:
            self.ollama_status.setText("Connection: Ollama not detected")
            self.ai_diag.setPlainText(
                "Could not reach Ollama at http://127.0.0.1:11434.\n"
                "Start Ollama and click Detect again.\n\nDetails: " + str(exc)
            )
            self.model_combo.addItem("Ollama not detected")
        parent = self.parent()
        saved = parent.settings.value("preferred_model", "") if parent and hasattr(parent, "settings") else ""
        if saved:
            index = self.model_combo.findText(saved)
            self.model_combo.setCurrentIndex(index) if index >= 0 else self.model_combo.setCurrentText(saved)

    def save_model_preference(self):
        parent = self.parent()
        if parent and hasattr(parent, "settings"):
            parent.settings.setValue("preferred_model", self.model_combo.currentText().strip())
            QMessageBox.information(self, "Saved", "Preferred model saved locally.")
        else:
            QMessageBox.warning(self, "Not saved", "Settings owner is unavailable.")

    # ---------------- PROJECTS ----------------

    def build_projects_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("PROJECT INTELLIGENCE"))
        self.project_list = QListWidget()
        layout.addWidget(self.project_list, 1)
        form = QFormLayout()
        self.project_name = QLineEdit()
        self.project_desc = QTextEdit()
        self.project_desc.setMaximumHeight(90)
        form.addRow("Project name", self.project_name)
        form.addRow("Description / context", self.project_desc)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        for label, slot in [
            ("Create project", self.add_project),
            ("Delete selected", self.delete_project),
            ("Refresh", self.refresh_projects)
        ]:
            button = QPushButton(label)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.refresh_projects()
        self.tabs.addTab(page, "Projects")

    def refresh_projects(self):
        self.project_list.clear()
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
        for row in rows:
            item = QListWidgetItem(f"{row['name']}\n{row['description']}")
            item.setData(Qt.UserRole, row["id"])
            self.project_list.addItem(item)

    def add_project(self):
        name = self.project_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing name", "Enter a project name.")
            return
        with self.db.connect() as conn:
            conn.execute(
                "INSERT INTO projects(name,description,created) VALUES(?,?,?)",
                (name, self.project_desc.toPlainText().strip(), datetime.now().isoformat(timespec="seconds"))
            )
        self.project_name.clear()
        self.project_desc.clear()
        self.refresh_projects()

    def delete_project(self):
        item = self.project_list.currentItem()
        if not item:
            return
        with self.db.connect() as conn:
            conn.execute("DELETE FROM projects WHERE id=?", (item.data(Qt.UserRole),))
        self.refresh_projects()

    # ---------------- MEMORY CENTER ----------------

    def build_memory_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("LOCAL MEMORY CENTER"))
        self.memory_list = QListWidget()
        layout.addWidget(self.memory_list, 1)
        self.memory_title = QLineEdit()
        self.memory_title.setPlaceholderText("Memory title")
        self.memory_content = QTextEdit()
        self.memory_content.setPlaceholderText(
            "Add information you want Zorvex to keep in its local workspace database."
        )
        layout.addWidget(self.memory_title)
        layout.addWidget(self.memory_content)
        buttons = QHBoxLayout()
        for label, slot in [
            ("Save memory", self.add_memory),
            ("Delete selected", self.delete_memory),
            ("Refresh", self.refresh_memories)
        ]:
            button = QPushButton(label)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.refresh_memories()
        self.tabs.addTab(page, "Memory")

    def refresh_memories(self):
        self.memory_list.clear()
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM memories ORDER BY id DESC").fetchall()
        for row in rows:
            item = QListWidgetItem(row["title"] + "\n" + row["content"][:180])
            item.setData(Qt.UserRole, row["id"])
            self.memory_list.addItem(item)

    def add_memory(self):
        title = self.memory_title.text().strip()
        content = self.memory_content.toPlainText().strip()
        if not title or not content:
            QMessageBox.warning(self, "Incomplete", "Enter a title and memory content.")
            return
        with self.db.connect() as conn:
            conn.execute(
                "INSERT INTO memories(title,content,created) VALUES(?,?,?)",
                (title, content, datetime.now().isoformat(timespec="seconds"))
            )
        self.memory_title.clear()
        self.memory_content.clear()
        self.refresh_memories()

    def delete_memory(self):
        item = self.memory_list.currentItem()
        if not item:
            return
        with self.db.connect() as conn:
            conn.execute("DELETE FROM memories WHERE id=?", (item.data(Qt.UserRole),))
        self.refresh_memories()

    # ---------------- FILE INTELLIGENCE ----------------

    def build_files_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("FILE INTELLIGENCE — local file preview"))
        row = QHBoxLayout()
        self.file_path = QLineEdit()
        self.file_path.setReadOnly(True)
        browse = QPushButton("Choose file")
        browse.clicked.connect(self.choose_file)
        row.addWidget(self.file_path, 1)
        row.addWidget(browse)
        layout.addLayout(row)
        self.file_preview = QTextEdit()
        self.file_preview.setReadOnly(True)
        layout.addWidget(self.file_preview, 1)
        note = QLabel(
            "Preview supports plain text, Python, JSON, Markdown, CSV, and similar text files. "
            "Binary files are not opened."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        self.tabs.addTab(page, "Files")

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose a text-based file", "",
            "Text files (*.txt *.md *.py *.json *.csv *.log *.ini *.yaml *.yml);;All files (*)"
        )
        if not path:
            return
        self.file_path.setText(path)
        try:
            content = Path(path).read_text(encoding="utf-8", errors="replace")
            if len(content) > 250000:
                content = content[:250000] + "\n\n[Preview limited to 250,000 characters]"
            self.file_preview.setPlainText(content)
        except Exception as exc:
            self.file_preview.setPlainText("Could not preview this file:\n" + str(exc))

    # ---------------- TASK MONITOR ----------------

    def build_tasks_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("TASK MONITOR"))
        self.task_table = QTableWidget(0, 3)
        self.task_table.setHorizontalHeaderLabels(["Task", "Status", "Priority"])
        self.task_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        layout.addWidget(self.task_table, 1)
        form = QFormLayout()
        self.task_title = QLineEdit()
        self.task_details = QLineEdit()
        self.task_status = QComboBox()
        self.task_status.addItems(["Pending", "In progress", "Completed"])
        self.task_priority = QComboBox()
        self.task_priority.addItems(["Low", "Normal", "High"])
        form.addRow("Task", self.task_title)
        form.addRow("Details", self.task_details)
        form.addRow("Status", self.task_status)
        form.addRow("Priority", self.task_priority)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        for label, slot in [
            ("Add task", self.add_task),
            ("Update selected", self.update_task),
            ("Delete selected", self.delete_task)
        ]:
            button = QPushButton(label)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.task_table.itemSelectionChanged.connect(self.load_task_selection)
        self.refresh_tasks()
        self.tabs.addTab(page, "Tasks")

    def refresh_tasks(self):
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
        self.task_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, key in enumerate(["title", "status", "priority"]):
                item = QTableWidgetItem(row[key])
                item.setData(Qt.UserRole, row["id"])
                self.task_table.setItem(r, c, item)

    def load_task_selection(self):
        row = self.task_table.currentRow()
        if row < 0:
            return
        self.task_title.setText(self.task_table.item(row, 0).text())
        self.task_status.setCurrentText(self.task_table.item(row, 1).text())
        self.task_priority.setCurrentText(self.task_table.item(row, 2).text())

    def add_task(self):
        title = self.task_title.text().strip()
        if not title:
            QMessageBox.warning(self, "Missing task", "Enter a task title.")
            return
        with self.db.connect() as conn:
            conn.execute(
                "INSERT INTO tasks(title,details,status,priority,created) VALUES(?,?,?,?,?)",
                (title, self.task_details.text().strip(), self.task_status.currentText(),
                 self.task_priority.currentText(), datetime.now().isoformat(timespec="seconds"))
            )
        self.task_title.clear()
        self.task_details.clear()
        self.refresh_tasks()

    def update_task(self):
        row = self.task_table.currentRow()
        if row < 0:
            return
        task_id = self.task_table.item(row, 0).data(Qt.UserRole)
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE tasks SET title=?,details=?,status=?,priority=? WHERE id=?",
                (self.task_title.text().strip(), self.task_details.text().strip(),
                 self.task_status.currentText(), self.task_priority.currentText(), task_id)
            )
        self.refresh_tasks()

    def delete_task(self):
        row = self.task_table.currentRow()
        if row < 0:
            return
        task_id = self.task_table.item(row, 0).data(Qt.UserRole)
        with self.db.connect() as conn:
            conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        self.refresh_tasks()

    # ---------------- IMAGE STUDIO ----------------

    def build_image_studio_tab(self):
        page = QWidget()
        main_layout = QVBoxLayout(page)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        heading = QLabel("IMAGE STUDIO")
        heading.setStyleSheet("font-size:22px;font-weight:bold;")
        description = QLabel(
            "Generate images locally or through online providers. Cloudflare FLUX.1 Schnell "
            "is the recommended option to try with its available account allowance."
        )
        description.setWordWrap(True)
        main_layout.addWidget(heading)
        main_layout.addWidget(description)

        splitter = QSplitter(Qt.Horizontal)
        controls = QWidget()
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(5, 5, 10, 5)
        controls_layout.setSpacing(10)
        controls_layout.addWidget(QLabel("IMAGE DESCRIPTION"))
        self.image_prompt = QTextEdit()
        self.image_prompt.setPlaceholderText("Describe the image you want Zorvex AI to create...")
        self.image_prompt.setMinimumHeight(110)
        self.image_prompt.setMaximumHeight(160)
        controls_layout.addWidget(self.image_prompt)
        controls_layout.addWidget(QLabel("NEGATIVE PROMPT"))
        self.image_negative_prompt = QLineEdit()
        self.image_negative_prompt.setPlaceholderText("Optional: describe elements to avoid (supported by local engine)")
        controls_layout.addWidget(self.image_negative_prompt)

        form = QFormLayout()
        form.setVerticalSpacing(10)
        self.image_provider = QComboBox()
        self.image_provider.addItems([
            "Cloudflare Workers AI",
            "Local Stable Diffusion",
            "Online OpenAI"
        ])
        self.image_width = QComboBox()
        self.image_width.addItem("512 × 512", (512, 512))
        self.image_width.addItem("768 × 768", (768, 768))
        self.image_width.addItem("1024 × 1024", (1024, 1024))
        self.image_width.addItem("1536 × 1024", (1536, 1024))
        self.image_width.addItem("1024 × 1536", (1024, 1536))
        self.image_steps = QSpinBox()
        self.image_steps.setRange(1, 8)
        self.image_steps.setValue(4)
        form.addRow("Provider", self.image_provider)
        form.addRow("Dimensions (local/OpenAI)", self.image_width)
        form.addRow("Generation steps", self.image_steps)
        controls_layout.addLayout(form)

        self.local_endpoint_label = QLabel("Local server address")
        self.local_endpoint = QLineEdit("http://127.0.0.1:7860")
        controls_layout.addWidget(self.local_endpoint_label)
        controls_layout.addWidget(self.local_endpoint)

        self.online_key_label = QLabel("OpenAI API key (not saved)")
        self.online_api_key = QLineEdit()
        self.online_api_key.setEchoMode(QLineEdit.Password)
        self.online_api_key.setPlaceholderText("Enter OpenAI API key for this session")
        controls_layout.addWidget(self.online_key_label)
        controls_layout.addWidget(self.online_api_key)

        cloud_box = QFrame()
        cloud_layout = QVBoxLayout(cloud_box)
        cloud_layout.setContentsMargins(0, 0, 0, 0)
        self.cloudflare_account_label = QLabel("Cloudflare Account ID")
        self.cloudflare_account_id = QLineEdit()
        self.cloudflare_account_id.setPlaceholderText("Paste your Cloudflare Account ID")
        self.cloudflare_token_label = QLabel("Cloudflare API token")
        self.cloudflare_api_token = QLineEdit()
        self.cloudflare_api_token.setEchoMode(QLineEdit.Password)
        self.cloudflare_api_token.setPlaceholderText("Paste your API token — never share it")
        cloud_layout.addWidget(self.cloudflare_account_label)
        cloud_layout.addWidget(self.cloudflare_account_id)
        cloud_layout.addWidget(self.cloudflare_token_label)
        cloud_layout.addWidget(self.cloudflare_api_token)

        cloud_buttons = QHBoxLayout()
        self.cloudflare_save_button = QPushButton("Save securely")
        self.cloudflare_save_button.clicked.connect(self.save_cloudflare_credentials)
        self.cloudflare_load_button = QPushButton("Load saved")
        self.cloudflare_load_button.clicked.connect(self.load_cloudflare_credentials)
        self.cloudflare_test_button = QPushButton("Verify token")
        self.cloudflare_test_button.clicked.connect(self.verify_cloudflare_token)
        cloud_buttons.addWidget(self.cloudflare_save_button)
        cloud_buttons.addWidget(self.cloudflare_load_button)
        cloud_buttons.addWidget(self.cloudflare_test_button)
        cloud_layout.addLayout(cloud_buttons)
        self.cloudflare_status = QLabel(
            "Credentials are kept in memory until saved. Secure saving uses Windows Credential Manager."
        )
        self.cloudflare_status.setWordWrap(True)
        cloud_layout.addWidget(self.cloudflare_status)
        controls_layout.addWidget(cloud_box)

        self.provider_info = QLabel()
        self.provider_info.setWordWrap(True)
        controls_layout.addWidget(self.provider_info)

        self.generate_image_button = QPushButton("Generate image")
        self.generate_image_button.setMinimumHeight(42)
        self.generate_image_button.clicked.connect(self.generate_image)
        controls_layout.addWidget(self.generate_image_button)
        self.image_progress = QProgressBar()
        self.image_progress.setRange(0, 0)
        self.image_progress.setVisible(False)
        controls_layout.addWidget(self.image_progress)
        self.image_status = QLabel("Ready")
        self.image_status.setWordWrap(True)
        controls_layout.addWidget(self.image_status)
        controls_layout.addStretch()

        preview_panel = QWidget()
        preview_layout = QVBoxLayout(preview_panel)
        preview_layout.setContentsMargins(10, 5, 5, 5)
        preview_layout.addWidget(QLabel("IMAGE PREVIEW"))
        self.image_preview_frame = QFrame()
        self.image_preview_frame.setObjectName("imagePreview")
        self.image_preview_frame.setMinimumSize(240, 220)
        frame_layout = QVBoxLayout(self.image_preview_frame)
        self.image_preview_label = QLabel("Your generated image will appear here.")
        self.image_preview_label.setAlignment(Qt.AlignCenter)
        self.image_preview_label.setWordWrap(True)
        frame_layout.addWidget(self.image_preview_label)
        preview_layout.addWidget(self.image_preview_frame, 1)
        self.save_image_button = QPushButton("Save image as...")
        self.save_image_button.clicked.connect(self.save_current_image)
        self.save_image_button.setEnabled(False)
        preview_layout.addWidget(self.save_image_button)
        splitter.addWidget(controls)
        splitter.addWidget(preview_panel)
        splitter.setSizes([440, 560])
        splitter.setMinimumHeight(400)
        main_layout.addWidget(splitter, 1)

        main_layout.addWidget(QLabel("RECENT GENERATIONS"))
        self.image_gallery = QListWidget()
        self.image_gallery.setMinimumHeight(90)
        self.image_gallery.setMaximumHeight(130)
        self.image_gallery.itemClicked.connect(self.open_gallery_image)
        main_layout.addWidget(self.image_gallery)
        gallery_buttons = QHBoxLayout()
        refresh_gallery = QPushButton("Refresh gallery")
        refresh_gallery.clicked.connect(self.refresh_image_gallery)
        gallery_buttons.addWidget(refresh_gallery)
        gallery_buttons.addStretch()
        main_layout.addLayout(gallery_buttons)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setWidget(page)
        self.image_provider.currentTextChanged.connect(self.update_image_provider_ui)
        self.update_image_provider_ui()
        self.refresh_image_gallery()
        self.load_cloudflare_credentials(silent=True)
        self.tabs.addTab(scroll, "Image Studio")

    def update_image_provider_ui(self):
        provider = self.image_provider.currentText()
        local = provider == "Local Stable Diffusion"
        cloud = provider == "Cloudflare Workers AI"
        self.local_endpoint_label.setVisible(local)
        self.local_endpoint.setVisible(local)
        self.image_steps.setEnabled(local or cloud)
        self.online_key_label.setVisible(provider == "Online OpenAI")
        self.online_api_key.setVisible(provider == "Online OpenAI")
        for widget in (
            self.cloudflare_account_label, self.cloudflare_account_id,
            self.cloudflare_token_label, self.cloudflare_api_token,
            self.cloudflare_save_button, self.cloudflare_load_button,
            self.cloudflare_test_button, self.cloudflare_status
        ):
            widget.setVisible(cloud)
        if local:
            self.provider_info.setText(
                "LOCAL MODE: Requires Stable Diffusion WebUI or Forge running with its API enabled. "
                "Default address: http://127.0.0.1:7860"
            )
        elif cloud:
            self.provider_info.setText(
                "CLOUDFLARE MODE: Uses FLUX.1 Schnell. This model accepts a prompt and step count; "
                "the dimensions and negative prompt controls do not apply to Cloudflare. "
                "Online access and an enabled Workers AI account are required. Usage may be limited "
                "or billable depending on the account's current plan and allowance."
            )
        else:
            self.provider_info.setText(
                "OPENAI MODE: Uses the OpenAI Images API. A valid API key and available API access "
                "are required. API usage may be billed. The key is kept in memory only."
            )

    def get_keyring(self):
        if self._keyring is not None:
            return self._keyring
        try:
            import keyring
            self._keyring = keyring
            return keyring
        except ImportError:
            return None

    def save_cloudflare_credentials(self):
        account = self.cloudflare_account_id.text().strip()
        token = self.cloudflare_api_token.text().strip()
        if not account or not token:
            QMessageBox.warning(self, "Missing credentials", "Enter both the Account ID and API token.")
            return
        keyring = self.get_keyring()
        if not keyring:
            QMessageBox.warning(
                self, "Secure storage unavailable",
                "The keyring package is not available. Install it with:\n\npython -m pip install keyring\n\n"
                "Credentials have not been saved."
            )
            return
        try:
            keyring.set_password(KEYRING_SERVICE, "account_id", account)
            keyring.set_password(KEYRING_SERVICE, "api_token", token)
            self.cloudflare_status.setText("Cloudflare credentials saved in Windows Credential Manager.")
            QMessageBox.information(
                self, "Credentials saved",
                "Cloudflare credentials were saved using your system credential store."
            )
        except Exception as exc:
            QMessageBox.warning(
                self, "Secure save failed",
                "Windows Credential Manager could not save these credentials. "
                "They have not been written to the Zorvex database or source code.\n\n" + str(exc)
            )

    def load_cloudflare_credentials(self, silent=False):
        keyring = self.get_keyring()
        if not keyring:
            if not silent:
                QMessageBox.warning(
                    self, "Secure storage unavailable",
                    "Install keyring with: python -m pip install keyring"
                )
            return
        try:
            account = keyring.get_password(KEYRING_SERVICE, "account_id")
            token = keyring.get_password(KEYRING_SERVICE, "api_token")
            if account:
                self.cloudflare_account_id.setText(account)
            if token:
                self.cloudflare_api_token.setText(token)
            if account and token:
                self.cloudflare_status.setText("Saved Cloudflare credentials loaded from Windows Credential Manager.")
            elif not silent:
                QMessageBox.information(self, "No saved credentials", "No Cloudflare credentials were found.")
        except Exception as exc:
            if not silent:
                QMessageBox.warning(self, "Load failed", str(exc))

    def verify_cloudflare_token(self):
        token = self.cloudflare_api_token.text().strip()
        if not token:
            QMessageBox.warning(self, "Token required", "Enter your Cloudflare API token first.")
            return
        if self.cloudflare_verify_worker and self.cloudflare_verify_worker.isRunning():
            return
        self.cloudflare_test_button.setEnabled(False)
        self.cloudflare_status.setText("Checking token...")
        self.cloudflare_verify_worker = CloudflareVerifyWorker(token, self)
        self.cloudflare_verify_worker.completed.connect(self.cloudflare_verify_completed)
        self.cloudflare_verify_worker.failed.connect(self.cloudflare_verify_failed)
        self.cloudflare_verify_worker.finished.connect(
            lambda: self.cloudflare_test_button.setEnabled(True)
        )
        self.cloudflare_verify_worker.start()

    def cloudflare_verify_completed(self, message):
        self.cloudflare_status.setText(message)
        QMessageBox.information(self, "Token verified", message)

    def cloudflare_verify_failed(self, error):
        self.cloudflare_status.setText("Token verification failed.")
        QMessageBox.warning(self, "Cloudflare verification failed", error)

    def generate_image(self):
        if self.image_worker and self.image_worker.isRunning():
            return
        prompt = self.image_prompt.toPlainText().strip()
        if not prompt:
            QMessageBox.warning(self, "Missing description", "Describe the image you want to generate first.")
            return
        provider = self.image_provider.currentText()
        width, height = self.image_width.currentData()
        api_key = ""
        account_id = ""
        if provider == "Online OpenAI":
            api_key = self.online_api_key.text().strip()
            if not api_key:
                QMessageBox.warning(self, "API key required", "Enter your OpenAI API key before generating.")
                return
        elif provider == "Cloudflare Workers AI":
            account_id = self.cloudflare_account_id.text().strip()
            api_key = self.cloudflare_api_token.text().strip()
            if not account_id or not api_key:
                QMessageBox.warning(
                    self, "Cloudflare credentials required",
                    "Enter your Cloudflare Account ID and API token, or load your saved credentials."
                )
                return
            if len(prompt) > 2048:
                QMessageBox.warning(self, "Prompt too long", "Cloudflare FLUX.1 Schnell supports prompts up to 2,048 characters.")
                return

        self.current_image_data = None
        self.current_image_path = None
        self.image_preview_label.setPixmap(QPixmap())
        self.image_preview_label.setText("Generating image...")
        self.save_image_button.setEnabled(False)
        self.generate_image_button.setEnabled(False)
        self.image_progress.setVisible(True)
        self.image_status.setText("Sending generation request...")
        self.image_worker = ImageGenerationWorker(
            provider=provider,
            prompt=prompt,
            negative_prompt=self.image_negative_prompt.text().strip(),
            width=width, height=height, steps=self.image_steps.value(),
            endpoint=self.local_endpoint.text().strip(),
            api_key=api_key, account_id=account_id, parent=self
        )
        self.image_worker.completed.connect(self.image_generation_completed)
        self.image_worker.failed.connect(self.image_generation_failed)
        self.image_worker.finished.connect(lambda: self.generate_image_button.setEnabled(True))
        self.image_worker.start()

    def image_generation_completed(self, image_data, provider_name):
        self.current_image_data = image_data
        pixmap = QPixmap()
        if not pixmap.loadFromData(image_data):
            self.image_generation_failed("The returned image could not be displayed.")
            return
        self.image_preview_label.setPixmap(
            pixmap.scaled(self.image_preview_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )
        self.image_preview_label.setText("")
        self.save_image_button.setEnabled(True)
        self.generate_image_button.setEnabled(True)
        self.image_progress.setVisible(False)
        self.image_status.setText("Image generated successfully using " + provider_name)
        try:
            filename = "zorvex_image_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".png"
            image_path = self.image_directory / filename
            image_path.write_bytes(image_data)
            self.current_image_path = image_path
            with self.db.connect() as conn:
                conn.execute(
                    """INSERT INTO image_generations(prompt,negative_prompt,provider,image_path,created)
                       VALUES(?,?,?,?,?)""",
                    (
                        self.image_prompt.toPlainText().strip(),
                        self.image_negative_prompt.text().strip(),
                        provider_name, str(image_path),
                        datetime.now().isoformat(timespec="seconds")
                    )
                )
            self.refresh_image_gallery()
        except Exception as exc:
            self.image_status.setText("Image generated, but automatic saving failed: " + str(exc))

    def image_generation_failed(self, error):
        self.generate_image_button.setEnabled(True)
        self.image_progress.setVisible(False)
        self.image_preview_label.setPixmap(QPixmap())
        self.image_preview_label.setText("Image generation failed.")
        self.image_status.setText("Generation failed.")
        QMessageBox.warning(self, "Image generation failed", str(error))

    def save_current_image(self):
        if not self.current_image_data:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save generated image",
            str(self.image_directory / "zorvex_image.png"),
            "PNG images (*.png);;JPEG images (*.jpg)"
        )
        if not path:
            return
        try:
            Path(path).write_bytes(self.current_image_data)
            QMessageBox.information(self, "Image saved", "Image saved successfully.")
        except Exception as exc:
            QMessageBox.warning(self, "Save failed", str(exc))

    def refresh_image_gallery(self):
        self.image_gallery.clear()
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM image_generations ORDER BY id DESC LIMIT 30"
            ).fetchall()
        for row in rows:
            filename = Path(row["image_path"]).name
            item = QListWidgetItem(filename + "  |  " + row["provider"])
            item.setData(Qt.UserRole, row["image_path"])
            item.setData(Qt.UserRole + 1, row["prompt"])
            self.image_gallery.addItem(item)
        if not rows:
            self.image_gallery.addItem("No generated images yet.")

    def open_gallery_image(self, item):
        image_path = item.data(Qt.UserRole)
        if not image_path:
            return
        path = Path(image_path)
        if not path.exists():
            QMessageBox.warning(self, "Image unavailable", "This image file could not be found.")
            return
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            return
        self.current_image_path = path
        self.current_image_data = path.read_bytes()
        self.image_preview_label.setPixmap(
            pixmap.scaled(self.image_preview_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )
        self.image_preview_label.setText("")
        self.save_image_button.setEnabled(True)
        prompt = item.data(Qt.UserRole + 1)
        if prompt:
            self.image_status.setText("Gallery image selected. Original prompt: " + prompt[:150])

    # ---------------- SETTINGS ----------------

    def build_settings_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("WORKSPACE SETTINGS"))
        parent = self.parent()
        settings = parent.settings if parent and hasattr(parent, "settings") else None
        form = QFormLayout()
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])
        self.accent_combo = QComboBox()
        self.accent_combo.addItems(["Purple", "Blue", "Cyan", "Green", "Orange", "Red"])
        self.font_spin = QSpinBox()
        self.font_spin.setRange(9, 24)
        self.font_spin.setSuffix(" pt")
        self.animations_check = QCheckBox("Enable interface animations")
        self.timestamps_check = QCheckBox("Show message timestamps")
        form.addRow("Theme", self.theme_combo)
        form.addRow("Accent", self.accent_combo)
        form.addRow("Font size", self.font_spin)
        form.addRow("", self.animations_check)
        form.addRow("", self.timestamps_check)
        layout.addLayout(form)
        layout.addStretch()
        save = QPushButton("Apply and save settings")
        save.clicked.connect(self.save_workspace_settings)
        layout.addWidget(save)
        if settings:
            self.theme_combo.setCurrentText(settings.value("theme", "Dark"))
            self.accent_combo.setCurrentText(settings.value("accent", "Purple"))
            self.font_spin.setValue(int(settings.value("font_size", 10)))
            self.animations_check.setChecked(settings.value("animations", True, type=bool))
            self.timestamps_check.setChecked(settings.value("timestamps", True, type=bool))
        self.tabs.addTab(page, "Settings")

    def save_workspace_settings(self):
        parent = self.parent()
        if not parent or not hasattr(parent, "settings"):
            return
        parent.settings.setValue("theme", self.theme_combo.currentText())
        parent.settings.setValue("accent", self.accent_combo.currentText())
        parent.settings.setValue("font_size", self.font_spin.value())
        parent.settings.setValue("animations", self.animations_check.isChecked())
        parent.settings.setValue("timestamps", self.timestamps_check.isChecked())
        parent.apply_saved_settings()
        self.apply_theme()
        QMessageBox.information(self, "Settings saved", "Workspace settings saved and applied.")
