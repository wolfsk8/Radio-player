# -*- coding: utf-8 -*-
"""Motor de audio basado en VLC para reproduccion de archivos."""

import vlc
import sys
from pathlib import Path
from mutagen import File as MutagenFile


class AudioEngine:
    """Controla la reproduccion de un archivo de audio usando VLC."""

    def __init__(self):
        args = ['--no-xlib', '--quiet']
        if sys.platform == 'win32':
            args.append('--aout=directsound')
        elif sys.platform == 'linux':
            args.append('--aout=pulse')
        self.instance = vlc.Instance(*args)
        self.player = self.instance.media_player_new()

        # Evento cuando termina el track
        events = self.player.event_manager()
        events.event_attach(vlc.EventType.MediaPlayerEndReached, self._on_end)

    def load(self, file_path: str) -> bool:
        """Carga un archivo de audio. Retorna True si fue exitoso."""
        path = Path(file_path)
        if not path.exists():
            return False

        # Liberar media anterior para no acumular en memoria
        old_media = self.player.get_media()
        
        media = self.instance.media_new(str(path))
        self.player.set_media(media)
        
        if old_media:
            old_media.release()
        self.current_path = str(path)

        # Leer duracion con mutagen (mas confiable que VLC antes de reproducir)
        self.current_duration_ms = get_duration_ms(str(path))
        return True

    def play(self):
        """Inicia o reanuda la reproduccion."""
        if self.current_path:
            self.player.play()

    def pause(self):
        """Pausa la reproduccion."""
        self.player.pause()

    def stop(self):
        """Detiene la reproduccion y vuelve al inicio."""
        self.player.stop()

    def toggle_play_pause(self):
        """Alterna entre play y pause."""
        state = self.get_state()
        if state == 'playing':
            self.pause()
        elif state == 'paused':
            self.play()
        elif self.current_path:
            self.play()

    def set_volume(self, volume: int):
        """Establece el volumen (0-100)."""
        self.player.audio_set_volume(max(0, min(100, volume)))

    def get_volume(self) -> int:
        """Retorna el volumen actual (0-100)."""
        return self.player.audio_get_volume()

    def get_position_ms(self) -> int:
        """Retorna la posicion actual en milisegundos."""
        pos = self.player.get_time()
        return max(0, pos) if pos >= 0 else 0

    def get_duration_ms(self) -> int:
        """Retorna la duracion total en milisegundos."""
        # Intentar obtener de VLC primero (mas preciso durante reproduccion)
        vlc_dur = self.player.get_length()
        if vlc_dur > 0:
            self.current_duration_ms = vlc_dur
        return self.current_duration_ms

    def set_position(self, position_pct: float):
        """Establece la posicion (0.0 a 1.0)."""
        self.player.set_position(max(0.0, min(1.0, position_pct)))

    def get_state(self) -> str:
        """Retorna el estado: 'playing', 'paused', 'stopped', 'ended'."""
        state = self.player.get_state()
        state_map = {
            vlc.State.Playing: 'playing',
            vlc.State.Paused: 'paused',
            vlc.State.Stopped: 'stopped',
            vlc.State.Ended: 'ended',
            vlc.State.NothingSpecial: 'stopped',
        }
        return state_map.get(state, 'stopped')

    def is_playing(self) -> bool:
        return self.get_state() == 'playing'

    def set_on_end(self, callback):
        """Registra callback para cuando termina el track."""
        self._on_end_callback = callback

    def _on_end(self, event):
        if self._on_end_callback:
            self._on_end_callback()

    def set_audio_output(self, device_id: str):
        """Cambia el dispositivo de salida de audio."""
        if not device_id:
            return
        module = 'directsound' if sys.platform == 'win32' else None
        self.player.audio_output_device_set(module, device_id)
        # VLC solo aplica el cambio al reiniciar reproducción
        state = self.get_state()
        if state in ('playing', 'paused'):
            pos = self.player.get_position()
            vol = self.player.audio_get_volume()
            self.player.stop()
            self.player.audio_output_device_set(module, device_id)
            self.player.play()
            self.player.audio_set_volume(vol)
            if pos > 0.0:
                self.player.set_position(pos)

    def get_audio_devices(self) -> list:
        """Lista dispositivos de salida disponibles."""
        devices = []
        mods = self.player.audio_output_device_enum()
        if mods:
            mod = mods
            while mod:
                mod_struct = mod.contents
                devices.append({
                    'id': mod_struct.device.decode('utf-8', errors='replace'),
                    'name': mod_struct.description.decode('utf-8', errors='replace'),
                })
                mod = mod_struct.next
            vlc.libvlc_audio_output_device_list_release(mods)
        return devices

    def release(self):
        """Libera los recursos de VLC."""
        self.player.stop()
        self.player.release()


def get_duration_ms(file_path: str) -> int:
    """Lee la duracion de un archivo con mutagen. Retorna ms."""
    try:
        audio = MutagenFile(file_path)
        if audio and audio.info:
            return int(audio.info.length * 1000)
    except Exception:
        pass
    return 0


def format_time(ms: int) -> str:
    """Convierte milisegundos a formato MM:SS o HH:MM:SS."""
    if ms < 0:
        ms = 0
    total_seconds = ms // 1000
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def format_time_hms(ms: int) -> str:
    """Siempre muestra HH:MM:SS."""
    if ms < 0:
        ms = 0
    total_seconds = ms // 1000
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
