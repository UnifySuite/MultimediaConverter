import datetime
import os
import tempfile
from PyQt6.QtWidgets import QFileDialog, QMessageBox


def normalize_output_dir(path: str) -> str:
    """Normalize a directory path (fixes mixed '/' and '\\' separators on Windows)."""
    return os.path.normpath(os.path.abspath(path))


def is_dir_writable(directory: str) -> bool:
    """Verify that files can be created and removed inside `directory`."""
    if not directory or not os.path.isdir(directory):
        return False
    try:
        fd, probe_path = tempfile.mkstemp(prefix=".unifysuite_probe_", dir=directory)
        os.close(fd)
        try:
            os.remove(probe_path)
        except OSError:
            pass
        return True
    except OSError:
        return False


def ensure_output_directory(
    base_dir: str,
    batch_count: int = 1,
    prefix: str = "Conversion_Masiva_",
) -> tuple[str | None, OSError | None]:
    """Normalize and prepare the target output directory.

    When `batch_count > 5`, creates a timestamped subfolder inside `base_dir`.
    If subfolder creation fails due to an OS/OneDrive quirk while `base_dir` itself
    is writable, falls back to `base_dir` instead of crashing.

    Returns `(resolved_dir, None)` on success, or `(None, os_error)` if the path
    cannot be created or written to.
    """
    normalized_base = normalize_output_dir(base_dir)

    try:
        os.makedirs(normalized_base, exist_ok=True)
    except OSError as exc:
        if not os.path.isdir(normalized_base):
            return None, exc

    if batch_count > 5:
        folder_name = prefix + datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        target_dir = os.path.normpath(os.path.join(normalized_base, folder_name))
        try:
            os.makedirs(target_dir, exist_ok=True)
            if is_dir_writable(target_dir):
                return target_dir, None
            return None, PermissionError(f"Sin permisos de escritura en: {target_dir}")
        except OSError as exc:
            if is_dir_writable(normalized_base):
                return normalized_base, None
            return None, exc

    if is_dir_writable(normalized_base):
        return normalized_base, None
    return None, PermissionError(f"Sin permisos de escritura en: {normalized_base}")


def prepare_output_directory(
    parent,
    base_dir: str,
    batch_count: int = 1,
    prefix: str = "Conversion_Masiva_",
) -> str | None:
    """Prepare the output directory with friendly error handling and folder re-selection."""
    current_dir = base_dir
    while current_dir:
        resolved_dir, err = ensure_output_directory(
            current_dir,
            batch_count=batch_count,
            prefix=prefix,
        )
        if resolved_dir:
            return resolved_dir

        reply = QMessageBox.warning(
            parent,
            "No se puede escribir en la carpeta de salida",
            (
                f"No se pudo crear o guardar archivos en:\n{normalize_output_dir(current_dir)}\n\n"
                f"Detalle: {err}\n\n"
                "En Windows esto suele ocurrir cuando la carpeta está protegida por "
                "'Acceso controlado a carpetas' (Seguridad de Windows), sincronizada con "
                "OneDrive o sin permisos de escritura.\n\n"
                "¿Deseas elegir otra carpeta de salida (por ejemplo, Descargas)?"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return None

        fallback_start = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(fallback_start):
            fallback_start = os.path.expanduser("~")
        current_dir = QFileDialog.getExistingDirectory(
            parent,
            "Seleccionar otra carpeta de salida",
            fallback_start,
        )

    return None
