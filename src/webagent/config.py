import os
from dataclasses import dataclass

from dotenv import load_dotenv


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    openai_api_key: str


def load_config() -> Config:
    load_dotenv()

    openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not openai_api_key:
        raise ConfigError(
            "Falta OPENAI_API_KEY. Copia .env.example a .env y completa tu API key."
        )

    return Config(openai_api_key=openai_api_key)
