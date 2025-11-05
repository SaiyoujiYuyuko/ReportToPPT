"""OpenAI API client wrapper."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

import requests

from .config import OpenAISettings


class OpenAIClientError(RuntimeError):
    """Raised when the OpenAI API returns an error response."""


@dataclass(slots=True)
class ChatMessage:
    """Represents a chat completion message."""

    role: str
    content: str


class OpenAIClient:
    """A lightweight wrapper around the OpenAI REST API."""

    def __init__(self, settings: OpenAISettings, timeout: float = 30.0) -> None:
        self._settings = settings
        self._timeout = timeout

    def chat_completion(
        self,
        messages: Sequence[ChatMessage],
        *,
        response_format: dict[str, Any] | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.3,
    ) -> str:
        """Call the chat completions endpoint.

        Args:
            messages: Ordered list of messages that define the conversation.
            response_format: Optional JSON schema to enforce structured replies.
            max_tokens: Optional maximum tokens for the response.
            temperature: Sampling temperature controlling creativity.

        Returns:
            The content of the first message in the completion.

        Raises:
            OpenAIClientError: If the API call fails or returns an error.
        """

        payload: dict[str, Any] = {
            "model": self._settings.model,
            "messages": [message.__dict__ for message in messages],
            "temperature": temperature,
        }

        if response_format is not None:
            payload["response_format"] = response_format

        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        response = requests.post(
            f"{self._settings.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self._settings.api_key}",
                "Content-Type": "application/json",
            },
            data=json.dumps(payload),
            timeout=self._timeout,
        )

        if response.status_code != 200:
            raise OpenAIClientError(
                f"OpenAI API error {response.status_code}: {response.text}"
            )

        data = response.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:  # pragma: no cover - defensive
            raise OpenAIClientError("Unexpected OpenAI API response format") from exc

    def embed_documents(self, inputs: Iterable[str], model: str | None = None) -> list[list[float]]:
        """Generate embeddings for a collection of strings."""

        payload = {
            "model": model or "text-embedding-3-large",
            "input": list(inputs),
        }

        response = requests.post(
            f"{self._settings.base_url}/embeddings",
            headers={
                "Authorization": f"Bearer {self._settings.api_key}",
                "Content-Type": "application/json",
            },
            data=json.dumps(payload),
            timeout=self._timeout,
        )

        if response.status_code != 200:
            raise OpenAIClientError(
                f"OpenAI API error {response.status_code}: {response.text}"
            )

        data = response.json()
        return [item["embedding"] for item in data.get("data", [])]
