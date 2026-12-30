import datetime
import os
import subprocess
import tempfile
import time
from typing import Callable
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QMessageBox


def open_output_folder(path: str) -> None:
    """Abre una carpeta en el explorador del sistema de forma segura."""
    if not path or not os.path.isdir(path):
        return
    try:
        os.startfile(path)
    except AttributeError:
        try:
            subprocess.Popen(["xdg-open", path])
        except OSError:
            pass
    except OSError:
        pass


def unique_output_path(
    output_dir: str,
    stem: str,
    ext: str,
    used_paths: set[str] | None = None,
) -> str:
    """Devuelve una ruta de salida sin colisiones dentro de `output_dir` y `used_paths`."""
    clean_ext = ext if ext.startswith(".") else f".{ext}" if ext else ""
    counter = 1
    while True:
        filename = f"{stem}{clean_ext}" if counter == 1 else f"{stem} ({counter}){clean_ext}"
        candidate = os.path.normpath(os.path.join(output_dir, filename))
        norm_key = os.path.normcase(os.path.abspath(candidate))
        in_used = used_paths is not None and norm_key in used_paths
        if not in_used and not os.path.exists(candidate):
            if used_paths is not None:
                used_paths.add(norm_key)
            return candidate
        counter += 1


class BatchConversionWorker(QThread):
    """Hilo genérico para procesar lotes de archivos sin bloquear la interfaz."""

    progress = pyqtSignal(int, str)
    finished_batch = pyqtSignal(dict)

    def __init__(
        self,
        items: list,
        process_item: Callable[[object, set[str]], tuple[str, str | None, str | None]],
        label_prefix: str = "Procesando...",
        parent=None,
    ):
        """
        `process_item(item, used_paths)` debe devolver `(status, output_path, error_msg)` donde:
        - `status` es `"converted"`, `"skipped"` o `"failed"`
        - `output_path` es la ruta generada (o `None`)
        - `error_msg` es el mensaje de error si falló (o `None`)
        """
        super().__init__(parent)
        self.items = list(items)
        self.process_item = process_item
        self.label_prefix = label_prefix
        self._paused = False
        self._cancelled = False

    def set_paused(self, paused: bool) -> None:
        self._paused = bool(paused)

    def request_cancel(self) -> None:
        self._cancelled = True
        self._paused = False

    def run(self) -> None:
        converted = 0
        skipped = 0
        failed = 0
        errors: list[str] = []
        generated_files: list[str] = []
        used_paths: set[str] = set()
        was_cancelled = False
        total = len(self.items)

        for idx, item in enumerate(self.items, start=1):
            while self._paused and not self._cancelled:
                time.sleep(0.05)

            if self._cancelled:
                was_cancelled = True
                break

            try:
                status, out_path, err_msg = self.process_item(item, used_paths)
            except Exception as exc:
                status, out_path, err_msg = "failed", None, f"{os.path.basename(str(item))}: {exc}"

            if status == "converted":
                converted += 1
                if out_path:
                    generated_files.append(out_path)
            elif status == "skipped":
                skipped += 1
            else:
                failed += 1
                if err_msg:
                    errors.append(err_msg)

            self.progress.emit(idx, f"{self.label_prefix} ({idx}/{total})")

        self.finished_batch.emit(
            {
                "converted": converted,
                "skipped": skipped,
                "failed": failed,
                "errors": errors,
                "generated_files": generated_files,
                "was_cancelled": was_cancelled,
                "total": total,
            }
        )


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
