# 🎞️ UnifySuite — Multimedia Converter

Herramienta de conversión y edición multimedia standalone parte del ecosistema **UnifySuite**.
Convierte, comprime, recorta, amplifica y fusiona Audio, Video e Imágenes en modo individual o por lotes con aceleración por hardware (con fallback automático a CPU).

## Herramientas incluidas
- **Convertidor de Video**: MP4, MKV, AVI, MOV, WEBM + extracción de audio (MP3, WAV, FLAC, OGG, M4A)
- **Convertidor de Audio**: MP3, WAV, FLAC, OGG, M4A (entrada compatible con MPEG)
- **Convertidor de Imágenes**: PNG, JPG, WEBP, JFIF, ICO, BMP, TIFF, GIF
- **Compresor de Video**: Compresión por tamaño objetivo (Discord, WhatsApp, Correo, personalizado) o CRF y escalado de resolución
- **Creador de GIF**: Extracción de fragmentos de video con paleta óptima, FPS y resolución configurable (incluyendo ancho personalizado)
- **Cortador Multimedia**: Recorte de video y audio con visor y reproducción en tiempo real
- **Amplificador de Audio**: Ganancia de volumen y normalización EBU R128 con preescucha en vivo
- **Unificador Multimedia**: Fusión de múltiples clips de video o pistas de audio
- **Reescalador de Imágenes**: Redimensión por píxeles o porcentaje manteniendo relación de aspecto

## Instalación
```powershell
pip install -r requirements.txt
```

## Ejecución
```powershell
python main.py
```

## Requisitos
- Python 3.11+
- Windows 10/11
- FFmpeg se incluye automáticamente mediante `imageio-ffmpeg` (opcionalmente puedes usar tu propio FFmpeg en el `PATH` o vía `FFMPEG_PATH`)

> Parte del ecosistema [UnifySuite](https://github.com/UnifySuite)
