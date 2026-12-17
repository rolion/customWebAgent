"""Archivos subidos desde la web: validarlos, guardarlos en `data/` e indexarlos.

Un archivo rechazado o fallido no deja rastro, ni en la carpeta ni en el índice.
"""

import hashlib
import logging
import re
import shutil
import threading
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path, PureWindowsPath

from src.webagent.documents import SUPPORTED_EXTENSIONS, visible_files
from src.webagent.index import NameTooLongError

# Límite de NTFS y ext4; contarlo en bytes sirve para los dos.
_MAX_NAME_BYTES = 255
# MAX_PATH de Windows sin rutas largas.
_MAX_PATH_LENGTH = 260
_FORBIDDEN_CHARACTERS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_NAMES = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.IGNORECASE)

logger = logging.getLogger(__name__)


class Status(Enum):
    INDEXED = "indexed"
    INVALID_NAME = "invalid_name"
    UNSUPPORTED = "unsupported"
    TOO_LARGE = "too_large"
    DUPLICATE = "duplicate"
    NO_TEXT = "no_text"
    FAILED = "failed"


@dataclass(frozen=True)
class UploadResult:
    name: str
    status: Status
    stored_as: str | None = None
    duplicate_of: str | None = None


class Uploader:
    def __init__(self, data_dir: Path | str, max_bytes: int, index_file: Callable[[Path], int]):
        """`index_file` indexa un archivo de `data_dir` y devuelve cuántos chunks añadió."""
        self._data_dir = Path(data_dir)
        self._max_bytes = max_bytes
        self._index_file = index_file
        # Dos pestañas no deben elegir el mismo nombre ni pasar a la vez el mismo contenido.
        self._lock = threading.Lock()

    def upload(self, paths: list[str]) -> list[UploadResult]:
        """Un resultado por archivo, en orden; el fallo de uno no afecta a los demás."""
        return [self._upload_one(Path(path)) for path in paths]

    def _upload_one(self, source: Path) -> UploadResult:
        # PureWindowsPath descarta carpetas y unidades en cualquier sistema.
        name = PureWindowsPath(str(source)).name
        with self._lock:
            try:
                return self._rejection(source, name) or self._store(source, name)
            except Exception as error:
                _log_failure("No se pudo guardar un archivo subido", error)
                return UploadResult(name, Status.FAILED)

    def _rejection(self, source: Path, name: str) -> UploadResult | None:
        if not _is_valid_name(name) or _was_too_long_to_receive(source):
            return UploadResult(name, Status.INVALID_NAME)
        if Path(name).suffix.lower() not in SUPPORTED_EXTENSIONS:
            return UploadResult(name, Status.UNSUPPORTED)
        if source.stat().st_size > self._max_bytes:
            return UploadResult(name, Status.TOO_LARGE)
        duplicate = self._document_equal_to(source)
        if duplicate:
            return UploadResult(name, Status.DUPLICATE, duplicate_of=duplicate)
        return None

    def _document_equal_to(self, source: Path) -> str | None:
        if not self._data_dir.is_dir():
            return None
        size, digest = source.stat().st_size, _digest(source)
        for document in visible_files(self._data_dir):
            if (
                document.suffix.lower() in SUPPORTED_EXTENSIONS
                and document.stat().st_size == size
                and _digest(document) == digest
            ):
                return document.relative_to(self._data_dir).as_posix()
        return None

    def _store(self, source: Path, name: str) -> UploadResult:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        target = self._data_dir / self._free_name(name)
        if not _is_valid_name(target.name):
            return UploadResult(name, Status.INVALID_NAME)

        status = Status.FAILED
        # El origen primero: si no se puede leer, no queda una copia vacía.
        with open(source, "rb") as original:
            try:
                # "x": nunca sobrescribe un archivo existente.
                copy = target.open("xb")
            except OSError:
                if len(str(target)) < _MAX_PATH_LENGTH:
                    raise
                return UploadResult(name, Status.INVALID_NAME)
            with copy:
                try:
                    shutil.copyfileobj(original, copy)
                except BaseException:
                    copy.close()
                    _delete(target)
                    raise
        try:
            status = self._index(target)
        finally:
            if status is not Status.INDEXED:
                _delete(target)
        stored_as = target.name if status is Status.INDEXED else None
        return UploadResult(name, status, stored_as=stored_as)

    def _index(self, target: Path) -> Status:
        try:
            return Status.INDEXED if self._index_file(target) else Status.NO_TEXT
        except NameTooLongError:
            return Status.INVALID_NAME
        except KeyboardInterrupt:
            raise
        # BaseException: Chroma puede fallar con una PanicException.
        except BaseException as error:
            _log_failure("No se pudo indexar un archivo subido", error)
            return Status.FAILED

    def _free_name(self, name: str) -> str:
        """`name`, o con el primer sufijo ` (n)` libre; no distingue mayúsculas."""
        taken = {entry.name.casefold() for entry in self._data_dir.iterdir()}
        stem, suffix = Path(name).stem, Path(name).suffix
        candidate, number = name, 2
        while candidate.casefold() in taken:
            candidate = f"{stem} ({number}){suffix}"
            number += 1
        return candidate


def _is_valid_name(name: str) -> bool:
    return not (
        not name
        or name.startswith(".")
        or name.endswith((" ", "."))
        or len(name.encode()) > _MAX_NAME_BYTES
        or _FORBIDDEN_CHARACTERS.search(name)
        or _RESERVED_NAMES.fullmatch(name)
    )


def _was_too_long_to_receive(source: Path) -> bool:
    """Gradio anuncia la ruta del temporal aunque Windows no le deje crearlo."""
    return len(str(source)) >= _MAX_PATH_LENGTH and not source.exists()


def _digest(path: Path) -> bytes:
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def _delete(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        _log_failure("No se pudo borrar un archivo subido", error)


def _log_failure(message: str, error: BaseException) -> None:
    # Solo el tipo: el mensaje puede traer la API key o texto de documentos.
    logger.error("%s (%s)", message, type(error).__name__)
