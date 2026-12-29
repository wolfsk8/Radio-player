# -*- coding: utf-8 -*-
"""Tema oscuro para la aplicacion de radio.

Los estilos estan separados en archivos .qss dentro de ui/styles/.
Este modulo solo define la paleta de colores y la funcion para cargarlos.
"""

import os
import re

# Paleta de colores
COLORS = {
    'bg_dark': '#1a1a1a',
    'bg_medium': '#242424',
    'bg_light': '#2e2e2e',
    'bg_lighter': '#383838',
    'bg_hover': '#444444',
    'border': '#3a3a3a',
    'border_light': '#505050',
    'text': '#e0e0e0',
    'text_dim': '#888888',
    'text_bright': '#ffffff',
    'accent': '#3b82f6',
    'accent_hover': '#60a5fa',
    'accent_dark': '#2563eb',
    'green': '#22c55e',
    'green_dark': '#16a34a',
    'red': '#ef4444',
    'red_dark': '#dc2626',
    'orange': '#f59e0b',
    'yellow': '#eab308',
    'slider_groove': '#404040',
    'slider_handle': '#3b82f6',
}

# Directorio de archivos .qss
_STYLES_DIR = os.path.join(os.path.dirname(__file__), "styles")

# Orden de carga: global primero, luego los especificos
_STYLE_FILES = [
    "global.qss",
    "deck.qss",
    "playlist.qss",
    "browser.qss",
    "mixer.qss",
]


def _replace_variables(qss_text: str) -> str:
    """Reemplaza @nombre_variable con el valor de COLORS."""
    def _replacer(match):
        name = match.group(1)
        return COLORS.get(name, match.group(0))
    return re.sub(r'@(\w+)', _replacer, qss_text)


def load_style(filename: str) -> str:
    """Carga un archivo .qss individual y reemplaza variables."""
    path = os.path.join(_STYLES_DIR, filename)
    with open(path, 'r', encoding='utf-8') as f:
        return _replace_variables(f.read())


def load_all_styles() -> str:
    """Carga y combina todos los archivos .qss en orden."""
    combined = []
    for filename in _STYLE_FILES:
        path = os.path.join(_STYLES_DIR, filename)
        if os.path.exists(path):
            combined.append(load_style(filename))
    return "\n\n".join(combined)


def reload_styles(window) -> bool:
    """Recarga los estilos y los aplica a la ventana.
    Util para desarrollo: editas el .qss, guardas, se actualiza.
    Retorna True si fue exitoso."""
    try:
        styles = load_all_styles()
        window.setStyleSheet(styles)
        return True
    except Exception as e:
        print(f"[THEME] Error recargando estilos: {e}")
        return False


# Para compatibilidad: cargar estilos al importar
# Asi main_window.py puede hacer: from ui.theme import DARK_THEME
try:
    DARK_THEME = load_all_styles()
except FileNotFoundError:
    # Si los .qss no existen aun, string vacio
    DARK_THEME = ""
