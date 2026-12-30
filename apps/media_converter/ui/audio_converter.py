import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QFileDialog, QMessageBox, QComboBox, QHBoxLayout
)
from PyQt6.QtCore import Qt
from apps.media_converter.converters import conversion as Conversion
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
    get_ffmpeg_button_style,
    apply_window_theme,
    make_card_container,
)

AUDIO_FORMATS = ["mp3", "wav", "flac", "ogg", "m4a"]


class FileDropLabel(QLabel):
    def __init__(self, on_file_dropped, allowed_extensions, section_name, parent=None, placeholder="Arrastra aquí un archivo"):
        super().__init__(parent)
        self.main_window = parent
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setText(placeholder)
        self.setStyleSheet(f"{get_drop_label_style()}min-height: 140px;")
        self.setAcceptDrops(True)
        self.file_path = None
        self.on_file_dropped = on_file_dropped
        self.allowed_extensions = tuple(ext.lower() for ext in allowed_extensions)
        self.section_name = section_name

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
                self.on_file_dropped(valid_files)
            if invalid_count > 0:
                QMessageBox.warning(
                    self,
                    "Formato no soportado",
                    f"{invalid_count} archivo(s) no son compatibles con el convertidor de {self.section_name} y fueron ignorados.",
                )
        else:
            event.ignore()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if hasattr(self.main_window, 'open_batch_manager'):
                self.main_window.open_batch_manager()


class AudioConverter(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Convertidor de Audio")
        self.setGeometry(120, 120, 480, 420)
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
        ffmpeg_btn = QPushButton("Configurar FFmpeg")
        ffmpeg_btn.setFixedWidth(160)
        ffmpeg_btn.clicked.connect(self.show_ffmpeg_help)
        ffmpeg_btn.setStyleSheet(get_ffmpeg_button_style())
        top_layout.addWidget(ffmpeg_btn)
        card_layout.addLayout(top_layout)

        self.label = QLabel("Selecciona o arrastra un archivo de audio para convertir")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet(f"color: {self._colors['text_main']}; font-size: 14pt; font-weight:600;")
        card_layout.addWidget(self.label)

        self.file_label = FileDropLabel(
            self.on_file_dropped,
            [".mp3", ".wav", ".flac", ".ogg", ".m4a", ".mpeg"],
            "audio",
            self,
            placeholder="Arrastra aquí un archivo de audio",
        )
        card_layout.addWidget(self.file_label)

        combo_layout = QHBoxLayout()
        combo_layout.setContentsMargins(6, 6, 6, 6)
        combo_layout.setSpacing(14)
        self.from_combo = QComboBox()
        self.from_combo.addItems(AUDIO_FORMATS)
        self.from_combo.setEnabled(False)
        lbl_from = QLabel("Formato de origen:")
        lbl_from.setStyleSheet(f"color: {self._colors['text_muted']}; font-weight: 600; margin-right: 6px;")
        combo_layout.addWidget(lbl_from)
        combo_layout.addWidget(self.from_combo)
        combo_layout.addSpacing(15)

        self.to_combo = QComboBox()
        self.to_combo.addItems(AUDIO_FORMATS)
        lbl_to = QLabel("Formato de destino:")
        lbl_to.setStyleSheet(f"color: {self._colors['text_muted']}; font-weight: 600; margin-right: 6px;")
        combo_layout.addWidget(lbl_to)
        combo_layout.addWidget(self.to_combo)
        combo_layout.addStretch()

        card_layout.addLayout(combo_layout)

        self.select_button = QPushButton("Seleccionar Archivo")
        self.select_button.clicked.connect(self.select_file)
        self.select_button.setStyleSheet(get_button_style())
        card_layout.addWidget(self.select_button)

        self.select_folder_button = QPushButton("Seleccionar Carpeta")
        self.select_folder_button.clicked.connect(self.select_folder)
        self.select_folder_button.setStyleSheet(get_button_style())
        card_layout.addWidget(self.select_folder_button)

        self.remove_button = QPushButton("Quitar todo")
        self.remove_button.clicked.connect(self.remove_file)
        self.remove_button.setEnabled(False)
        self.remove_button.setStyleSheet(get_remove_button_style())
        card_layout.addWidget(self.remove_button)

        self.convert_button = QPushButton("Convertir Archivo")
        self.convert_button.clicked.connect(self.convert_file)
        self.convert_button.setEnabled(False)
        self.convert_button.setStyleSheet(get_convert_button_style())
        card_layout.addWidget(self.convert_button)

        self.from_combo.setStyleSheet(get_combo_style())
        self.to_combo.setStyleSheet(get_combo_style())

        self.layout.addWidget(card)
        self.setLayout(self.layout)
        self.file_path = None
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
                    self.remove_file()
                else:
                    self._refresh_label_and_combos()

    def select_file(self):
        file_dialog = QFileDialog()
        file_paths, _ = file_dialog.getOpenFileNames(
            self, "Seleccionar Archivos de Audio", "", "Audio (*.mp3 *.wav *.flac *.ogg *.m4a *.mpeg)"
        )
        if file_paths:
            self.file_path = None
            for fp in file_paths:
                if fp not in self.batch_files:
                    self.batch_files.append(fp)
            self._refresh_label_and_combos()

    def on_file_dropped(self, file_paths):
        self.file_path = None
        for fp in file_paths:
            if fp not in self.batch_files:
                self.batch_files.append(fp)
        self._refresh_label_and_combos()

    def _refresh_label_and_combos(self):
        if not self.batch_files:
            return
        if len(self.batch_files) == 1:
            self.file_label.setText(os.path.basename(self.batch_files[0]))
            ext = os.path.splitext(self.batch_files[0])[1].lstrip('.').lower()
            if ext == 'mpeg':
                ext = 'mp3'
            if ext in AUDIO_FORMATS:
                idx = self.from_combo.findText(ext)
                if idx != -1:
                    self.from_combo.setCurrentIndex(idx)
                self.from_combo.setEnabled(False)
                dests = [f for f in AUDIO_FORMATS if f != ext]
                self.to_combo.clear()
                self.to_combo.addItems(dests)
        else:
            self.file_label.setText(f"{len(self.batch_files)} audios seleccionados")
            self.from_combo.clear()
            self.from_combo.addItem("varios")
            self.to_combo.clear()
            self.to_combo.addItems(AUDIO_FORMATS)
        self.convert_button.setEnabled(True)
        self.remove_button.setEnabled(True)

    def select_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta de Audio")
        if not folder_path:
            return

        valid_exts = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".mpeg"}
        self.file_path = None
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
            QMessageBox.warning(self, "Sin archivos", "No se encontraron audios compatibles en la carpeta.")
            return
        self._refresh_label_and_combos()

    def remove_file(self):
        self.file_path = None
        self.batch_files = []
        self.file_label.setText("Arrastra aquí un archivo de audio")
        self.convert_button.setEnabled(False)
        self.remove_button.setEnabled(False)
        self.from_combo.clear()
        self.from_combo.addItems(AUDIO_FORMATS)
        self.from_combo.setCurrentIndex(0)
        self.from_combo.setEnabled(False)
        self.to_combo.clear()
        self.to_combo.addItems(AUDIO_FORMATS)

    def choose_output_folder(self):
        return QFileDialog.getExistingDirectory(self, "Seleccionar carpeta de salida")

    def convert_file(self):
        if not self.batch_files:
            QMessageBox.warning(self, "Advertencia", "Por favor selecciona un archivo primero.")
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
        progress = AdvancedProgressDialog("Convirtiendo audios...", total, self)

        def _process_one(source, used_paths):
            from_format = os.path.splitext(source)[1].lstrip(".").lower()
            if from_format == "mpeg":
                from_format = "mp3"
            if from_format == to_format:
                return "skipped", None, None
            base = os.path.splitext(os.path.basename(source))[0]
            destino_path = unique_output_path(output_dir, base, to_format, used_paths)
            result = Conversion.AudioFormats.convertir(source, destino_path, formato_destino=to_format)
            if str(result).startswith("✅"):
                return "converted", destino_path, None
            return "failed", None, str(result)

        self.convert_button.setEnabled(False)
        self.worker = BatchConversionWorker(
            self.batch_files,
            _process_one,
            label_prefix="Convirtiendo audios...",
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
            was_cancelled = summary["was_cancelled"]

            msg = f"Convertidos: {converted}\nFallidos: {failed}"
            if skipped > 0:
                msg += f"\n\nSe omitieron {skipped} audios porque ya estaban en formato {to_format.upper()}."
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
                QMessageBox.information(self, "Conversión de audio", msg)

            if converted > 0:
                open_output_folder(output_dir)

        self.worker.finished_batch.connect(_on_finished)
        progress.show()
        self.worker.start()

    def go_back(self):
        if hasattr(self, "parent_navigator") and self.parent_navigator:
            self.parent_navigator.go_home()
        else:
            self.close()

    def show_ffmpeg_help(self):
        QMessageBox.information(
            self,
            "Configurar FFmpeg",
            "FFmpeg es necesario para convertir audio y video.\n\n"
            "Instalación recomendada (PowerShell):\n"
            "winget install \"FFmpeg (Essentials Build)\"\n\n"
            "Si ya lo tienes, también puedes definir:\n"
            "FFMPEG_PATH=C:\\ruta\\a\\ffmpeg.exe",
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AudioConverter()
    window.show()
    sys.exit(app.exec())
