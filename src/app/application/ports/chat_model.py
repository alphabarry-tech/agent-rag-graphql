from typing import Protocol

from app.domain.chat import ChatMessage


class ChatModel(Protocol):
    async def generate(self, system_prompt: str, messages: list[ChatMessage]) -> str: ...
