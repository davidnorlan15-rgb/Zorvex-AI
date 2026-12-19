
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
        },
        "Google Gemini": {
            "endpoint": "https://generativelanguage.googleapis.com/v1beta/models",
        },
        "Anthropic": {
            "endpoint": "https://api.anthropic.com/v1/models",
        },
    }

    def __init__(self):
        self.keys = {}
        self.available_models = {
            provider: [] for provider in self.PROVIDERS
        }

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
        self.available_models[provider] = []

    def get_models(self, provider):
        return list(self.available_models.get(provider, []))

    def set_models(self, provider, models):
        if provider not in self.PROVIDERS:
            raise CloudProviderError("Unknown provider.")

        self.available_models[provider] = sorted(
            set(models),
            key=str.lower
        )

    def _get(self, url, headers=None):
        request = urllib.request.Request(
            url,
            headers=headers or {},
            method="GET",
        )

        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                return json.loads(
                    response.read().decode("utf-8")
                )

        except urllib.error.HTTPError as error:
            body = error.read().decode(
                "utf-8", errors="replace"
            )

            raise CloudProviderError(
                f"Provider returned HTTP {error.code}: {body[:500]}"
            ) from error

        except urllib.error.URLError as error:
            raise CloudProviderError(
                f"Could not reach provider: {error.reason}"
            ) from error

        except TimeoutError as error:
            raise CloudProviderError(
                "Connection timed out."
            ) from error

        except json.JSONDecodeError as error:
            raise CloudProviderError(
                "Provider returned an invalid response."
            ) from error

    def test_connection(self, provider):
        key = self.keys.get(provider)

        if not key:
            raise CloudProviderError(
                "No API key has been entered."
            )

        if provider == "OpenAI":
            result = self._get(
                self.PROVIDERS[provider]["endpoint"],
                {
                    "Authorization": f"Bearer {key}"
                },
            )

            models = result.get("data", [])

            names = [
                model.get("id", "")
                for model in models
                if model.get("id")
            ]

        elif provider == "Anthropic":
            result = self._get(
                self.PROVIDERS[provider]["endpoint"],
                {
                    "x-api-key": key,
                    "anthropic-version": "2023-06-01",
                },
            )

            models = result.get("data", [])

            names = [
                model.get("id", "")
                for model in models
                if model.get("id")
            ]

        elif provider == "Google Gemini":
            url = (
                self.PROVIDERS[provider]["endpoint"]
                + "?key="
                + urllib.parse.quote(key, safe="")
            )

            result = self._get(url)
            models = result.get("models", [])

            names = [
                model.get("name", "").replace("models/", "")
                for model in models
                if model.get("name")
            ]

        else:
            raise CloudProviderError(
                "Unsupported provider."
            )

        self.set_models(provider, names)
        return self.get_models(provider)
