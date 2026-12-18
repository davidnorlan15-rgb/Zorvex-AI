
import json
import urllib.parse
import urllib.request
import urllib.error


class CloudProviderError(Exception):
    pass


class CloudProviderManager:
    PROVIDERS = {
        "OpenAI": {
            "endpoint": "https://api.openai.com/v1/models",
            "key_prefix": "sk-",
        },
        "Google Gemini": {
            "endpoint": "https://generativelanguage.googleapis.com/v1beta/models",
            "key_prefix": "AI",
        },
        "Anthropic": {
            "endpoint": "https://api.anthropic.com/v1/models",
            "key_prefix": "sk-ant-",
        },
    }

    def __init__(self):
        # Keys are deliberately kept in memory only.
        self.keys = {}

    def set_key(self, provider, key):
        if provider not in self.PROVIDERS:
            raise CloudProviderError("Unknown provider.")

        key = key.strip()
        if not key:
            raise CloudProviderError("Enter an API key.")

        self.keys[provider] = key

    def has_key(self, provider):
        return bool(self.keys.get(provider))

    def clear_key(self, provider):
        self.keys.pop(provider, None)

    def _get(self, url, headers=None):
        request = urllib.request.Request(
            url,
            headers=headers or {},
            method="GET",
        )

        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.loads(response.read().decode("utf-8"))

        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            raise CloudProviderError(
                f"Provider returned HTTP {error.code}: {body[:500]}"
            ) from error

        except urllib.error.URLError as error:
            raise CloudProviderError(
                f"Could not reach provider: {error.reason}"
            ) from error

        except TimeoutError as error:
            raise CloudProviderError("Connection timed out.") from error

    def test_connection(self, provider):
        key = self.keys.get(provider)

        if not key:
            raise CloudProviderError("No API key has been entered.")

        if provider == "OpenAI":
            result = self._get(
                self.PROVIDERS[provider]["endpoint"],
                {"Authorization": f"Bearer {key}"},
            )
            models = result.get("data", [])
            return [m.get("id", "") for m in models if m.get("id")]

        if provider == "Anthropic":
            result = self._get(
                self.PROVIDERS[provider]["endpoint"],
                {
                    "x-api-key": key,
                    "anthropic-version": "2023-06-01",
                },
            )
            models = result.get("data", [])
            return [m.get("id", "") for m in models if m.get("id")]

        if provider == "Google Gemini":
            url = (
                self.PROVIDERS[provider]["endpoint"]
                + "?key="
                + urllib.parse.quote(key, safe="")
            )
            result = self._get(url)
            models = result.get("models", [])

            return [
                m.get("name", "").replace("models/", "")
                for m in models
                if m.get("name")
            ]

        raise CloudProviderError("Unsupported provider.")
