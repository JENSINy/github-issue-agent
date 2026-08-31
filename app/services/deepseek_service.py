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

            request_params["max_tokens"] = 4096

        response = (
            self.client.chat.completions.create(
                **request_params
            )
        )

        choice = response.choices[0]

        print(
            "[DeepSeek] "
            f"finish_reason={choice.finish_reason}, "
            f"content_length="
            f"{len(choice.message.content or '')}"
        )

        return choice.message
