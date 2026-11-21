from litellm import acompletion
from litellm.types.utils import ModelResponse

from app.application.ports.chat_model import ChatModel
from app.domain.chat import ChatMessage


class LiteLLMChatModel(ChatModel):
    def __init__(self, model: str, api_key: str) -> None:
        self._model = model
        self._api_key = api_key

    async def generate(self, system_prompt: str, messages: list[ChatMessage]) -> str:
        payload = [{"role": "system", "content": system_prompt}]

        payload += [
            {"role": message.role.value, "content": message.content} for message in messages
        ]

        response = await acompletion(
            model=self._model,
            messages=payload,
            api_key=self._api_key,
        )

        if not isinstance(response, ModelResponse):
            raise TypeError("Réponse inattendue du modèle")
        return response.choices[0].message.content or ""
