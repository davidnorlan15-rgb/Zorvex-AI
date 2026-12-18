
import json
import urllib.error
import urllib.request


class OllamaError(Exception):
    """Raised when Ollama operations fail."""


class OllamaModelManager:
    """Manages local Ollama connectivity and installed AI models."""

    def __init__(self, base_url="http://127.0.0.1:11434", timeout=15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, endpoint, method="GET", payload=None, timeout=None):
        url = f"{self.base_url}{endpoint}"

        data = None
        headers = {"Content-Type": "application/json"}

        if payload is not None:
            data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers=headers,
            method=method
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=timeout or self.timeout
            ) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}

        except urllib.error.HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise OllamaError(
                f"Ollama returned HTTP {error.code}: {details}"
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
        result = self._request("/api/version")
        return result.get("version", "Unknown")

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
                "parameter_size": details.get(
                    "parameter_size", "Unknown"
                ),
                "quantization": details.get(
                    "quantization_level", "Unknown"
                )
            })

        return models

    def get_model_names(self):
        return [
            model["name"]
            for model in self.list_models()
            if model["name"]
        ]

    def model_exists(self, model_name):
        if not model_name:
            return False

        return model_name in self.get_model_names()

    def get_model_info(self, model_name):
        if not model_name:
            raise OllamaError("No model was specified.")

        return self._request(
            "/api/show",
            method="POST",
            payload={"model": model_name}
        )

    def get_running_models(self):
        result = self._request("/api/ps")
        return result.get("models", [])

    def format_size(self, size_bytes):
        if not size_bytes:
            return "Unknown"

        size = float(size_bytes)

        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024 or unit == "TB":
                return f"{size:.1f} {unit}"
            size /= 1024

        return "Unknown"
