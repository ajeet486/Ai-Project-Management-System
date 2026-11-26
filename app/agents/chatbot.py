from typing import List, Dict, Any, Optional
from groq import Groq
from app.config import get_settings


class GroqChatbot:
    """
    Groq LLM Client interface using the official Groq Python SDK.
    Provides robust, production-grade chat completion and tool calling.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        settings = get_settings()
        self.api_key = api_key or settings.GROQ_API_KEY
        self.model = model or settings.GROQ_MODEL
        self.temperature = temperature if temperature is not None else settings.GROQ_TEMPERATURE
        self.max_tokens = max_tokens or settings.GROQ_MAX_TOKENS

        self.client = Groq(
            api_key=self.api_key or "gsk_test_dummy_key",
        )

    def generate_chat_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Sends conversation messages to Groq and returns the assistant's reply.
        """
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            content = response.choices[0].message.content
            return content or ""
        except Exception as exc:
            err_msg = str(exc).replace(str(self.api_key), "[REDACTED_API_KEY]")
            raise RuntimeError(f"Groq API completion failed: {err_msg}") from None

    def generate_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
    ) -> Any:
        """
        Supports OpenAI/Groq compatible function/tool calling via Groq SDK.
        """
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                tools=tools if tools else None,
                tool_choice="auto" if tools else None,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            return response.choices[0].message
        except Exception as exc:
            err_msg = str(exc).replace(str(self.api_key), "[REDACTED_API_KEY]")
            raise RuntimeError(f"Groq API tool completion failed: {err_msg}") from None
