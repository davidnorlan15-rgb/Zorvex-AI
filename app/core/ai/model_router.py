
import json
import urllib.error
import urllib.request
from urllib.parse import quote


class ModelRouterError(Exception):
    pass


class ModelRouter:
    """Routes chat requests to local Ollama or supported cloud providers."""

    def __init__(self, cloud_manager=None, ollama_url="http://127.0.0.1:11434"):
        self.cloud_manager = cloud_manager
        self.ollama_url = ollama_url.rstrip("/")

    def set_cloud_manager(self, manager):
        self.cloud_manager = manager

    def _request(self, url, payload, headers=None, timeout=120):
        request_headers = {
            "Content-Type": "application/json",
        }

        if headers:
            request_headers.update(headers)

        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=request_headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))

        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            raise ModelRouterError(
                f"Provider returned HTTP {error.code}: {body[:700]}"
            ) from error

        except urllib.error.URLError as error:
            raise ModelRouterError(
                f"Could not connect to the AI provider: {error.reason}"
            ) from error

        except TimeoutError as error:
            raise ModelRouterError(
                "The AI provider request timed out."
            ) from error

        except json.JSONDecodeError as error:
            raise ModelRouterError(
                "The AI provider returned an invalid response."
            ) from error

    def generate(self, provider, model, messages):
        provider = provider.strip()
        model = model.strip()

        if not model:
            raise ModelRouterError("Select an AI model first.")

        if not messages:
            raise ModelRouterError("There are no messages to send.")

        if provider == "Ollama":
            return self._ollama(model, messages)

        if not self.cloud_manager:
            raise ModelRouterError(
                "Cloud AI Centre has not been initialized."
            )

        if not self.cloud_manager.has_key(provider):
            raise ModelRouterError(
                f"No API key is connected for {provider}."
            )

        if provider == "OpenAI":
            return self._openai(model, messages)

        if provider == "Google Gemini":
            return self._gemini(model, messages)

        if provider == "Anthropic":
            return self._anthropic(model, messages)

        raise ModelRouterError(
            f"Unsupported AI provider: {provider}"
        )

    def _ollama(self, model, messages):
        result = self._request(
            f"{self.ollama_url}/api/chat",
            {
                "model": model,
                "messages": messages,
                "stream": False,
            },
            timeout=600,
        )

        content = result.get("message", {}).get("content", "")

        if not content.strip():
            raise ModelRouterError(
                "The local model returned an empty response."
            )

        return content

    def _openai(self, model, messages):
        key = self.cloud_manager.keys.get("OpenAI")

        result = self._request(
            "https://api.openai.com/v1/chat/completions",
            {
                "model": model,
                "messages": messages,
            },
            {
                "Authorization": f"Bearer {key}",
            },
        )

        choices = result.get("choices", [])

        if not choices:
            raise ModelRouterError(
                "OpenAI returned no response choices."
            )

        content = choices[0].get("message", {}).get("content", "")

        if isinstance(content, list):
            content = "\n".join(
                item.get("text", "")
                for item in content
                if isinstance(item, dict)
            )

        if not content.strip():
            raise ModelRouterError(
                "OpenAI returned an empty response."
            )

        return content

    def _gemini(self, model, messages):
        key = self.cloud_manager.keys.get("Google Gemini")

        system_parts = []
        contents = []

        for message in messages:
            role = message.get("role", "user")
            content = str(message.get("content", ""))

            if role == "system":
                system_parts.append(content)
                continue

            contents.append({
                "role": "model" if role == "assistant" else "user",
                "parts": [{"text": content}],
            })

        payload = {
            "contents": contents,
        }

        if system_parts:
            payload["systemInstruction"] = {
                "parts": [{"text": "\n\n".join(system_parts)}]
            }

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            + quote(model, safe="")
            + ":generateContent?key="
            + quote(key, safe="")
        )

        result = self._request(url, payload)

        candidates = result.get("candidates", [])

        if not candidates:
            raise ModelRouterError(
                "Gemini returned no response candidates."
            )

        parts = candidates[0].get("content", {}).get("parts", [])

        content = "\n".join(
            part.get("text", "")
            for part in parts
            if isinstance(part, dict)
        )

        if not content.strip():
            raise ModelRouterError(
                "Gemini returned an empty response."
            )

        return content

    def _anthropic(self, model, messages):
        key = self.cloud_manager.keys.get("Anthropic")

        system_parts = []
        conversation = []

        for message in messages:
            role = message.get("role", "user")
            content = str(message.get("content", ""))

            if role == "system":
                system_parts.append(content)
                continue

            conversation.append({
                "role": "assistant" if role == "assistant" else "user",
                "content": content,
            })

        payload = {
            "model": model,
            "max_tokens": 4096,
            "messages": conversation,
        }

        if system_parts:
            payload["system"] = "\n\n".join(system_parts)

        result = self._request(
            "https://api.anthropic.com/v1/messages",
            payload,
            {
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
            },
        )

        content_blocks = result.get("content", [])

        content = "\n".join(
            block.get("text", "")
            for block in content_blocks
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

        if not content.strip():
            raise ModelRouterError(
                "Anthropic returned an empty response."
            )

        return content
