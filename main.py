# -*- coding: utf-8 -*-
"""Punto de entrada del Radio Player."""

import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)

    # Fuente por defecto
    font = QFont("Segoe UI", 11)
    app.setFont(font)

    # Nombre de la aplicacion
    app.setApplicationName("Radio Player")
    app.setOrganizationName("Radio Player")

    window = MainWindow()
    window.show()

    # Hot-reload de estilos (solo desarrollo)
    import os
    from style_watcher import start_style_watcher
    styles_dir = os.path.join(os.path.dirname(__file__), "ui", "styles")
    watcher = start_style_watcher(window, styles_dir)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
