"""Per-page upload state and guarded filesystem paths for PDF uploads."""

from dataclasses import dataclass
from pathlib import Path
import uuid


class UploadAccessError(Exception):
    """Raised when an upload does not match its authorized page state."""


class UploadInProgressError(Exception):
    """Raised when a page attempts to start a second concurrent upload."""


@dataclass(frozen=True)
class PendingPdfUpload:
    owner_id: object
    original_name: str
    relative_path: Path


class PdfUploadState:
    """Tracks one authorized upload for a single Flet page."""

    def __init__(self, upload_root):
        self.upload_root = Path(upload_root).resolve()
        self._pending = None

    @property
    def pending(self):
        return self._pending

    def begin(self, owner_id, original_name):
        if owner_id is None:
            raise UploadAccessError("No hay un usuario autenticado para esta carga.")
        if self._pending is not None:
            raise UploadInProgressError(
                "Ya hay una carga en curso en esta página."
            )
        if not isinstance(original_name, str) or not original_name:
            raise UploadAccessError("El archivo no tiene un nombre válido.")

        upload_id = uuid.uuid4().hex
        relative_path = Path("_pdf_uploads") / upload_id / "upload.pdf"
        upload_dir = self.upload_root / relative_path.parent
        upload_dir.mkdir(parents=True, exist_ok=False)

        self._pending = PendingPdfUpload(
            owner_id=owner_id,
            original_name=original_name,
            relative_path=relative_path,
        )
        return relative_path.as_posix()

    def resolve(self, owner_id, original_name):
        pending = self._pending
        if pending is None:
            raise UploadAccessError("No hay una carga pendiente para procesar.")
        if owner_id != pending.owner_id:
            raise UploadAccessError("La carga no pertenece al usuario actual.")
        if original_name != pending.original_name:
            raise UploadAccessError("El nombre no corresponde a la carga pendiente.")
        return self._validated_path(pending)

    def finish(self, owner_id):
        pending = self._pending
        if pending is None:
            return
        if owner_id != pending.owner_id:
            raise UploadAccessError("La carga no pertenece al usuario actual.")

        path = self._validated_path(pending)
        path.unlink(missing_ok=True)
        self._pending = None
        try:
            path.parent.rmdir()
        except FileNotFoundError:
            pass

    def _validated_path(self, pending):
        path = self.upload_root / pending.relative_path
        expected_dir = path.parent.resolve()
        if self.upload_root not in expected_dir.parents:
            raise UploadAccessError("El destino de carga está fuera del almacenamiento.")
        if path.is_symlink() or path.resolve().parent != expected_dir:
            raise UploadAccessError("El destino de carga no es seguro.")
        return path
