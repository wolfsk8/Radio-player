# -*- coding: utf-8 -*-
"""Watcher de estilos .qss para hot-reload durante desarrollo.

Observa la carpeta ui/styles/ y recarga los estilos automaticamente
cada vez que se guarda un archivo .qss. No es necesario cerrar la app.
"""

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from PyQt6.QtCore import QObject, pyqtSignal
import time


class _ReloadSignal(QObject):
    """Puente thread-safe entre watchdog y Qt."""
    reload_requested = pyqtSignal()


class QssReloadHandler(FileSystemEventHandler):
    """Detecta cambios en archivos .qss y pide recargar."""

    def __init__(self, signal_emitter):
        super().__init__()
        self._signal = signal_emitter
        self._last_time = 0

    def on_modified(self, event):
        if event.src_path.endswith('.qss'):
            # Evitar recargas duplicadas (VS Code guarda varias veces)
            now = time.time()
            if now - self._last_time > 0.5:
                self._last_time = now
                self._signal.reload_requested.emit()


def start_style_watcher(window, styles_dir: str) -> Observer:
    """Inicia el watcher de archivos .qss.

    Args:
        window: QMainWindow donde aplicar los estilos
        styles_dir: ruta a la carpeta ui/styles/

    Returns:
        Observer que se puede detener con .stop()
    """
    from ui.theme import reload_styles

    # Puente de senales (vive en el hilo Qt)
    signal_bridge = _ReloadSignal()
    window._style_signal = signal_bridge  # Guardar referencia

    def _reload():
        if reload_styles(window):
            print("[HOT-RELOAD] Estilos recargados")
        else:
            print("[HOT-RELOAD] Error al recargar estilos")

    signal_bridge.reload_requested.connect(_reload)

    handler = QssReloadHandler(signal_bridge)
    observer = Observer()
    observer.schedule(handler, styles_dir, recursive=False)
    observer.daemon = True
    observer.start()
    print(f"[HOT-RELOAD] Observando: {styles_dir}")
    return observer
