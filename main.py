# -*- coding: utf-8 -*-
"""Punto de entrada del Radio Player."""

import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont, QIcon
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)

    # Fuente por defecto
    font = QFont("Segoe UI", 11)
    app.setFont(font)

    # Nombre de la aplicacion
    app.setApplicationName("Radio Player")
    app.setOrganizationName("RadioPlayer")

    # Ícono de la aplicación
    import os
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window = MainWindow()
    window.show()

    # Hot-reload de estilos (solo en desarrollo, no en .exe)
    watcher = None
    if not getattr(sys, 'frozen', False):
        import os
        from style_watcher import start_style_watcher
        styles_dir = os.path.join(os.path.dirname(__file__), "ui", "styles")
        watcher = start_style_watcher(window, styles_dir)

    # Verificar actualizaciones en segundo plano
    from core.updater import UpdateChecker
    checker = UpdateChecker()
    checker.update_available.connect(
        lambda ver, url: window.status.showMessage(
            f"Nueva version disponible: {ver} — Descarga: {url}", 15000
        )
    )
    checker.start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
