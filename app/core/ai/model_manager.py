import json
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
