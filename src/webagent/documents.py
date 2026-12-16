"""Carga de los documentos precargados desde una carpeta."""

import csv
import logging
from pathlib import Path

# pypdf, docx2txt y los lectores se importan aquí para que una librería ausente
# falle de forma visible: sin ellos LlamaIndex leería PDF y DOCX como texto plano.
import docx2txt  # noqa: F401
import pypdf
import pypdf.errors
from llama_index.core import Document, SimpleDirectoryReader
from llama_index.core.readers.base import BaseReader
from llama_index.readers.file import DocxReader, PDFReader

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SUPPORTED_EXTENSIONS = frozenset({".pdf", ".txt", ".docx", ".csv"})

# utf-8-sig acepta archivos con y sin BOM.
_TEXT_ENCODING = "utf-8-sig"
# El límite por defecto del módulo csv (128 KiB) descartaría archivos válidos.
csv.field_size_limit(max(csv.field_size_limit(), 10 * 1024 * 1024))

_MISSING_LIBRARY_ERRORS = (ImportError, pypdf.errors.DependencyError)

logger = logging.getLogger(__name__)


class _Utf8CsvReader(BaseReader):
    """El CSVReader de LlamaIndex usa la codificación del sistema y rompe los acentos."""

    def load_data(self, file: Path, extra_info: dict | None = None) -> list[Document]:
        with open(file, encoding=_TEXT_ENCODING, newline="") as stream:
            rows = [
                ", ".join(row)
                for row in csv.reader(stream)
                if any(cell.strip() for cell in row)
            ]
        return [Document(text="\n".join(rows), metadata=extra_info or {})]


def load_documents(data_dir: Path | str = DEFAULT_DATA_DIR) -> list[Document]:
    """Devuelve los documentos con texto de `data_dir` y sus subcarpetas."""
    data_dir = Path(data_dir)
    if not data_dir.is_dir():
        logger.warning("No existe la carpeta de documentos: %s", data_dir)
        return []

    documents = []
    for path in _visible_files(data_dir):
        documents.extend(_load_file(path))
    return documents


def _visible_files(data_dir: Path) -> list[Path]:
    # Solo cuenta la ruta relativa: la carpeta puede vivir dentro de una oculta.
    relative_paths = (path.relative_to(data_dir) for path in data_dir.rglob("*"))
    visible = sorted(
        (
            relative
            for relative in relative_paths
            if not any(part.startswith(".") for part in relative.parts)
        ),
        key=Path.as_posix,
    )
    return [data_dir / relative for relative in visible if (data_dir / relative).is_file()]


def _load_file(path: Path) -> list[Document]:
    """Lee un archivo; si no aporta texto, avisa del motivo y devuelve una lista vacía."""
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        logger.warning("Se omite %s: formato no soportado", path)
        return []

    try:
        documents = _read(path)
    except Exception as error:
        cause = _root_cause(error)
        if isinstance(cause, _MISSING_LIBRARY_ERRORS):
            raise cause
        # str() y no repr(): el repr de UnicodeDecodeError incluye el contenido del archivo.
        logger.warning(
            "Se omite %s: no se pudo leer (%s: %s)", path, type(cause).__name__, cause
        )
        return []

    documents = [document for document in documents if document.text.strip()]
    if not documents:
        logger.warning("Se omite %s: no tiene texto extraíble", path)
    return documents


def _root_cause(error: BaseException) -> BaseException:
    """Quita las envolturas de LlamaIndex y de los reintentos de PDFReader."""
    cause = error.__cause__ or error
    last_attempt = getattr(cause, "last_attempt", None)
    return last_attempt.exception() if last_attempt else cause


def _read(path: Path) -> list[Document]:
    reader = SimpleDirectoryReader(
        input_files=[path],
        file_extractor={".pdf": PDFReader(), ".docx": DocxReader(), ".csv": _Utf8CsvReader()},
        encoding=_TEXT_ENCODING,
        errors="strict",
        raise_on_error=True,
    )
    return reader.load_data()
