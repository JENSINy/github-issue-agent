from __future__ import annotations

from typing import Any

from openai import OpenAI

from app.core.config import settings


class DeepSeekService:
    """Wrapper around the DeepSeek chat completion API."""

    def __init__(self) -> None:
        self.client = OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )

        self.model = settings.deepseek_model

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        json_output: bool = False,
    ) -> Any:
        """
        Send a chat completion request to DeepSeek.

        Args:
            messages:
                Conversation messages.

            tools:
                Optional tool definitions used by the Agent.

            json_output:
                When True, request a JSON object response.
        """

        request_params: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }

        if tools:
            request_params["tools"] = tools
            request_params["tool_choice"] = "auto"

        if json_output:
            request_params["response_format"] = {
                "type": "json_object"
            }

        response = (
            self.client.chat.completions.create(
                **request_params
            )
        )

        return response.choices[0].message
