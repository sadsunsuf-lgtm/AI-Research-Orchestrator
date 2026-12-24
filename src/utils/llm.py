"""The language model: Groq or OpenAI, whichever key is set."""
import logging
from typing import List, Optional

import openai
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from src.utils.helpers import env_value

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """No model gave an answer. The message can be shown to the user."""


class LanguageModel:
    def __init__(self, provider: str, models: List[str], key: str, base_url: Optional[str] = None):
        self.provider = provider
        self.models = [ChatOpenAI(model=name, api_key=key, base_url=base_url, timeout=40, max_retries=1)
                       for name in models]

    def ask(self, instructions: str, text: str) -> str:
        for model in self.models:
            try:
                answer = model.invoke([SystemMessage(content=instructions), HumanMessage(content=text)]).content
            except (openai.AuthenticationError, openai.PermissionDeniedError):
                raise LLMError(f"{self.provider} refused the API key.") from None
            except Exception as error:      # busy, retired, no connection: the next model may still work
                logger.warning("%s: %s", model.model_name, type(error).__name__)
                continue
            if isinstance(answer, str) and answer.strip():
                return answer.strip()
        raise LLMError(f"{self.provider} did not answer.")


def get_language_model(config: dict) -> Optional[LanguageModel]:
    """None if there is no key: the agents then work without AI."""
    if env_value("GROQ_API_KEY"):
        return LanguageModel("Groq", config["models"]["groq"], env_value("GROQ_API_KEY"),
                             "https://api.groq.com/openai/v1")
    if env_value("OPENAI_API_KEY"):
        return LanguageModel("OpenAI", config["models"]["openai"], env_value("OPENAI_API_KEY"))
    return None
