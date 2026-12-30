from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QMessageBox
from PyQt6.QtCore import Qt, pyqtSignal
from core.theme_manager import ThemeManager


class AdvancedProgressDialog(QDialog):
    pause_toggled = pyqtSignal(bool)
    cancel_requested = pyqtSignal()

    def __init__(self, title, total, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(420, 175)
        self.resize(440, 185)
        self._allow_close = False

        # Ocultar el botón de cerrar para forzar el uso del botón Cancelar
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowTitleHint)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

        c = ThemeManager.instance().app_colors()
        self._colors = c

        self.setStyleSheet(f"""
            QDialog {{ background-color: {c['bg']}; color: {c['text_main']}; }}
            QLabel {{ color: {c['text_main']}; font-size: 10.5pt; font-weight: bold; background: transparent; }}
            QProgressBar {{
                border: 1px solid {c['border']};
                border-radius: 6px;
                text-align: center;
                background-color: {c['card']};
                color: {c['text_main']};
                min-height: 22px;
            }}
            QProgressBar::chunk {{
                background-color: {c['accent']};
                border-radius: 5px;
            }}
            QPushButton {{
                background-color: {c['card']};
                color: {c['text_main']};
                border-radius: 8px;
                padding: 8px 16px;
                border: 1px solid {c['border']};
                font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {c['accent_soft']}; }}
            QPushButton#cancelBtn {{ background-color: #e74c3c; border-color: #c0392b; color: white; }}
            QPushButton#cancelBtn:hover {{ background-color: #ff6b6b; }}
            QPushButton:disabled {{ background-color: {c['accent_soft']}; border-color: {c['border']}; color: {c['text_muted']}; }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        self.label = QLabel("Preparando...")
        self.label.setWordWrap(True)
        layout.addWidget(self.label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, max(1, total))
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        # Botones
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.pause_btn = QPushButton("Pausar")
        self.pause_btn.setObjectName("pauseBtn")
        self.pause_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pause_btn.clicked.connect(self.toggle_pause)
        btn_layout.addWidget(self.pause_btn)

        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.request_cancel)
        btn_layout.addWidget(self.cancel_btn)

        layout.addLayout(btn_layout)

        self.is_paused = False
        self.is_cancelled = False
        self._base_text = "Procesando..."
        self._apply_pause_btn_style()

    def _apply_pause_btn_style(self):
        c = self._colors
        if self.is_paused:
            self.pause_btn.setStyleSheet(f"""
                QPushButton {{ background-color: #27ae60; border: 1px solid #1e8449; color: white; border-radius: 8px; padding: 8px 16px; font-weight: bold; }}
                QPushButton:hover {{ background-color: #2ecc71; }}
                QPushButton:disabled {{ background-color: {c['accent_soft']}; border-color: {c['border']}; color: {c['text_muted']}; }}
            """)
        else:
            self.pause_btn.setStyleSheet(f"""
                QPushButton {{ background-color: #e67e22; border: 1px solid #ca6f1e; color: white; border-radius: 8px; padding: 8px 16px; font-weight: bold; }}
                QPushButton:hover {{ background-color: #f39c12; }}
                QPushButton:disabled {{ background-color: {c['accent_soft']}; border-color: {c['border']}; color: {c['text_muted']}; }}
            """)

    def setLabelText(self, text):
        self._base_text = text
        if self.is_paused:
            self.label.setText(text + " (PAUSADO)")
        else:
            self.label.setText(text)

    def setValue(self, value):
        self.progress_bar.setValue(value)

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        self._apply_pause_btn_style()
        if self.is_paused:
            self.pause_btn.setText("Reanudar")
            self.label.setText(self._base_text + " (PAUSADO)")
        else:
            self.pause_btn.setText("Pausar")
            self.label.setText(self._base_text)
        self.pause_toggled.emit(self.is_paused)

    def request_cancel(self):
        reply = QMessageBox.question(
            self,
            "Confirmar Cancelación",
            "¿Estás seguro de que deseas cancelar?\nSe terminará el archivo actual y se abortará el resto.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.is_cancelled = True
            self.label.setText("Cancelando... Por favor espera.")
            self.pause_btn.setEnabled(False)
            self.cancel_btn.setEnabled(False)
            self.cancel_requested.emit()

    def finish_and_close(self):
        self._allow_close = True
        self.close()

    def reject(self):
        # Evitar que la tecla Escape cierre el diálogo en mitad del proceso
        if self._allow_close:
            super().reject()
        else:
            self.request_cancel()

    def closeEvent(self, event):
        if self._allow_close:
            super().closeEvent(event)
        else:
            event.ignore()
            self.request_cancel()
