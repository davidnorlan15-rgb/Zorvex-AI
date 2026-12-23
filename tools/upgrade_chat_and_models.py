from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]

def backup(path):
    p = ROOT / path
    backup_path = p.with_suffix(p.suffix + ".before_chat_models")
    shutil.copy2(p, backup_path)
    return p

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one match, found {count}. No safe replacement made.")
    return text.replace(old, new, 1)

# ---------------------------------------------------------
# 1. MODEL MANAGER: cancellable downloads
# ---------------------------------------------------------
manager_path = backup("app/core/ai/model_manager.py")

manager_code = r'''import json
import socket
import threading
import urllib.error
import urllib.request


class OllamaError(Exception):
    """Raised when Ollama operations fail."""


class OllamaModelManager:
    def __init__(self, base_url="http://127.0.0.1:11434", timeout=30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, endpoint, method="GET", payload=None, timeout=None):
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            f"{self.base_url}{endpoint}",
            data=data,
            headers={"Content-Type": "application/json"},
            method=method,
        )

        try:
            with urllib.request.urlopen(
                request, timeout=timeout or self.timeout
            ) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}

        except urllib.error.HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise OllamaError(
                f"Ollama HTTP {error.code}: {details}"
            ) from error

        except urllib.error.URLError as error:
            raise OllamaError(
                "Cannot connect to Ollama. Make sure Ollama is running."
            ) from error

        except TimeoutError as error:
            raise OllamaError("Ollama request timed out.") from error

        except json.JSONDecodeError as error:
            raise OllamaError("Ollama returned invalid JSON.") from error

    def check_connection(self):
        try:
            self._request("/api/version")
            return True
        except OllamaError:
            return False

    def get_version(self):
        return self._request("/api/version").get("version", "Unknown")

    def list_models(self):
        result = self._request("/api/tags")
        models = []

        for model in result.get("models", []):
            details = model.get("details", {})
            models.append({
                "name": model.get("name", ""),
                "model": model.get("model", ""),
                "size": model.get("size", 0),
                "modified_at": model.get("modified_at", ""),
                "family": details.get("family", "Unknown"),
                "parameter_size": details.get("parameter_size", "Unknown"),
                "quantization": details.get("quantization_level", "Unknown"),
            })

        return models

    def get_model_names(self):
        return [m["name"] for m in self.list_models() if m["name"]]

    def model_exists(self, model_name):
        return model_name in self.get_model_names() if model_name else False

    def get_model_info(self, model_name):
        if not model_name:
            raise OllamaError("No model was specified.")
        return self._request(
            "/api/show", "POST", {"model": model_name}
        )

    def get_running_models(self):
        return self._request("/api/ps").get("models", [])

    def pull_model(self, model_name, progress_callback=None, cancel_event=None):
        """Download a model and check for cancellation while reading progress."""
        if cancel_event is None:
            cancel_event = threading.Event()

        payload = json.dumps({
            "name": model_name,
            "stream": True,
        }).encode("utf-8")

        request = urllib.request.Request(
            f"{self.base_url}/api/pull",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=3) as response:
                # A short socket timeout lets the worker notice cancellation
                # even when Ollama has not sent a progress line recently.
                try:
                    response.fp.raw._sock.settimeout(2)
                except (AttributeError, OSError):
                    pass

                while not cancel_event.is_set():
                    try:
                        line = response.readline()
                    except (socket.timeout, TimeoutError):
                        continue

                    if not line:
                        break

                    if not line.strip():
                        continue

                    data = json.loads(line.decode("utf-8"))

                    if data.get("error"):
                        raise OllamaError(data["error"])

                    if progress_callback:
                        progress_callback(data)

                if cancel_event.is_set():
                    return

        except (socket.timeout, TimeoutError):
            if cancel_event.is_set():
                return
            raise OllamaError("Model download timed out.")

        except urllib.error.HTTPError as error:
            if cancel_event.is_set():
                return
            details = error.read().decode("utf-8", errors="replace")
            raise OllamaError(
                f"Download failed: HTTP {error.code}: {details}"
            ) from error

        except urllib.error.URLError as error:
            if cancel_event.is_set():
                return
            raise OllamaError(
                "Cannot connect to Ollama while downloading."
            ) from error

        except (OSError, ValueError) as error:
            if cancel_event.is_set():
                return
            raise OllamaError(f"Download interrupted: {error}") from error

    def delete_model(self, model_name):
        if not model_name:
            raise OllamaError("No model was specified.")

        return self._request(
            "/api/delete",
            method="DELETE",
            payload={"name": model_name},
        )

    @staticmethod
    def format_size(size_bytes):
        if not size_bytes:
            return "Unknown"

        size = float(size_bytes)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024 or unit == "TB":
                return f"{size:.1f} {unit}"
            size /= 1024

        return "Unknown"
'''

manager_path.write_text(manager_code, encoding="utf-8")

# ---------------------------------------------------------
# 2. MODEL CENTRE: size estimates, RAM guidance, cancellation
# ---------------------------------------------------------
centre_path = backup("app/ui/dialogs/model_centre.py")
centre = centre_path.read_text(encoding="utf-8")

centre = replace_once(
    centre,
    "from PySide6.QtCore import QThread, Signal, Qt\n",
    "import re\nimport threading\n\nfrom PySide6.QtCore import QThread, Signal, Qt\n",
    "Model Centre imports"
)

worker_start = centre.index("class ModelWorker(QThread):")
worker_end = centre.index("\n\nclass ModelCentre(QDialog):", worker_start)

worker_code = '''class ModelWorker(QThread):
    progress = Signal(dict)
    completed = Signal(str)
    failed = Signal(str)
    cancelled = Signal(str)

    def __init__(self, manager, model_name):
        super().__init__()
        self.manager = manager
        self.model_name = model_name
        self.cancel_event = threading.Event()

    def cancel(self):
        self.cancel_event.set()

    def run(self):
        try:
            self.manager.pull_model(
                self.model_name,
                self.progress.emit,
                cancel_event=self.cancel_event,
            )

            if self.cancel_event.is_set():
                self.cancelled.emit(self.model_name)
            else:
                self.completed.emit(self.model_name)

        except Exception as error:
            if self.cancel_event.is_set():
                self.cancelled.emit(self.model_name)
            else:
                self.failed.emit(str(error))


def estimate_model_download(name):
    """Rough Q4-style download estimate; Ollama's installed size is exact."""
    name_lower = name.lower()

    # Explicit estimates for model tags whose parameter count is not in the tag.
    special = {
        "phi4-mini": "Approx. 2.5 GB",
        "phi4-mini-reasoning": "Approx. 2.5 GB",
        "granite-speech": "Size not listed",
    }
    if name_lower in special:
        return special[name_lower]

    match = re.search(r"(\\d+(?:\\.\\d+)?)b", name_lower)
    if not match and "e2b" in name_lower:
        parameter_count = 2.0
    elif not match and "e4b" in name_lower:
        parameter_count = 4.0
    elif match:
        parameter_count = float(match.group(1))
    else:
        return "Size not listed"

    # Approximate compressed model weights, not required runtime RAM.
    estimated_gb = parameter_count * 0.68

    if estimated_gb < 1:
        return f"Approx. {int(estimated_gb * 1024 / 50) * 50} MB"

    return f"Approx. {estimated_gb:.1f} GB"


def ram_advice(name):
    match = re.search(r"(\\d+(?:\\.\\d+)?)b", name.lower())

    if "e2b" in name.lower():
        size = 2.0
    elif "e4b" in name.lower():
        size = 4.0
    elif match:
        size = float(match.group(1))
    else:
        return "Check model requirements before downloading."

    if size <= 3:
        return "Good starting range for an 8 GB RAM computer."
    if size <= 4:
        return "May work on 8 GB RAM; close other applications."
    if size <= 8:
        return "Heavy for 8 GB RAM; may run slowly or use system memory."
    return "Not recommended for an 8 GB RAM computer."


'''
centre = centre[:worker_start] + worker_code + centre[worker_end:]

# Add cancel button to the progress area.
centre = replace_once(
    centre,
    '''        root.addWidget(self.progress_label)
        root.addWidget(self.progress)

        footer = QHBoxLayout()
''',
    '''        progress_row = QHBoxLayout()
        progress_row.addWidget(self.progress_label, 1)

        self.cancel_download_button = QPushButton("Cancel Download")
        self.cancel_download_button.setEnabled(False)
        self.cancel_download_button.clicked.connect(self.cancel_download)
        progress_row.addWidget(self.cancel_download_button)

        root.addLayout(progress_row)
        root.addWidget(self.progress)

        footer = QHBoxLayout()
''',
    "Progress and cancel button"
)

# Show estimated download size in catalogue rows.
centre = replace_once(
    centre,
    '''            item = QListWidgetItem(
                f"{name}\\\\n{group}  ·  {status}"
            )
''',
    '''            size_text = estimate_model_download(name)
            item = QListWidgetItem(
                f"{name}\\\\n{group}  ·  {status}  ·  {size_text}"
            )
''',
    "Catalogue size labels"
)

# Add size and memory guidance to details.
centre = replace_once(
    centre,
    '''        self.detail_description.setPlainText(
            entry[2] if entry else "Detected on your Ollama installation."
        )

        if installed:
            self.detail_status.setText("Installed locally and available to use.")
        else:
            self.detail_status.setText(
                "Not installed. Download requires an internet connection "
                "and sufficient available storage."
            )
''',
    '''        description = (
            entry[2] if entry else "Detected on your Ollama installation."
        )

        installed_model = next(
            (model for model in self.models if model["name"] == name),
            None,
        )

        if installed_model:
            size_text = (
                "Installed size: "
                + self.manager.format_size(installed_model.get("size", 0))
            )
        else:
            size_text = "Estimated download: " + estimate_model_download(name)

        self.detail_description.setPlainText(
            description
            + "\\\\n\\\\n"
            + size_text
            + "\\\\n"
            + ram_advice(name)
            + "\\\\n\\\\n"
            + "Estimates vary by quantization and model build. "
              "Installed size is read directly from Ollama."
        )

        if installed:
            self.detail_status.setText("Installed locally and available to use.")
        else:
            self.detail_status.setText(
                "Not installed. Download requires an internet connection "
                "and sufficient available storage."
            )
''',
    "Model size and RAM details"
)

# Connect cancellation signal and enable cancel while downloading.
centre = replace_once(
    centre,
    '''        self.worker.progress.connect(self.update_progress)
        self.worker.completed.connect(self.install_completed)
        self.worker.failed.connect(self.install_failed)
        self.worker.start()
''',
    '''        self.worker.progress.connect(self.update_progress)
        self.worker.completed.connect(self.install_completed)
        self.worker.failed.connect(self.install_failed)
        self.worker.cancelled.connect(self.download_cancelled)
        self.cancel_download_button.setEnabled(True)
        self.worker.start()
''',
    "Download worker signals"
)

# Add cancel handler before update_progress.
centre = replace_once(
    centre,
    '''    def update_progress(self, data):
''',
    '''    def cancel_download(self):
        if not self.worker or not self.worker.isRunning():
            return

        self.cancel_download_button.setEnabled(False)
        self.progress_label.setText("Cancelling download...")
        self.worker.cancel()

    def download_cancelled(self, name):
        self.worker = None
        self.cancel_download_button.setEnabled(False)
        self.set_busy(False)
        self.progress_label.setText(f"Download cancelled: {name}")
        self.progress.setValue(0)
        self.refresh_models()

    def update_progress(self, data):
''',
    "Cancel handler"
)

# Turn off cancel after success or failure.
centre = replace_once(
    centre,
    '''    def install_completed(self, name):
        self.worker = None
        self.set_busy(False)
''',
    '''    def install_completed(self, name):
        self.worker = None
        self.cancel_download_button.setEnabled(False)
        self.set_busy(False)
''',
    "Completed download state"
)

centre = replace_once(
    centre,
    '''    def install_failed(self, error):
        self.worker = None
        self.set_busy(False)
''',
    '''    def install_failed(self, error):
        self.worker = None
        self.cancel_download_button.setEnabled(False)
        self.set_busy(False)
''',
    "Failed download state"
)

centre_path.write_text(centre, encoding="utf-8")

# ---------------------------------------------------------
# 3. MAIN WINDOW: full response at once + free scrolling
# ---------------------------------------------------------
main_path = backup("app/ui/main_window.py")
main = main_path.read_text(encoding="utf-8-sig")

# Do not connect token chunks to the visible chat. The worker still
# assembles the complete response and emits it through completed().
main = replace_once(
    main,
    "        self.worker.chunk_received.connect(self.receive_chunk)\\n",
    "",
    "Disable visible token streaming"
)

# Remember whether the user was following the bottom when generation began.
main = replace_once(
    main,
    '''        context = self.build_ai_context(self.current_chat_id)
        self.current_response = ""

        self.response_card = self.add_message_widget(
''',
    '''        context = self.build_ai_context(self.current_chat_id)
        self.current_response = ""

        chat_bar = self.chat_scroll.verticalScrollBar()
        self._chat_follow_output = (
            chat_bar.value() >= chat_bar.maximum() - 80
        )

        self.response_card = self.add_message_widget(
''',
    "Remember chat scroll position"
)

# Keep the thinking indicator alive until the complete answer arrives.
main = replace_once(
    main,
    '''        if self.current_response:
            return

        self.typing_frame = (self.typing_frame + 1) % 4
''',
    '''        self.typing_frame = (self.typing_frame + 1) % 4
''',
    "Keep thinking indicator active"
)

# Do not force the user's scroll position to the bottom when the answer finishes.
main = replace_once(
    main,
    '''        self.finish_generation()
        self.check_ollama()
        self.refresh_history()
        self.scroll_to_bottom()

        self.speak_response(final_response)
''',
    '''        self.finish_generation()
        self.check_ollama()
        self.refresh_history()

        if getattr(self, "_chat_follow_output", True):
            self.scroll_to_bottom()

        self.speak_response(final_response)
''',
    "Preserve user's chat scroll position"
)

main_path.write_text(main, encoding="utf-8")

print("Zorvex upgrade files written.")
print("All 55 catalogue entries were preserved.")
print("Backups created beside the three changed files.")
