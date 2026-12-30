# -*- coding: utf-8 -*-
"""Verificador de actualizaciones contra GitHub Releases."""

import json
import urllib.request
from PyQt6.QtCore import QThread, pyqtSignal
from version import APP_VERSION, GITHUB_REPO


def _parse_version(v: str) -> tuple:
    """Convierte '1.2.3' en (1, 2, 3) para comparar."""
    try:
        return tuple(int(x) for x in v.lstrip("v").split("."))
    except ValueError:
        return (0, 0, 0)


class UpdateChecker(QThread):
    """Hilo que consulta GitHub para ver si hay una version nueva."""

    # Emite (version_nueva, url_descarga) si hay actualización
    update_available = pyqtSignal(str, str)

    def run(self):
        try:
            url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
            req = urllib.request.Request(url, headers={"User-Agent": "RadioPlayer"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            tag = data.get("tag_name", "")
            remote = _parse_version(tag)
            local = _parse_version(APP_VERSION)

            if remote > local:
                # Buscar el .exe en los assets, si no, link a la release
                download_url = data.get("html_url", "")
                for asset in data.get("assets", []):
                    if asset["name"].lower().endswith((".exe", ".msi")):
                        download_url = asset["browser_download_url"]
                        break
                self.update_available.emit(tag, download_url)
        except Exception:
            pass  # Sin conexion o error: silencioso
