@echo off
echo ============================================
echo   Radio Player - Build Script
echo ============================================
echo.

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no encontrado. Instala Python 3.10+
    pause
    exit /b 1
)

REM Instalar dependencias
echo [1/4] Instalando dependencias...
pip install pyinstaller PyQt6 python-vlc mutagen --quiet

REM Verificar VLC
if exist "C:\Program Files\VideoLAN\VLC\libvlc.dll" (
    echo [OK] VLC encontrado en Program Files
) else if exist "C:\Program Files (x86)\VideoLAN\VLC\libvlc.dll" (
    echo [OK] VLC encontrado en Program Files x86
) else (
    echo ERROR: VLC no encontrado. Instala VLC 64-bit desde:
    echo https://www.videolan.org/vlc/
    pause
    exit /b 1
)

REM Compilar con PyInstaller
echo.
echo [2/4] Compilando con PyInstaller...
pyinstaller radio_player.spec --noconfirm

if errorlevel 1 (
    echo ERROR: PyInstaller fallo
    pause
    exit /b 1
)

echo.
echo [3/4] Compilacion exitosa!
echo   Carpeta: dist\RadioPlayer\
echo.

REM Verificar Inno Setup
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
    echo [4/4] Generando instalador con Inno Setup...
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
    echo.
    echo ============================================
    echo   INSTALADOR GENERADO:
    echo   installer_output\RadioPlayer_v1.0.0_Setup.exe
    echo ============================================
) else (
    echo [4/4] Inno Setup no encontrado. Instala desde:
    echo   https://jrsoftware.org/isinfo.php
    echo.
    echo   Puedes compilar el instalador manualmente:
    echo   Abrir installer.iss con Inno Setup y compilar
    echo.
    echo   Mientras tanto, puedes usar dist\RadioPlayer\RadioPlayer.exe
)

echo.
pause
