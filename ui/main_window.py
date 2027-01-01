# -*- coding: utf-8 -*-
"""Ventana principal del Radio Player."""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QSplitter, QStatusBar, QMenuBar, QMenu, QComboBox
)
from PyQt6.QtCore import Qt, QTimer, QSettings
from PyQt6.QtGui import QAction, QFont

from ui.theme import DARK_THEME
from ui.deck_widget import DeckWidget
from ui.playlist_widget import PlaylistWidget
from ui.browser_widget import BrowserWidget
from ui.mixer_widget import MixerWidget


class MainWindow(QMainWindow):
    """Ventana principal con dos decks, playlists, explorador y mixer."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Radio Player")
        self.setMinimumSize(1200, 700)
        self.setStyleSheet(DARK_THEME)

        self._build_ui()
        self._connect_signals()

        # Sincronizar sliders del mixer con el volumen real de VLC
        QTimer.singleShot(500, self._refresh_and_restore)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(4)

        # Splitter principal: (Decks+Mixer) | Explorador
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Panel izquierdo: Decks + Playlists + Mixer
        left_container = QWidget()
        left_container_layout = QVBoxLayout(left_container)
        left_container_layout.setContentsMargins(0, 0, 0, 0)
        left_container_layout.setSpacing(4)

        # Splitter para Deck A | Deck B
        decks_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Columna Deck A + Playlist A
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)

        self.deck_a = DeckWidget("A")
        left_layout.addWidget(self.deck_a)

        self.playlist_a = PlaylistWidget("Playlist A")
        left_layout.addWidget(self.playlist_a)

        decks_splitter.addWidget(left_panel)

        # Columna Deck B + Playlist B
        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(4)

        self.deck_b = DeckWidget("B")
        center_layout.addWidget(self.deck_b)

        self.playlist_b = PlaylistWidget("Playlist B")
        center_layout.addWidget(self.playlist_b)

        decks_splitter.addWidget(center_panel)

        decks_splitter.setSizes([400, 400])

        left_container_layout.addWidget(decks_splitter, stretch=1)

        # Mixer (expandible, debajo de los decks, no del explorador)
        self.mixer = MixerWidget()
        left_container_layout.addWidget(self.mixer)

        main_splitter.addWidget(left_container)

        # Columna derecha: Explorador (altura completa)
        self.browser = BrowserWidget()
        main_splitter.addWidget(self.browser)

        main_splitter.setSizes([1200, 100])

        main_layout.addWidget(main_splitter, stretch=1)

        # Menu bar (despues de crear todos los widgets)
        self._build_menu()

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Radio Player listo")

    def _build_menu(self):
        menubar = self.menuBar()

        # Menu Archivo
        file_menu = menubar.addMenu("Archivo")

        act_exit = QAction("Salir", self)
        act_exit.setShortcut("Ctrl+Q")
        act_exit.triggered.connect(self.close)
        file_menu.addAction(act_exit)

        # Menu Ver
        view_menu = menubar.addMenu("Ver")

        act_mixer = QAction("Mostrar/Ocultar Mixer", self)
        act_mixer.setShortcut("Ctrl+M")
        act_mixer.triggered.connect(self.mixer.toggle)
        view_menu.addAction(act_mixer)

    def _connect_signals(self):
        # Playlist -> Deck: track_selected emite (ruta, auto_play)
        self.playlist_a.track_selected.connect(self._load_track_a)
        self.playlist_b.track_selected.connect(self._load_track_b)

        # Deck track_ended -> avanza playlist
        self.deck_a.track_ended.connect(self._on_track_end_a)
        self.deck_b.track_ended.connect(self._on_track_end_b)

        # Deck playback_started -> re-aplicar dispositivo y volumen
        self.deck_a.playback_started.connect(lambda: self._apply_device_and_volume('a'))
        self.deck_b.playback_started.connect(lambda: self._apply_device_and_volume('b'))

        # Deck request_next -> cargar siguiente sin reproducir
        self.deck_a.request_next.connect(
            lambda: self._load_next('a', auto_play=False)
        )
        self.deck_b.request_next.connect(
            lambda: self._load_next('b', auto_play=False)
        )

        # Explorador -> Playlists (botones Deck A / Deck B)
        self.browser.files_to_deck_a.connect(self._add_files_to_a)
        self.browser.files_to_deck_b.connect(self._add_files_to_b)
        self.browser.file_double_clicked.connect(
            lambda path: self.mixer.monitor_play(path)
        )

        # Monitor: doble clic en playlist -> pre-escucha
        self.playlist_a.monitor_requested.connect(self.mixer.monitor_play)
        self.playlist_b.monitor_requested.connect(self.mixer.monitor_play)

        # Monitor dispositivo
        self.mixer.combo_device_monitor.currentIndexChanged.connect(
            self._change_monitor_device
        )

        # Mixer volumen -> engine interno de cada deck
        self.mixer.master_strip.volume_changed.connect(self._on_master_volume)
        self.mixer.deck_a_strip.volume_changed.connect(
            lambda v: self._apply_mixer_volume('a')
        )
        self.mixer.deck_b_strip.volume_changed.connect(
            lambda v: self._apply_mixer_volume('b')
        )

        # Mixer dispositivos
        self.mixer.combo_device_a.currentIndexChanged.connect(
            lambda: self._change_device('a')
        )
        self.mixer.combo_device_b.currentIndexChanged.connect(
            lambda: self._change_device('b')
        )
        self.mixer.btn_refresh_devices.clicked.connect(self._refresh_devices)

    def _load_track_a(self, path: str, auto_play: bool):
        self.deck_a.load_track(path, auto_play=auto_play)
        self._apply_mixer_volume('a')
        if auto_play:
            QTimer.singleShot(200, lambda: self._apply_device_and_volume('a'))
        self.status.showMessage(f"Deck A: {Path(path).stem}")

    def _load_track_b(self, path: str, auto_play: bool):
        self.deck_b.load_track(path, auto_play=auto_play)
        self._apply_mixer_volume('b')
        if auto_play:
            QTimer.singleShot(200, lambda: self._apply_device_and_volume('b'))
        self.status.showMessage(f"Deck B: {Path(path).stem}")

    def _on_track_end_a(self):
        """Cuando termina un track en Deck A, avanza playlist."""
        self._load_next('a', auto_play=True)

    def _on_track_end_b(self):
        """Cuando termina un track en Deck B, avanza playlist."""
        self._load_next('b', auto_play=True)

    def _load_next(self, deck: str, auto_play: bool = True):
        """Avanza la playlist y carga el siguiente track."""
        if deck == 'a':
            path = self.playlist_a.get_next_track()
            if path:
                self.deck_a.load_track(path, auto_play=auto_play)
                self._apply_mixer_volume('a')
                if auto_play:
                    QTimer.singleShot(200, lambda: self._apply_device_and_volume('a'))
                self.status.showMessage(f"Deck A: {Path(path).stem}")
        else:
            path = self.playlist_b.get_next_track()
            if path:
                self.deck_b.load_track(path, auto_play=auto_play)
                self._apply_mixer_volume('b')
                if auto_play:
                    QTimer.singleShot(200, lambda: self._apply_device_and_volume('b'))
                self.status.showMessage(f"Deck B: {Path(path).stem}")

    def _add_files_to_a(self, files: list[str]):
        self.playlist_a.add_files(files)

    def _add_files_to_b(self, files: list[str]):
        self.playlist_b.add_files(files)

    def _on_master_volume(self, value: int):
        """Master afecta ambos decks proporcionalmente."""
        factor = value / 100.0
        vol_a = int(self.mixer.deck_a_strip.get_value() * factor)
        vol_b = int(self.mixer.deck_b_strip.get_value() * factor)
        self.deck_a.engine.set_volume(min(vol_a, 100))
        self.deck_b.engine.set_volume(min(vol_b, 100))

    def _apply_mixer_volume(self, deck: str):
        """Reaplicar el volumen del mixer al engine después de cargar track."""
        master = self.mixer.master_strip.get_value() / 100.0
        if deck == 'a':
            vol = int(self.mixer.deck_a_strip.get_value() * master)
            self.deck_a.engine.set_volume(min(vol, 100))
        else:
            vol = int(self.mixer.deck_b_strip.get_value() * master)
            self.deck_b.engine.set_volume(min(vol, 100))

    def _apply_device_and_volume(self, deck: str):
        """Re-aplica dispositivo y volumen después de play (VLC los ignora antes)."""
        if deck == 'a':
            dev_id = self.mixer.combo_device_a.currentData()
            if dev_id:
                self.deck_a.engine.set_audio_output(dev_id)
        else:
            dev_id = self.mixer.combo_device_b.currentData()
            if dev_id:
                self.deck_b.engine.set_audio_output(dev_id)
        self._apply_mixer_volume(deck)

    def _change_monitor_device(self):
        dev_id = self.mixer.combo_device_monitor.currentData()
        if dev_id:
            self.mixer.monitor_engine.set_audio_output(dev_id)

    def _change_device(self, deck: str):
        if deck == 'a':
            device_id = self.mixer.combo_device_a.currentData()
            if device_id:
                self.deck_a.engine.set_audio_output(device_id)
        else:
            device_id = self.mixer.combo_device_b.currentData()
            if device_id:
                self.deck_b.engine.set_audio_output(device_id)

    def _refresh_devices(self):
        devices = self.deck_a.engine.get_audio_devices()
        self.mixer.populate_devices(devices)
        self.status.showMessage(
            f"Dispositivos actualizados ({len(devices)} encontrados)"
        )

    def closeEvent(self, event):
        """Guarda configuracion y libera recursos al cerrar."""
        settings = QSettings("RadioPlayer", "RadioPlayer")
        
        # Guardar volumenes del mixer
        settings.setValue("mixer/master", self.mixer.master_strip.get_value())
        settings.setValue("mixer/deck_a", self.mixer.deck_a_strip.get_value())
        settings.setValue("mixer/deck_b", self.mixer.deck_b_strip.get_value())
        
        # Guardar nombre del dispositivo (más estable que el ID entre sesiones)
        settings.setValue("device/deck_a_name", self.mixer.combo_device_a.currentText())
        settings.setValue("device/deck_b_name", self.mixer.combo_device_b.currentText())
        settings.setValue("device/monitor_name", self.mixer.combo_device_monitor.currentText())
        settings.setValue("mixer/monitor", self.mixer.monitor_strip.get_value())
        settings.setValue("device/rec_name", self.mixer.combo_device_rec.currentText())
        settings.setValue("mixer/rec_gain", self.mixer.rec_strip.get_value())
        
        self.deck_a.cleanup()
        self.deck_b.cleanup()
        self.mixer.cleanup_record()
        self.mixer.cleanup_monitor()
        event.accept()

    def _restore_settings(self):
        """Restaura volumenes y dispositivos guardados."""
        settings = QSettings("RadioPlayer", "RadioPlayer")
        
        # Restaurar volumenes del mixer
        master = settings.value("mixer/master", 80, type=int)
        deck_a_vol = settings.value("mixer/deck_a", 80, type=int)
        deck_b_vol = settings.value("mixer/deck_b", 80, type=int)
        
        # Bloquear señales mientras restauramos para evitar aplicaciones parciales
        self.mixer.master_strip.slider.blockSignals(True)
        self.mixer.deck_a_strip.slider.blockSignals(True)
        self.mixer.deck_b_strip.slider.blockSignals(True)
        
        self.mixer.master_strip.set_value(master)
        self.mixer.deck_a_strip.set_value(deck_a_vol)
        self.mixer.deck_b_strip.set_value(deck_b_vol)
        
        self.mixer.master_strip.slider.blockSignals(False)
        self.mixer.deck_a_strip.slider.blockSignals(False)
        self.mixer.deck_b_strip.slider.blockSignals(False)
        
        # Ahora aplicar con todo ya configurado
        self._apply_mixer_volume('a')
        self._apply_mixer_volume('b')
        
        # Restaurar dispositivos de audio por nombre
        name_a = settings.value("device/deck_a_name", "(Por defecto)")
        name_b = settings.value("device/deck_b_name", "(Por defecto)")
        
        self.mixer.combo_device_a.blockSignals(True)
        self.mixer.combo_device_b.blockSignals(True)
        
        idx_a = self.mixer.combo_device_a.findText(name_a)
        if idx_a >= 0:
            self.mixer.combo_device_a.setCurrentIndex(idx_a)
        
        idx_b = self.mixer.combo_device_b.findText(name_b)
        if idx_b >= 0:
            self.mixer.combo_device_b.setCurrentIndex(idx_b)
        
        self.mixer.combo_device_a.blockSignals(False)
        self.mixer.combo_device_b.blockSignals(False)

        # Restaurar monitor
        name_mon = settings.value("device/monitor_name", "(Por defecto)")
        self.mixer.combo_device_monitor.blockSignals(True)
        idx_mon = self.mixer.combo_device_monitor.findText(name_mon)
        if idx_mon >= 0:
            self.mixer.combo_device_monitor.setCurrentIndex(idx_mon)
        self.mixer.combo_device_monitor.blockSignals(False)
        dev_mon = self.mixer.combo_device_monitor.currentData()
        if dev_mon:
            self.mixer.monitor_engine.set_audio_output(dev_mon)

        # Restaurar volumen del monitor
        mon_vol = settings.value("mixer/monitor", 100, type=int)
        self.mixer.monitor_strip.slider.blockSignals(True)
        self.mixer.monitor_strip.set_value(mon_vol)
        self.mixer.monitor_strip.slider.blockSignals(False)
        self.mixer.monitor_engine.set_volume(mon_vol)
        
        # Aplicar el dispositivo seleccionado a VLC
        dev_a = self.mixer.combo_device_a.currentData()
        dev_b = self.mixer.combo_device_b.currentData()
        if dev_a:
            self.deck_a.engine.set_audio_output(dev_a)
        if dev_b:
            self.deck_b.engine.set_audio_output(dev_b)

        # Restaurar grabación
        name_rec = settings.value("device/rec_name", "(Por defecto)")
        idx_rec = self.mixer.combo_device_rec.findText(name_rec)
        if idx_rec >= 0:
            self.mixer.combo_device_rec.setCurrentIndex(idx_rec)
        rec_gain = settings.value("mixer/rec_gain", 80, type=int)
        self.mixer.rec_strip.set_value(rec_gain)

    def _refresh_and_restore(self):
        """Refresca dispositivos y luego restaura toda la configuración."""
        # Bloquear señales de combos ANTES de llenarlos
        self.mixer.combo_device_a.blockSignals(True)
        self.mixer.combo_device_b.blockSignals(True)
        self.mixer.combo_device_monitor.blockSignals(True)
        # Primero llenar los combos
        self._refresh_devices()

        self.mixer.populate_input_devices()
        # Desbloquear para que _restore_settings los maneje
        self.mixer.combo_device_a.blockSignals(False)
        self.mixer.combo_device_b.blockSignals(False)
        self.mixer.combo_device_monitor.blockSignals(False)
        # Luego restaurar (los combos ya tienen datos)
        self._restore_settings()

# Necesario para Path.stem en status
from pathlib import Path
