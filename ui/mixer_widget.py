# -*- coding: utf-8 -*-
"""Widget de mixer expandible con controles de volumen y selector de dispositivo."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSlider, QComboBox, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont
from core.audio_engine import AudioEngine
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

        panel_layout.addStretch()

        self.panel.setVisible(False)
        layout.addWidget(self.panel)

        # Motor de audio del monitor (independiente)
        self.monitor_engine = AudioEngine()
        self.monitor_engine.set_volume(100)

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
            # Re-aplicar dispositivo y volumen DESPUÉS de play (VLC los ignora si van antes)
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
