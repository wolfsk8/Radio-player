# -*- coding: utf-8 -*-
"""Widget de deck para reproduccion de audio (Deck A / Deck B)."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSlider, QFrame, QStyle
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from core.audio_engine import AudioEngine, format_time
from ui.theme import COLORS


class DeckWidget(QWidget):
    """Un reproductor individual con controles de transporte y volumen."""

    # Senales
    track_ended = pyqtSignal()          # Cuando termina el track
    request_next = pyqtSignal()         # Pide el siguiente track de la playlist
    playback_started = pyqtSignal()     # Emitido cuando arranca reproduccion

    def __init__(self, name: str = "DECK A", parent=None):
        super().__init__(parent)
        self.deck_name = name
        self.engine = AudioEngine()
        self.repeat_enabled = False
        self._seeking = False

        self.engine.set_on_end(self._on_track_end)
        self._build_ui()

        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self._update_display)
        # No iniciar — se activa solo cuando hay reproducción

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(6)

        # Nombre del deck
        header = QHBoxLayout()
        self.deck_label = QLabel(self.deck_name)
        self.deck_label.setObjectName("deck_label")
        self.deck_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        header.addWidget(self.deck_label)

        # Indicador de estado
        self.state_label = QLabel("DETENIDO")
        self.state_label.setObjectName("state_label")
        self.state_label.setFont(QFont("Segoe UI", 9))
        self.state_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        header.addWidget(self.state_label)
        layout.addLayout(header)

        # Titulo del track
        self.title_label = QLabel("Sin archivo cargado")
        self.title_label.setObjectName("title_label")
        self.title_label.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.title_label.setWordWrap(False)
        layout.addWidget(self.title_label)

        # Tiempo: posicion / duracion
        time_layout = QHBoxLayout()
        self.time_elapsed = QLabel("00:00")
        self.time_elapsed.setObjectName("time_elapsed")
        self.time_elapsed.setFont(QFont("Consolas", 20, QFont.Weight.Bold))

        self.time_separator = QLabel(" / ")
        self.time_separator.setObjectName("time_separator")
        self.time_separator.setFont(QFont("Consolas", 14))

        self.time_total = QLabel("00:00")
        self.time_total.setObjectName("time_total")
        self.time_total.setFont(QFont("Consolas", 14))

        self.time_remaining = QLabel("-00:00")
        self.time_remaining.setObjectName("time_remaining")
        self.time_remaining.setFont(QFont("Consolas", 14))
        self.time_remaining.setAlignment(Qt.AlignmentFlag.AlignRight)

        time_layout.addWidget(self.time_elapsed)
        time_layout.addWidget(self.time_separator)
        time_layout.addWidget(self.time_total)
        time_layout.addStretch()
        time_layout.addWidget(self.time_remaining)
        layout.addLayout(time_layout)

        # Barra de progreso
        self.progress_slider = QSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setRange(0, 1000)
        self.progress_slider.setValue(0)
        self.progress_slider.sliderPressed.connect(self._on_seek_start)
        self.progress_slider.sliderReleased.connect(self._on_seek_end)
        layout.addWidget(self.progress_slider)
        self.progress_slider.mousePressEvent = self._slider_jump

        # Controles de transporte + volumen
        controls = QHBoxLayout()
        controls.setSpacing(6)

        # Play/Pause
        self.btn_play = QPushButton("\u25B6")       # ▶
        self.btn_play.setProperty("transport", "play")
        self.btn_play.setToolTip("Reproducir / Pausar")
        self.btn_play.clicked.connect(self._toggle_play)

        # Stop
        self.btn_stop = QPushButton("\u25A0")       # ■
        self.btn_stop.setProperty("transport", "stop")
        self.btn_stop.setToolTip("Detener")
        self.btn_stop.clicked.connect(self._stop)

        # Next
        self.btn_next = QPushButton("⏭")
        self.btn_next.setProperty("transport", "true")
        self.btn_next.setToolTip("Siguiente track")
        self.btn_next.clicked.connect(self._next_track)

        # Repeat
        self.btn_repeat = QPushButton("\u21BB")     # ↻
        self.btn_repeat.setProperty("transport", "true")
        self.btn_repeat.setCheckable(True)
        self.btn_repeat.setToolTip("Repetir track")
        self.btn_repeat.clicked.connect(self._toggle_repeat)

        # Single Play (al terminar, carga siguiente sin reproducir)
        self.btn_single = QPushButton("\u25B6\u2502")
        self.btn_single.setProperty("transport", "true")
        self.btn_single.setCheckable(True)
        self.btn_single.setToolTip("Single Play: al terminar carga siguiente sin reproducir")
        self.single_mode = False
        self.btn_single.clicked.connect(self._toggle_single)

        self.btn_play.setFixedSize(60, 38)
        self.btn_stop.setFixedSize(60, 38)
        self.btn_next.setFixedSize(45, 38)
        self.btn_repeat.setFixedSize(40, 38)
        self.btn_single.setFixedSize(40, 38)

        for btn in [self.btn_play, self.btn_stop, self.btn_next, self.btn_repeat, self.btn_single]:
            btn.setFont(QFont("Segoe UI", 11))
            controls.addWidget(btn)

        
        self.btn_repeat.setFont(QFont("Segoe UI", 9))
        self.btn_single.setFont(QFont("Segoe UI", 9))

        controls.addStretch()
        layout.addLayout(controls)

        # Volumen inicial
        self.engine.set_volume(80)

    def load_track(self, file_path: str, auto_play: bool = False):
        """Carga un track en el deck."""
        self.engine.stop()
        if self.engine.load(file_path):
            from pathlib import Path
            self.title_label.setText(Path(file_path).stem)
            duration = self.engine.get_duration_ms()
            self.time_total.setText(format_time(duration))
            self.time_elapsed.setText("00:00")
            self.time_remaining.setText(f"-{format_time(duration)}")
            self.progress_slider.setValue(0)
            self._update_state_label('stopped')
            if auto_play:
                self.engine.play()
                self.update_timer.start(250)
                QTimer.singleShot(150, self.playback_started.emit)

    def _toggle_play(self):
        was_playing = self.engine.is_playing()
        self.engine.toggle_play_pause()
        if was_playing:
            self.update_timer.stop()
            self.btn_play.setText("\u25B6")        # ▶
            self._update_state_label('paused')
        else:
            self.update_timer.start(250)
            QTimer.singleShot(150, self.playback_started.emit)

    def _stop(self):
        self.update_timer.stop()
        self.engine.stop()
        self.progress_slider.setValue(0)
        self.time_elapsed.setText("00:00")
        duration = self.engine.get_duration_ms()
        self.time_remaining.setText(f"-{format_time(duration)}")
        self.btn_play.setText("\u25B6")        # ▶
        self._update_state_label('stopped')

    def _next_track(self):
        """Salta al siguiente track de la playlist."""
        self.engine.stop()
        self.track_ended.emit()

    def _toggle_repeat(self):
        self.repeat_enabled = self.btn_repeat.isChecked()
    
    def _toggle_single(self):
        self.single_mode = self.btn_single.isChecked()

    def _on_seek_start(self):
        self._seeking = True

    def _on_seek_end(self):
        pos = self.progress_slider.value() / 1000.0
        self.engine.set_position(pos)
        self._seeking = False

    def _on_track_end(self):
        """Llamado cuando el track termina (desde hilo VLC)."""
        QTimer.singleShot(0, self._handle_track_end)

    def _handle_track_end(self):
        if self.repeat_enabled:
            self.engine.stop()
            self.engine.play()
        elif self.single_mode:
            self.update_timer.stop()
            self.btn_play.setText("\u25B6")        # ▶
            self._update_state_label('stopped')
            self.request_next.emit()
        else:
            self.update_timer.stop()
            self.track_ended.emit()

    def _update_display(self):
        """Actualiza la interfaz cada 100ms."""
        state = self.engine.get_state()
        self._update_state_label(state)

        if state == 'playing' or state == 'paused':
            pos_ms = self.engine.get_position_ms()
            dur_ms = self.engine.get_duration_ms()

            self.time_elapsed.setText(format_time(pos_ms))
            remaining = max(0, dur_ms - pos_ms)
            self.time_remaining.setText(f"-{format_time(remaining)}")
            self.time_total.setText(format_time(dur_ms))

            if not self._seeking and dur_ms > 0:
                slider_pos = int((pos_ms / dur_ms) * 1000)
                self.progress_slider.setValue(slider_pos)

            if state == 'playing':
                self.btn_play.setText("\u275A\u275A")  # ❚❚ (pause)
            else:
                self.btn_play.setText("\u25B6")        # ▶ (play)
        else:
            self.btn_play.setText("\u25B6")

    def _update_state_label(self, state: str):
        """Actualiza label de estado con color dinamico."""
        states = {
            'playing': ("REPRODUCIENDO", COLORS['green']),
            'paused': ("PAUSADO", COLORS['orange']),
            'stopped': ("DETENIDO", COLORS['text_dim']),
            'ended': ("FINALIZADO", COLORS['text_dim']),
        }
        text, color = states.get(state, ("DETENIDO", COLORS['text_dim']))
        self.state_label.setText(text)
        # Este es el unico estilo dinamico que necesita Python
        # porque el color cambia segun el estado en tiempo real
        self.state_label.setStyleSheet(f"color: {color}; background: transparent;")

    def _slider_jump(self, event):
        """Click en cualquier parte del slider salta a esa posicion."""
        if event.button() == Qt.MouseButton.LeftButton:
            val = QStyle.sliderValueFromPosition(
                self.progress_slider.minimum(),
                self.progress_slider.maximum(),
                event.pos().x(),
                self.progress_slider.width()
            )
            self.progress_slider.setValue(val)
            pos = val / 1000.0
            self.engine.set_position(pos)
        QSlider.mousePressEvent(self.progress_slider, event)

    def cleanup(self):
        """Libera recursos."""
        self.update_timer.stop()
        self.engine.release()
