import os
import subprocess
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget, QGridLayout
)
from PyQt6.QtGui import QPixmap, QImageReader
from PyQt6.QtCore import Qt, QSize
from core.theme_manager import ThemeManager


class ResultViewerDialog(QDialog):
    def __init__(self, output_dir, parent=None, files=None):
        super().__init__(parent)
        self.output_dir = output_dir
        self.generated_files = list(files) if files else None
        self.setWindowTitle("Resultados del Proceso")
        self.setMinimumSize(700, 500)
        self._tm = ThemeManager.instance()
        self._colors = self._tm.app_colors()
        self.init_ui()
        self._apply_theme()

    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(15)

        title = QLabel("Proceso Completado")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"font-size: 18pt; font-weight: bold; color: {self._colors['text_main']};")
        self.layout.addWidget(title)

        subtitle = QLabel(f"Archivos guardados en: {self.output_dir}")
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(f"color: {self._colors['text_muted']};")
        self.layout.addWidget(subtitle)

        # Scroll Area for thumbnails
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet(
            f"QScrollArea {{ border: 1px solid {self._colors['border']}; border-radius: 10px; background: {self._colors['card']}; }}"
        )
        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet(f"background: {self._colors['card']};")
        self.grid = QGridLayout(self.scroll_content)
        self.grid.setSpacing(15)

        self.load_thumbnails()

        self.scroll.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll)

        # Footer buttons
        footer = QHBoxLayout()
        footer.addStretch()

        open_folder_btn = QPushButton("  Abrir Carpeta  ")
        open_folder_btn.setMinimumHeight(40)
        open_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_folder_btn.clicked.connect(self.open_folder)
        footer.addWidget(open_folder_btn)

        close_btn = QPushButton("  Cerrar  ")
        close_btn.setMinimumHeight(40)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)

        self.layout.addLayout(footer)

    def load_thumbnails(self):
        if self.generated_files:
            file_paths = [p for p in self.generated_files if os.path.isfile(p)]
        else:
            if not os.path.exists(self.output_dir):
                return
            names = [f for f in os.listdir(self.output_dir) if os.path.isfile(os.path.join(self.output_dir, f))]
            names.sort(key=lambda x: os.path.getmtime(os.path.join(self.output_dir, x)), reverse=True)
            file_paths = [os.path.join(self.output_dir, f) for f in names]

        cols = 4
        for i, file_path in enumerate(file_paths[:50]):  # Limitar a 50 para evitar lag
            file = os.path.basename(file_path)
            ext = os.path.splitext(file)[1].lower()

            item_widget = QWidget()
            item_layout = QVBoxLayout(item_widget)
            item_layout.setContentsMargins(5, 5, 5, 5)

            thumb_label = QLabel()
            thumb_label.setFixedSize(120, 120)
            thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            thumb_label.setStyleSheet(
                f"background-color: {self._colors['accent_soft']}; border: 1px solid {self._colors['border']}; border-radius: 8px;"
            )

            # Generate Thumbnail sin cargar la imagen completa en RAM
            if ext in ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.jfif', '.tiff', '.tif', '.gif', '.ico']:
                reader = QImageReader(file_path)
                reader.setAutoTransform(True)
                orig_size = reader.size()
                if orig_size.isValid():
                    reader.setScaledSize(orig_size.scaled(QSize(110, 110), Qt.AspectRatioMode.KeepAspectRatio))
                img = reader.read()
                if not img.isNull():
                    thumb_label.setPixmap(QPixmap.fromImage(img))
            else:
                thumb_label.setText("🎥" if ext in ['.mp4', '.mkv', '.avi', '.mov', '.webm'] else ("🎵" if ext in ['.mp3', '.wav', '.m4a', '.flac', '.ogg'] else "📄"))
                thumb_label.setStyleSheet(
                    f"background-color: {self._colors['accent_soft']}; border: 1px solid {self._colors['border']}; border-radius: 8px; font-size: 30pt;"
                )

            name_label = QLabel(file)
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setWordWrap(True)
            name_label.setStyleSheet(f"font-size: 9pt; color: {self._colors['text_main']};")

            item_layout.addWidget(thumb_label, alignment=Qt.AlignmentFlag.AlignCenter)
            item_layout.addWidget(name_label)

            row = i // cols
            col = i % cols
            self.grid.addWidget(item_widget, row, col)

    def open_folder(self):
        if not self.output_dir or not os.path.isdir(self.output_dir):
            return
        try:
            os.startfile(self.output_dir)
        except AttributeError:
            try:
                subprocess.Popen(["xdg-open", self.output_dir])
            except OSError:
                pass
        except OSError:
            pass

    def _apply_theme(self):
        c = self._colors
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c['bg']};
                color: {c['text_main']};
                font-family: "Segoe UI", "Inter", sans-serif;
            }}
        """)

        btn_style = f"""
            QPushButton {{
                background-color: {c['accent']};
                color: {c['accent_text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                font-weight: bold;
                padding: 0 20px;
            }}
            QPushButton:hover {{
                background-color: {c['accent_hover']};
            }}
        """
        secondary_btn_style = f"""
            QPushButton {{
                background-color: {c['accent_soft']};
                color: {c['text_main']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                font-weight: bold;
                padding: 0 20px;
            }}
            QPushButton:hover {{
                background-color: {c['border']};
            }}
        """
        for btn in self.findChildren(QPushButton):
            if "Cerrar" in btn.text():
                btn.setStyleSheet(secondary_btn_style)
            else:
                btn.setStyleSheet(btn_style)
