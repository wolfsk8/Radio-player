# -*- coding: utf-8 -*-
"""Gestion de playlists con calculo de tiempos para programacion de radio."""

import json
from pathlib import Path
from datetime import datetime, timedelta
from core.audio_engine import get_duration_ms, format_time, format_time_hms

# Formatos soportados
AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.ogg', '.opus', '.aac', '.wma', '.m4a'}


class Track:
    """Representa un archivo de audio en la playlist."""

    def __init__(self, file_path: str):
        self.path = file_path
        self.title = Path(file_path).stem
        self.duration_ms = get_duration_ms(file_path)

    def duration_str(self) -> str:
        return format_time(self.duration_ms)

    def to_dict(self) -> dict:
        return {'path': self.path, 'title': self.title, 'duration_ms': self.duration_ms}

    @classmethod
    def from_dict(cls, data: dict):
        track = cls.__new__(cls)
        track.path = data['path']
        track.title = data.get('title', Path(data['path']).stem)
        track.duration_ms = data.get('duration_ms', 0)
        return track


class Playlist:
    """Cola de reproduccion con calculo de tiempo total y hora de finalizacion."""

    def __init__(self):
        self.tracks: list[Track] = []
        self.current_index = -1
        self.name = "Sin nombre"

    def add_track(self, file_path: str) -> Track:
        """Agrega un track al final de la playlist."""
        track = Track(file_path)
        self.tracks.append(track)
        return track

    def add_tracks(self, file_paths: list) -> list:
        """Agrega varios tracks."""
        added = []
        for path in file_paths:
            if Path(path).suffix.lower() in AUDIO_EXTENSIONS:
                added.append(self.add_track(path))
        return added

    def remove_track(self, index: int):
        """Elimina un track por indice."""
        if 0 <= index < len(self.tracks):
            self.tracks.pop(index)
            if index < self.current_index:
                # Track eliminado estaba antes del actual: ajustar
                self.current_index -= 1
            elif self.current_index >= len(self.tracks):
                # Se elimino el ultimo y era el actual
                self.current_index = len(self.tracks) - 1

    def clear(self):
        """Limpia toda la playlist."""
        self.tracks.clear()
        self.current_index = -1

    def get_current(self) -> Track | None:
        if 0 <= self.current_index < len(self.tracks):
            return self.tracks[self.current_index]
        return None

    def get_next(self) -> Track | None:
        """Retorna el siguiente track sin avanzar el indice."""
        next_idx = self.current_index + 1
        if next_idx < len(self.tracks):
            return self.tracks[next_idx]
        return None

    def advance(self) -> Track | None:
        """Avanza al siguiente track y lo retorna."""
        self.current_index += 1
        if self.current_index < len(self.tracks):
            return self.tracks[self.current_index]
        self.current_index = len(self.tracks)
        return None

    def set_current(self, index: int):
        """Establece el track actual por indice."""
        if 0 <= index < len(self.tracks):
            self.current_index = index

    def move_track(self, from_idx: int, to_idx: int):
        """Mueve un track de posicion, ajustando current_index."""
        if 0 <= from_idx < len(self.tracks) and 0 <= to_idx < len(self.tracks):
            track = self.tracks.pop(from_idx)
            self.tracks.insert(to_idx, track)

            # Ajustar current_index para que siga apuntando al mismo track
            if self.current_index == from_idx:
                # El track que se movio ES el actual
                self.current_index = to_idx
            else:
                ci = self.current_index
                # Ajustar por el pop
                if ci > from_idx:
                    ci -= 1
                # Ajustar por el insert
                if ci >= to_idx:
                    ci += 1
                self.current_index = ci

    def total_duration_ms(self) -> int:
        """Duracion total de toda la playlist."""
        return sum(t.duration_ms for t in self.tracks)

    def remaining_duration_ms(self, from_index: int = -1) -> int:
        """Duracion restante desde un indice (inclusive)."""
        if from_index < 0:
            from_index = max(0, self.current_index)
        return sum(t.duration_ms for t in self.tracks[from_index:])

    def total_duration_str(self) -> str:
        return format_time_hms(self.total_duration_ms())

    def end_time_str(self) -> str:
        """Calcula a que hora termina la programacion."""
        remaining = self.remaining_duration_ms()
        end = datetime.now() + timedelta(milliseconds=remaining)
        return end.strftime("%H:%M:%S")

    def end_time_from_now(self) -> str:
        """Formato legible: 'Termina a las HH:MM'."""
        remaining = self.remaining_duration_ms()
        end = datetime.now() + timedelta(milliseconds=remaining)
        return end.strftime("%H:%M")

    # Guardar/cargar playlist
    def save(self, file_path: str):
        """Guarda la playlist en formato JSON."""
        data = {
            'name': self.name,
            'tracks': [t.to_dict() for t in self.tracks],
        }
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def load(self, file_path: str) -> bool:
        """Carga una playlist desde archivo JSON."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.name = data.get('name', Path(file_path).stem)
            self.tracks = [Track.from_dict(t) for t in data.get('tracks', [])]
            self.current_index = -1
            return True
        except Exception:
            return False

    def __len__(self):
        return len(self.tracks)
