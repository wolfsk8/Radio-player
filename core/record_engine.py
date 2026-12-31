# -*- coding: utf-8 -*-
"""Motor de grabación de audio independiente usando sounddevice + soundfile."""

import os
import sys
import threading
import numpy as np
import sounddevice as sd
import soundfile as sf
from datetime import datetime


class RecordEngine:
    """Captura audio desde un dispositivo de entrada y graba a WAV."""

    def __init__(self):
        self.is_recording = False
        self.sample_rate = 44100
        self.channels = 2
        self.gain = 1.0
        self.current_file = None
        self._stream = None
        self._writer = None
        self._device_id = None
        self._peak_level = 0.0
        self._lock = threading.Lock()

    def get_input_devices(self) -> list:
        devices = []
        for i, dev in enumerate(sd.query_devices()):
            if dev['max_input_channels'] > 0:
                devices.append({
                    'id': i,
                    'name': dev['name'],
                    'channels': dev['max_input_channels'],
                })
        return devices

    def set_device(self, device_id: int):
        self._device_id = device_id

    def set_gain(self, gain_pct: int):
        self.gain = (gain_pct / 100.0) * 2.0

    def get_peak_level(self) -> float:
        with self._lock:
            level = self._peak_level
        return level

    def start(self, output_dir: str) -> str:
        if self.is_recording and self._stream is not None:
            return self.current_file
        # Reset por si quedó en estado inconsistente
        self.is_recording = False

        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_file = os.path.join(output_dir, f"grabacion_{timestamp}.wav")

        # Detectar sample rate y canales del dispositivo
        dev_info = sd.query_devices(self._device_id if self._device_id is not None else sd.default.device[0])
        sr = int(dev_info['default_samplerate'])
        ch = min(self.channels, dev_info['max_input_channels'])

        self._writer = sf.SoundFile(
            self.current_file,
            mode='w',
            samplerate=sr,
            channels=ch,
            format='WAV',
            subtype='PCM_16',
        )

        device = self._device_id if self._device_id is not None else sd.default.device[0]
        self._stream = sd.InputStream(
            device=device,
            samplerate=sr,
            channels=ch,
            dtype='float32',
            blocksize=1024,
            callback=self._audio_callback,
        )

        self.is_recording = True
        self._stream.start()
        return self.current_file

    def stop(self) -> str:
        if not self.is_recording:
            return None

        self.is_recording = False

        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        if self._writer:
            self._writer.close()
            self._writer = None

        with self._lock:
            self._peak_level = 0.0

        return self.current_file

    def _audio_callback(self, indata, frames, time_info, status):
        if not self.is_recording or self._writer is None:
            return

        data = indata * self.gain
        data = np.clip(data, -1.0, 1.0)

        peak = float(np.max(np.abs(data)))
        with self._lock:
            self._peak_level = peak

        self._writer.write(data)

    def release(self):
        if self.is_recording:
            self.stop()