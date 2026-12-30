import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QFileDialog, QMessageBox, QComboBox, QHBoxLayout
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt

from apps.media_converter.converters.conversion import ImageFormats
from apps.media_converter.ui.output_utils import (
    BatchConversionWorker,
    open_output_folder,
    prepare_output_directory,
    unique_output_path,
)
from apps.media_converter.ui.ui_theme import (
    get_app_colors,
    get_button_style,
    get_combo_style,
    get_drop_label_style,
    get_soft_button_style,
    get_remove_button_style,
    get_convert_button_style,
    apply_window_theme,
    make_card_container,
)

IMAGE_FORMATS = ["png", "jpg", "webp", "jfif", "ico", "bmp", "tiff", "gif"]


class ImageDropLabel(QLabel):
    def __init__(self, on_image_dropped, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setText("Arrastra aquí una imagen")
        self.setStyleSheet(f"{get_drop_label_style()}min-height: 180px;")
        self.setAcceptDrops(True)
        self.image_path = None
        self.on_image_dropped = on_image_dropped
        self.allowed_extensions = ('.png', '.jpg', '.jpeg', '.jfif', '.bmp', '.webp', '.ico', '.tiff', '.tif', '.gif')

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            valid = any(
                url.toLocalFile().lower().endswith(self.allowed_extensions)
                for url in event.mimeData().urls()
            )
            if valid:
                event.acceptProposedAction()
            else:
                event.ignore()
        else:
            event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            valid_files = [
                url.toLocalFile()
                for url in event.mimeData().urls()
                if url.toLocalFile().lower().endswith(self.allowed_extensions)
            ]
            invalid_count = len(event.mimeData().urls()) - len(valid_files)
            if valid_files:
                self.on_image_dropped(valid_files)
            if invalid_count > 0:
                QMessageBox.warning(self, "Formato no soportado", f"{invalid_count} archivo(s) no son imágenes válidas para esta sección y fueron ignorados.")
        else:
            event.ignore()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if hasattr(self.main_window, 'open_batch_manager'):
                self.main_window.open_batch_manager()


class ImageConverter(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Convertidor de Imágenes")
        self.setGeometry(100, 100, 480, 560)
        apply_window_theme(self)
        self._colors = get_app_colors()
        self.init_ui()

    def init_ui(self):
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(26, 24, 26, 24)
        card, card_layout = make_card_container()

        top_layout = QHBoxLayout()
        back_btn = QPushButton("← Volver")
        back_btn.setFixedWidth(90)
        back_btn.clicked.connect(self.go_back)
        back_btn.setStyleSheet(get_soft_button_style())
        top_layout.addWidget(back_btn)
        top_layout.addStretch()
        card_layout.addLayout(top_layout)

        self.label = QLabel("Selecciona o arrastra una imagen para convertir")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet(f"color: {self._colors['text_main']}; font-size: 14pt; font-weight:600;")
        card_layout.addWidget(self.label)

        self.image_label = ImageDropLabel(self.on_image_dropped, self)
        card_layout.addWidget(self.image_label)

        combo_layout = QHBoxLayout()
        combo_layout.setContentsMargins(6, 6, 6, 6)
        combo_layout.setSpacing(14)
        self.from_combo = QComboBox()
        self.from_combo.addItems(IMAGE_FORMATS)
        self.from_combo.setEnabled(False)
        lbl_from = QLabel("Formato de origen:")
        lbl_from.setStyleSheet(f"color: {self._colors['text_muted']}; font-weight: 600; margin-right: 6px;")
        combo_layout.addWidget(lbl_from)
        combo_layout.addWidget(self.from_combo)
        combo_layout.addSpacing(15)

        self.to_combo = QComboBox()
        self.to_combo.addItems(IMAGE_FORMATS)
        lbl_to = QLabel("Formato de destino:")
        lbl_to.setStyleSheet(f"color: {self._colors['text_muted']}; font-weight: 600; margin-right: 6px;")
        combo_layout.addWidget(lbl_to)
        combo_layout.addWidget(self.to_combo)
        combo_layout.addStretch()
        card_layout.addLayout(combo_layout)

        self.select_button = QPushButton("Seleccionar Imagen")
        self.select_button.clicked.connect(self.select_image)
        self.select_button.setStyleSheet(get_button_style())
        card_layout.addWidget(self.select_button)

        self.select_folder_button = QPushButton("Seleccionar Carpeta")
        self.select_folder_button.clicked.connect(self.select_folder)
        self.select_folder_button.setStyleSheet(get_button_style())
        card_layout.addWidget(self.select_folder_button)

        self.remove_button = QPushButton("Quitar todo")
        self.remove_button.clicked.connect(self.remove_image)
        self.remove_button.setEnabled(False)
        self.remove_button.setStyleSheet(get_remove_button_style())
        card_layout.addWidget(self.remove_button)

        self.convert_button = QPushButton("Convertir Archivo")
        self.convert_button.clicked.connect(self.convert_image)
        self.convert_button.setEnabled(False)
        self.convert_button.setStyleSheet(get_convert_button_style())
        card_layout.addWidget(self.convert_button)

        self.from_combo.setStyleSheet(get_combo_style())
        self.to_combo.setStyleSheet(get_combo_style())

        self.layout.addWidget(card)
        self.setLayout(self.layout)
        self.image_path = None
        self.batch_files = []
        self.worker = None

    def open_batch_manager(self):
        if self.batch_files:
            from core.ui.batch_dialog import BatchDialog
            from PyQt6.QtWidgets import QDialog
            dialog = BatchDialog(self.batch_files, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.batch_files = dialog.get_files()
                if len(self.batch_files) == 0:
                    self.remove_image()
                else:
                    self._refresh_label_and_combos()

    def go_back(self):
        if hasattr(self, "parent_navigator") and self.parent_navigator:
            self.parent_navigator.go_home()
        else:
            self.close()

    def select_image(self):
        file_dialog = QFileDialog()
        file_paths, _ = file_dialog.getOpenFileNames(
            self,
            "Seleccionar Imágenes",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.jfif *.bmp *.webp *.ico *.tiff *.tif *.gif);;Todos los archivos (*.*)"
        )
        if file_paths:
            self.image_path = None
            for fp in file_paths:
                if fp not in self.batch_files:
                    self.batch_files.append(fp)
            self._refresh_label_and_combos()

    def on_image_dropped(self, file_paths):
        self.image_path = None
        for fp in file_paths:
            if fp not in self.batch_files:
                self.batch_files.append(fp)
        self._refresh_label_and_combos()

    def _refresh_label_and_combos(self):
        if not self.batch_files:
            return
        if len(self.batch_files) == 1:
            fp = self.batch_files[0]
            self.image_path = fp
            self.image_label.clear()
            pixmap = QPixmap(fp)
            self.image_label.setPixmap(pixmap.scaled(250, 250, Qt.AspectRatioMode.KeepAspectRatio))
            ext = os.path.splitext(fp)[1].lstrip('.').lower()
            if ext == 'jpeg':
                ext = 'jpg'
            elif ext == 'tif':
                ext = 'tiff'
            if ext in IMAGE_FORMATS:
                idx = self.from_combo.findText(ext)
                if idx != -1:
                    self.from_combo.setCurrentIndex(idx)
                self.from_combo.setEnabled(False)
                dests = [f for f in IMAGE_FORMATS if f != ext]
                self.to_combo.clear()
                self.to_combo.addItems(dests)
            else:
                self.from_combo.clear()
                self.from_combo.addItem(ext if ext else "desconocido")
                self.from_combo.setEnabled(False)
                self.to_combo.clear()
                self.to_combo.addItems(IMAGE_FORMATS)
        else:
            self.image_path = None
            self.image_label.clear()
            self.image_label.setText(f"{len(self.batch_files)} imágenes seleccionadas")
            self.from_combo.clear()
            self.from_combo.addItem("varios")
            self.to_combo.clear()
            self.to_combo.addItems(IMAGE_FORMATS)
        self.convert_button.setEnabled(True)
        self.remove_button.setEnabled(True)

    def select_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta de Imágenes")
        if not folder_path:
            return
        valid_exts = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".ico", ".tiff", ".tif", ".gif"}
        self.image_path = None
        try:
            entries = os.listdir(folder_path)
        except OSError as exc:
            QMessageBox.warning(self, "Error al leer carpeta", f"No se pudo acceder a la carpeta:\n{exc}")
            return
        for name in entries:
            file_path = os.path.join(folder_path, name)
            if os.path.isfile(file_path) and os.path.splitext(name)[1].lower() in valid_exts:
                if file_path not in self.batch_files:
                    self.batch_files.append(file_path)
        if not self.batch_files:
            QMessageBox.warning(self, "Sin archivos", "No se encontraron imágenes compatibles en la carpeta.")
            return
        self._refresh_label_and_combos()

    def remove_image(self):
        self.image_path = None
        self.batch_files = []
        self.image_label.clear()
        self.image_label.setText("Arrastra aquí una imagen")
        self.convert_button.setEnabled(False)
        self.remove_button.setEnabled(False)
        self.from_combo.clear()
        self.from_combo.addItems(IMAGE_FORMATS)
        self.from_combo.setCurrentIndex(0)
        self.from_combo.setEnabled(False)
        self.to_combo.clear()
        self.to_combo.addItems(IMAGE_FORMATS)

    def choose_output_folder(self):
        return QFileDialog.getExistingDirectory(self, "Seleccionar carpeta de salida")

    def convert_image(self):
        if not self.batch_files:
            QMessageBox.warning(self, "Advertencia", "Por favor selecciona una imagen primero.")
            return

        output_dir = self.choose_output_folder()
        if not output_dir:
            return

        output_dir = prepare_output_directory(
            self,
            output_dir,
            batch_count=len(self.batch_files),
            prefix="Conversion_Masiva_",
        )
        if not output_dir:
            return

        to_format = self.to_combo.currentText()
        total = len(self.batch_files)

        from core.ui.advanced_progress import AdvancedProgressDialog
        progress = AdvancedProgressDialog("Convirtiendo imágenes...", total, self)

        def _process_one(file_path, used_paths):
            from_format = os.path.splitext(file_path)[1].lstrip(".").lower()
            if from_format == "jpeg":
                from_format = "jpg"
            elif from_format == "tif":
                from_format = "tiff"
            if from_format == to_format:
                return "skipped", None, None
            nombre = os.path.splitext(os.path.basename(file_path))[0]
            ruta_destino = unique_output_path(output_dir, nombre, to_format, used_paths)
            result = ImageFormats.convertir(file_path, ruta_destino, to_format)
            if str(result).startswith("✅"):
                return "converted", ruta_destino, None
            return "failed", None, str(result)

        self.convert_button.setEnabled(False)
        self.worker = BatchConversionWorker(
            self.batch_files,
            _process_one,
            label_prefix="Convirtiendo imágenes...",
            parent=self,
        )
        progress.pause_toggled.connect(self.worker.set_paused)
        progress.cancel_requested.connect(self.worker.request_cancel)
        self.worker.progress.connect(lambda idx, text: (progress.setLabelText(text), progress.setValue(idx)))

        def _on_finished(summary: dict):
            progress.finish_and_close()
            self.convert_button.setEnabled(bool(self.batch_files))
            converted = summary["converted"]
            skipped = summary["skipped"]
            failed = summary["failed"]
            errors = summary["errors"]
            generated_files = summary["generated_files"]
            was_cancelled = summary["was_cancelled"]

            msg = f"Convertidos: {converted}\nFallidos: {failed}"
            if skipped > 0:
                msg += f"\n\nSe omitieron {skipped} imágenes porque ya estaban en formato {to_format.upper()}."
            if errors:
                preview = "\n".join(errors[:5])
                if len(errors) > 5:
                    preview += f"\n... y {len(errors) - 5} error(es) más."
                msg += f"\n\nDetalle de errores:\n{preview}"

            if was_cancelled:
                QMessageBox.warning(
                    self,
                    "Conversión Cancelada",
                    f"Proceso cancelado por el usuario.\nSe completaron {converted} archivos de {total} antes de cancelar.",
                )
            elif failed > 0 and converted == 0:
                QMessageBox.critical(self, "Error en la conversión", msg)
            else:
                QMessageBox.information(self, "Conversión de imágenes", msg)

            if converted > 0:
                try:
                    from core.ui.result_viewer import ResultViewerDialog
                    viewer = ResultViewerDialog(output_dir, self, files=generated_files)
                    viewer.exec()
                except Exception:
                    open_output_folder(output_dir)

        self.worker.finished_batch.connect(_on_finished)
        progress.show()
        self.worker.start()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageConverter()
    window.show()
    sys.exit(app.exec())
