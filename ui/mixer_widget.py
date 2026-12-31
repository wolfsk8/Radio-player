# -*- coding: utf-8 -*-
"""Widget de mixer expandible con controles de volumen y selector de dispositivo."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSlider, QComboBox, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont
from core.audio_engine import AudioEngine
from core.record_engine import RecordEngine
from ui.vu_meter import VUMeter
import os
from pathlib import Path


class ChannelStrip(QWidget):
    """Un canal individual del mixer (vertical: label + slider + valor)."""

    volume_changed = pyqtSignal(int)

    def __init__(self, name: str, object_name: str = "", parent=None):
        super().__init__(parent)
        self.channel_name = name
        if object_name:
            self.setObjectName(object_name)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Nombre del canal
        self.name_label = QLabel(self.channel_name)
        self.name_label.setProperty("class", "channel_name")
        self.name_label.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.name_label)

        # Valor del volumen
        self.value_label = QLabel("80%")
        self.value_label.setProperty("class", "channel_value")
        self.value_label.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setFixedWidth(50)
        layout.addWidget(self.value_label)

        # Slider vertical
        self.slider = QSlider(Qt.Orientation.Vertical)
        self.slider.setRange(0, 100)
        self.slider.setValue(80)
        self.slider.setFixedHeight(120)
        self.slider.setToolTip(f"Volumen {self.channel_name}")
        self.slider.valueChanged.connect(self._on_value_changed)
        layout.addWidget(self.slider, alignment=Qt.AlignmentFlag.AlignCenter)

        # Boton mute
        self.btn_mute = QPushButton("M")
        self.btn_mute.setObjectName("btn_mute")
        self.btn_mute.setCheckable(True)
        self.btn_mute.setFixedSize(30, 24)
        self.btn_mute.setToolTip(f"Silenciar {self.channel_name}")
        self.btn_mute.clicked.connect(self._on_mute_toggle)
        layout.addWidget(self.btn_mute, alignment=Qt.AlignmentFlag.AlignCenter)

        self._last_volume = 80

    def _on_value_changed(self, value):
        self.value_label.setText(f"{value}%")
        self.volume_changed.emit(value)

    def _on_mute_toggle(self):
        if self.btn_mute.isChecked():
            self._last_volume = self.slider.value()
            self.slider.setValue(0)
        else:
            self.slider.setValue(self._last_volume)

    def set_value(self, value: int):
        self.slider.setValue(value)
        self.value_label.setText(f"{value}%")

    def get_value(self) -> int:
        return self.slider.value()


class MixerWidget(QWidget):
    """Panel de mixer expandible con canales de volumen y selector de dispositivo."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._expanded = False
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Boton para expandir/colapsar
        self.btn_toggle = QPushButton("MIXER")
        self.btn_toggle.setObjectName("mixer_toggle")
        self.btn_toggle.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.btn_toggle.setFixedHeight(28)
        self.btn_toggle.clicked.connect(self.toggle)
        layout.addWidget(self.btn_toggle)

        # Panel expandible
        self.panel = QWidget()
        self.panel.setObjectName("mixer_panel")
        panel_layout = QHBoxLayout(self.panel)
        panel_layout.setContentsMargins(12, 8, 12, 8)
        panel_layout.setSpacing(16)

        # Canal MASTER
        self.master_strip = ChannelStrip("MASTER", "channel_master")
        panel_layout.addWidget(self.master_strip)

        # Separador
        sep1 = QFrame()
        sep1.setObjectName("mixer_separator")
        sep1.setFrameShape(QFrame.Shape.VLine)
        panel_layout.addWidget(sep1)

        # Canal DECK A
        self.deck_a_strip = ChannelStrip("DECK A", "channel_deck_a")
        panel_layout.addWidget(self.deck_a_strip)

        # Canal DECK B
        self.deck_b_strip = ChannelStrip("DECK B", "channel_deck_b")
        panel_layout.addWidget(self.deck_b_strip)

        # Separador
        sep2 = QFrame()
        sep2.setObjectName("mixer_separator")
        sep2.setFrameShape(QFrame.Shape.VLine)
        panel_layout.addWidget(sep2)

        # Selector de dispositivo de audio
        device_panel = QWidget()
        device_panel.setObjectName("device_panel")
        device_layout = QVBoxLayout(device_panel)
        device_layout.setContentsMargins(0, 0, 0, 0)
        device_layout.setSpacing(8)

        dev_title = QLabel("Salida de Audio")
        dev_title.setObjectName("device_title")
        dev_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        device_layout.addWidget(dev_title)

        # Combo Deck A
        lbl_a = QLabel("Deck A:")
        lbl_a.setObjectName("device_label_a")
        device_layout.addWidget(lbl_a)
        self.combo_device_a = QComboBox()
        self.combo_device_a.setMinimumWidth(200)
        device_layout.addWidget(self.combo_device_a)

        # Combo Deck B
        lbl_b = QLabel("Deck B:")
        lbl_b.setObjectName("device_label_b")
        device_layout.addWidget(lbl_b)
        self.combo_device_b = QComboBox()
        self.combo_device_b.setMinimumWidth(200)
        device_layout.addWidget(self.combo_device_b)

        # Boton refrescar dispositivos
        self.btn_refresh_devices = QPushButton("Refrescar")
        self.btn_refresh_devices.setToolTip("Actualizar lista de dispositivos")
        self.btn_refresh_devices.setFixedHeight(26)
        device_layout.addWidget(self.btn_refresh_devices)

        device_layout.addStretch()
        panel_layout.addWidget(device_panel)

        # Separador
        sep3 = QFrame()
        sep3.setObjectName("mixer_separator")
        sep3.setFrameShape(QFrame.Shape.VLine)
        panel_layout.addWidget(sep3)

        # Canal MONITOR (volumen independiente del master)
        self.monitor_strip = ChannelStrip("MON", "channel_monitor")
        self.monitor_strip.set_value(100)
        self.monitor_strip.volume_changed.connect(self._on_monitor_volume)
        panel_layout.addWidget(self.monitor_strip)

        # Monitor
        monitor_panel = QWidget()
        monitor_panel.setObjectName("monitor_panel")
        monitor_layout = QVBoxLayout(monitor_panel)
        monitor_layout.setContentsMargins(0, 0, 0, 0)
        monitor_layout.setSpacing(6)

        mon_title = QLabel("MONITOR")
        mon_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        monitor_layout.addWidget(mon_title)

        self.monitor_track_label = QLabel("Sin audio")
        self.monitor_track_label.setFont(QFont("Segoe UI", 8))
        self.monitor_track_label.setWordWrap(True)
        self.monitor_track_label.setMaximumWidth(200)
        monitor_layout.addWidget(self.monitor_track_label)

        self.btn_monitor_stop = QPushButton("\u25A0 Stop")
        self.btn_monitor_stop.setFixedHeight(28)
        self.btn_monitor_stop.clicked.connect(self.monitor_stop)
        monitor_layout.addWidget(self.btn_monitor_stop)

        lbl_mon_dev = QLabel("Dispositivo:")
        lbl_mon_dev.setFont(QFont("Segoe UI", 8))
        monitor_layout.addWidget(lbl_mon_dev)
        self.combo_device_monitor = QComboBox()
        self.combo_device_monitor.setMinimumWidth(200)
        monitor_layout.addWidget(self.combo_device_monitor)

        monitor_layout.addStretch()
        panel_layout.addWidget(monitor_panel)

        # ===== SECCIÓN GRABACIÓN =====
        sep4 = QFrame()
        sep4.setObjectName("mixer_separator")
        sep4.setFrameShape(QFrame.Shape.VLine)
        panel_layout.addWidget(sep4)

        # VU Meter
        self.vu_meter = VUMeter()
        panel_layout.addWidget(self.vu_meter)

        # Canal REC (ganancia de entrada)
        self.rec_strip = ChannelStrip("REC", "channel_rec")
        self.rec_strip.set_value(80)
        self.rec_strip.volume_changed.connect(self._on_rec_gain)
        panel_layout.addWidget(self.rec_strip)

        # Panel de controles de grabación
        rec_panel = QWidget()
        rec_panel.setObjectName("rec_panel")
        rec_layout = QVBoxLayout(rec_panel)
        rec_layout.setContentsMargins(0, 0, 0, 0)
        rec_layout.setSpacing(6)

        rec_title = QLabel("GRABACIÓN")
        rec_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        rec_layout.addWidget(rec_title)

        # Combo dispositivo de entrada
        lbl_rec_dev = QLabel("Entrada:")
        lbl_rec_dev.setFont(QFont("Segoe UI", 8))
        rec_layout.addWidget(lbl_rec_dev)
        self.combo_device_rec = QComboBox()
        self.combo_device_rec.setMinimumWidth(200)
        self.combo_device_rec.currentIndexChanged.connect(self._on_rec_device_changed)
        rec_layout.addWidget(self.combo_device_rec)

        # Botón REC (redondo, parpadea rojo)
        self.btn_rec = QPushButton("⏺")
        self.btn_rec.setObjectName("btn_rec")
        self.btn_rec.setFixedSize(40, 40)
        self.btn_rec.setFont(QFont("Segoe UI", 16))
        self.btn_rec.setToolTip("Iniciar / Detener grabación")
        self.btn_rec.setCheckable(True)
        self.btn_rec.clicked.connect(self._on_rec_toggle)
        rec_layout.addWidget(self.btn_rec, alignment=Qt.AlignmentFlag.AlignCenter)

        # Label de tiempo grabando
        self.rec_time_label = QLabel("00:00:00")
        self.rec_time_label.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.rec_time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rec_layout.addWidget(self.rec_time_label)

        # Label del archivo
        self.rec_file_label = QLabel("")
        self.rec_file_label.setFont(QFont("Segoe UI", 7))
        self.rec_file_label.setWordWrap(True)
        self.rec_file_label.setMaximumWidth(200)
        rec_layout.addWidget(self.rec_file_label)

        rec_layout.addStretch()
        panel_layout.addWidget(rec_panel)

        panel_layout.addStretch()

        self.panel.setVisible(False)
        layout.addWidget(self.panel)

        # Motor de audio del monitor (independiente)
        self.monitor_engine = AudioEngine()
        self.monitor_engine.set_volume(100)

        # Motor de grabación (independiente)
        self.record_engine = RecordEngine()

        # Timer para actualizar VU meter y tiempo de grabación
        self._rec_timer = QTimer()
        self._rec_timer.setInterval(50)  # 20fps para VU meter
        self._rec_timer.timeout.connect(self._update_rec_ui)

        # Timer para parpadeo del botón REC
        self._blink_timer = QTimer()
        self._blink_timer.setInterval(500)
        self._blink_timer.timeout.connect(self._blink_rec)
        self._blink_state = False
        self._rec_start_time = None

    def toggle(self):
        """Expande o colapsa el mixer."""
        self._expanded = not self._expanded
        self.panel.setVisible(self._expanded)
        if self._expanded:
            self.btn_toggle.setText("MIXER [v]")
        else:
            self.btn_toggle.setText("MIXER")

    def populate_devices(self, devices: list[dict]):
        """Llena los combos con la lista de dispositivos de audio."""
        self.combo_device_a.clear()
        self.combo_device_b.clear()
        self.combo_device_monitor.clear()
        self.combo_device_a.addItem("(Por defecto)", "")
        self.combo_device_b.addItem("(Por defecto)", "")
        self.combo_device_monitor.addItem("(Por defecto)", "")
        for dev in devices:
            self.combo_device_a.addItem(dev['name'], dev['id'])
            self.combo_device_b.addItem(dev['name'], dev['id'])
            self.combo_device_monitor.addItem(dev['name'], dev['id'])

    def monitor_play(self, file_path: str):
        """Reproduce un archivo en el monitor para pre-escucha."""
        self.monitor_engine.stop()
        if self.monitor_engine.load(file_path):
            self.monitor_engine.play()
            self.monitor_track_label.setText(Path(file_path).stem)
            # Re-aplicar dispositivo y volumen DESPUÉS de play (VLC los ignora antes)
            dev_id = self.combo_device_monitor.currentData()
            vol = self.monitor_strip.get_value()
            def _apply():
                if dev_id:
                    self.monitor_engine.set_audio_output(dev_id)
                self.monitor_engine.set_volume(vol)
            QTimer.singleShot(150, _apply)

    def monitor_stop(self):
        """Detiene el monitor."""
        self.monitor_engine.stop()
        self.monitor_track_label.setText("Sin audio")

    def _on_monitor_volume(self, value: int):
        """Ajusta el volumen del monitor (independiente del master)."""
        self.monitor_engine.set_volume(value)

    def cleanup_monitor(self):
        """Libera recursos del monitor."""
        self.monitor_engine.release()

    def populate_input_devices(self):
        """Llena el combo de dispositivos de entrada."""
        self.combo_device_rec.clear()
        self.combo_device_rec.addItem("(Por defecto)", -1)
        for dev in self.record_engine.get_input_devices():
            self.combo_device_rec.addItem(dev['name'], dev['id'])

    def _on_rec_device_changed(self, index):
        dev_id = self.combo_device_rec.currentData()
        if dev_id is not None and dev_id >= 0:
            self.record_engine.set_device(dev_id)
        else:
            self.record_engine.set_device(None)

    def _on_rec_gain(self, value: int):
        self.record_engine.set_gain(value)

    def _on_rec_toggle(self):
        if self.btn_rec.isChecked():
            self._start_recording()
        else:
            self._stop_recording()

    def _start_recording(self):
        if os.name == 'nt':
            rec_dir = os.path.join(os.environ.get('APPDATA', '.'), 'RadioPlayer', 'recordings')
        else:
            rec_dir = os.path.join(str(Path.home()), '.radio_player', 'recordings')
        try:
            filepath = self.record_engine.start(rec_dir)
            if not filepath:
                self.btn_rec.setChecked(False)
                return
            self.rec_file_label.setText(Path(filepath).name)
            from datetime import datetime
            self._rec_start_time = datetime.now()
            self._rec_timer.start()
            self._blink_timer.start()
        except Exception as e:
            print(f"Error al grabar: {e}")
            self.record_engine.is_recording = False
            self.btn_rec.setChecked(False)
            self.rec_file_label.setText(f"Error: {e}")

    def _stop_recording(self):
        filepath = self.record_engine.stop()
        self._rec_timer.stop()
        self._blink_timer.stop()
        self._blink_state = False
        self.btn_rec.setStyleSheet("")
        self.vu_meter.set_level(0)
        self._rec_start_time = None
        self.rec_time_label.setText("00:00:00")

        if filepath and os.path.exists(filepath):
            from PyQt6.QtWidgets import QFileDialog
            dest, _ = QFileDialog.getSaveFileName(
                self,
                "Guardar grabación como",
                filepath,
                "Audio WAV (*.wav)"
            )
            if dest and dest != filepath:
                import shutil
                shutil.move(filepath, dest)
                self.rec_file_label.setText(Path(dest).name)
            elif not dest:
                self.rec_file_label.setText(f"Guardado: {Path(filepath).name}")

    def _update_rec_ui(self):
        # Actualizar VU meter
        level = self.record_engine.get_peak_level()
        self.vu_meter.set_level(level)
        # Actualizar tiempo
        if self._rec_start_time:
            from datetime import datetime
            elapsed = datetime.now() - self._rec_start_time
            total_secs = int(elapsed.total_seconds())
            h = total_secs // 3600
            m = (total_secs % 3600) // 60
            s = total_secs % 60
            self.rec_time_label.setText(f"{h:02d}:{m:02d}:{s:02d}")

    def _blink_rec(self):
        self._blink_state = not self._blink_state
        if self._blink_state:
            self.btn_rec.setStyleSheet("background-color: #cc0000; border-radius: 20px; color: white;")
        else:
            self.btn_rec.setStyleSheet("background-color: #660000; border-radius: 20px; color: white;")

    def cleanup_record(self):
        """Libera recursos de grabación."""
        self.record_engine.release()