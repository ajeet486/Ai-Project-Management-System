import pytest
from app.config import Settings, get_settings
from app.agents.chatbot import GroqChatbot
from unittest.mock import MagicMock


def test_settings_load_defaults():
    settings = Settings(GROQ_API_KEY="gsk_unit_test_key_12345")
    assert settings.GROQ_API_KEY == "gsk_unit_test_key_12345"
    assert settings.GROQ_MODEL == "llama-3.3-70b-versatile"
    assert settings.APP_ENV == "development"
    assert settings.REQUIRE_CONFIRMATION_FOR_WRITES is True


def test_groq_chatbot_mock_response():
    chatbot = GroqChatbot(api_key="gsk_dummy_test")
    
    mock_choice = MagicMock()
    mock_choice.message.content = "Sprint 42 deadline is on Friday."
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    
    chatbot.client.chat.completions.create = MagicMock(return_value=mock_response)
    
    reply = chatbot.generate_chat_response(
        messages=[{"role": "user", "content": "When is the deadline?"}],
        system_prompt="You are a helpful assistant."
    )
    
    assert reply == "Sprint 42 deadline is on Friday."
    chatbot.client.chat.completions.create.assert_called_once()
