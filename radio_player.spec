# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec para Radio Player.

Requisitos antes de compilar:
  1. Python 3.10+ instalado
  2. pip install pyinstaller PyQt6 python-vlc mutagen
  3. VLC 64-bit instalado (C:\\Program Files\\VideoLAN\\VLC)
     Descargar de: https://www.videolan.org/vlc/

Uso:
  pyinstaller radio_player.spec
"""

import os
import sys
import glob

# Ruta de VLC en Windows (ajustar si es diferente)
VLC_PATH = r"C:\Program Files\VideoLAN\VLC"

if not os.path.exists(VLC_PATH):
    # Intentar 32-bit
    VLC_PATH = r"C:\Program Files (x86)\VideoLAN\VLC"

if not os.path.exists(VLC_PATH):
    print("ERROR: No se encontro VLC instalado.")
    print("Instala VLC 64-bit desde https://www.videolan.org/vlc/")
    sys.exit(1)

# Recolectar DLLs de VLC
vlc_binaries = []
for dll in glob.glob(os.path.join(VLC_PATH, "*.dll")):
    vlc_binaries.append((dll, "."))

# Recolectar plugins de VLC
vlc_plugins = []
plugins_dir = os.path.join(VLC_PATH, "plugins")
if os.path.exists(plugins_dir):
    for root, dirs, files in os.walk(plugins_dir):
        for f in files:
            full = os.path.join(root, f)
            rel = os.path.relpath(root, VLC_PATH)
            vlc_plugins.append((full, rel))

# Recolectar datos de sounddevice (PortAudio)
sd_data = []
try:
    import sounddevice
    sd_path = os.path.dirname(sounddevice.__file__)
    # Buscar el binario de PortAudio dentro del paquete
    for f in os.listdir(sd_path):
        if f.endswith(('.dll', '.so', '.dylib')) or f == '_sounddevice_data':
            full = os.path.join(sd_path, f)
            if os.path.isdir(full):
                sd_data.append((full, f))
            else:
                sd_data.append((full, '.'))
except ImportError:
    pass

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=vlc_binaries + vlc_plugins,
    datas=[
        ("ui/styles/*.qss", "ui/styles"),
        ("assets/icon.png", "assets"),
        ("version.py", "."),
    ] + sd_data,
    hiddenimports=[
        "vlc",
        "mutagen",
        "mutagen.mp3",
        "mutagen.flac",
        "mutagen.oggvorbis",
        "mutagen.wavpack",
        "mutagen.aac",
        "mutagen.mp4",
        "sounddevice",
        "soundfile",
        "_sounddevice_data",
        "numpy",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["style_watcher"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="RadioPlayer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Sin consola (app de escritorio)
    icon="assets/icon.ico",  # Icono de la aplicacion
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="RadioPlayer",
)
