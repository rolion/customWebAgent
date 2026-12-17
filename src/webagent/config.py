import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_CHUNK_SIZE = 512
DEFAULT_CHUNK_OVERLAP = 50
DEFAULT_TOP_K = 3
DEFAULT_MAX_UPLOAD_MB = 10
BYTES_PER_MB = 1024 * 1024
# SentenceSplitter no cuenta el separador entre metadatos y texto (hasta 2 tokens).
# Este margen se le resta al tamaño para que ningún chunk lo supere.
SIZE_MARGIN = 5


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    openai_api_key: str


@dataclass(frozen=True)
class ChunkingConfig:
    chunk_size: int = DEFAULT_CHUNK_SIZE
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP


@dataclass(frozen=True)
class QueryConfig:
    top_k: int = DEFAULT_TOP_K


@dataclass(frozen=True)
class UploadConfig:
    max_mb: int = DEFAULT_MAX_UPLOAD_MB

    @property
    def max_bytes(self) -> int:
        return self.max_mb * BYTES_PER_MB


def load_config() -> Config:
    load_dotenv()

    openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not openai_api_key:
        raise ConfigError(
            "Falta OPENAI_API_KEY. Copia .env.example a .env y completa tu API key."
        )

    return Config(openai_api_key=openai_api_key)


def load_chunking_config() -> ChunkingConfig:
    """Lee el tamaño y el overlap de los chunks; no necesita API key."""
    load_dotenv()

    chunk_size = _read_int("CHUNK_SIZE", DEFAULT_CHUNK_SIZE, minimum=1)
    chunk_overlap = _read_int("CHUNK_OVERLAP", DEFAULT_CHUNK_OVERLAP, minimum=0)
    max_overlap = chunk_size - SIZE_MARGIN - 1
    if chunk_overlap > max_overlap:
        raise ConfigError(
            f"CHUNK_OVERLAP ({chunk_overlap}) es demasiado grande para CHUNK_SIZE "
            f"({chunk_size}): como máximo puede ser CHUNK_SIZE - {SIZE_MARGIN + 1}."
        )

    return ChunkingConfig(chunk_size=chunk_size, chunk_overlap=chunk_overlap)


def load_query_config(top_k: int | None = None) -> QueryConfig:
    """Cuántos chunks se entregan al LLM: `top_k` manda sobre la variable TOP_K."""
    if top_k is None:
        load_dotenv()
        return QueryConfig(top_k=_read_int("TOP_K", DEFAULT_TOP_K, minimum=1))

    # bool es un int para Python, pero no un número de chunks.
    if type(top_k) is not int or top_k < 1:
        raise ConfigError(f"top_k debe ser un número entero de 1 o más, no {top_k!r}.")
    return QueryConfig(top_k=top_k)


def load_upload_config() -> UploadConfig:
    """Tamaño máximo de cada archivo subido desde la web."""
    load_dotenv()
    return UploadConfig(_read_int("MAX_UPLOAD_MB", DEFAULT_MAX_UPLOAD_MB, minimum=1))


def _read_int(name: str, default: int, minimum: int) -> int:
    raw_value = os.environ.get(name, "").strip()
    if not raw_value:
        return default

    try:
        value = int(raw_value)
    except ValueError:
        raise ConfigError(f"{name} debe ser un número entero, no {raw_value!r}.") from None

    if value < minimum:
        raise ConfigError(f"{name} debe ser {minimum} o más, no {value}.")
    return value
