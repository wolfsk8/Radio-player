# -*- coding: utf-8 -*-
"""Widget de playlist con calculo de tiempos para programacion radial."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QMimeData
from PyQt6.QtGui import QFont, QDrag, QCursor
from core.playlist import Playlist, Track, AUDIO_EXTENSIONS
from core.audio_engine import format_time, format_time_hms, get_duration_ms
from pathlib import Path

class ReorderTableWidget(QTableWidget):
    """QTableWidget con drag-to-reorder por mouse."""

    row_moved = pyqtSignal(int, int)  # (from_row, to_row)
    files_dropped = pyqtSignal(list)  # lista de rutas
    external_row_dropped = pyqtSignal(str)  # ruta de track de otro deck

    def __init__(self, rows, cols, parent=None):
        super().__init__(rows, cols, parent)
        self._drag_row = -1
        self._drop_row = -1
        self._dragging = False
        self._drag_start_pos = QPoint()
        self.setAcceptDrops(True)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.pos()
            self._drag_row = self.rowAt(event.pos().y())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            super().mouseMoveEvent(event)
            return
        if self._drag_row < 0:
            super().mouseMoveEvent(event)
            return

        # Iniciar drag solo si se movio suficiente
        distance = (event.pos() - self._drag_start_pos).manhattanLength()
        if distance < 10:
            return

        # Crear drag con mime interno
        selected_rows = sorted(set(idx.row() for idx in self.selectedIndexes()))
        if not selected_rows:
            selected_rows = [self._drag_row]
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData("application/x-playlist-row",
                     ",".join(str(r) for r in selected_rows).encode())
        # Agregar rutas para cross-playlist
        pw = self.parent()
        while pw and not isinstance(pw, PlaylistWidget):
            pw = pw.parent()
        if pw:
            paths = [pw.playlist.tracks[r].path
                     for r in selected_rows
                     if 0 <= r < len(pw.playlist.tracks)]
            if paths:
                mime.setData("application/x-playlist-path",
                             "\n".join(paths).encode("utf-8"))
        drag.setMimeData(mime)
        self._dragging = True
        drag.exec(Qt.DropAction.MoveAction)
        self._dragging = False

    def dragEnterEvent(self, event):
        mime = event.mimeData()
        if (mime.hasFormat("application/x-playlist-row")
                or mime.hasFormat("application/x-playlist-path")
                or mime.hasUrls()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        mime = event.mimeData()
        if mime.hasFormat("application/x-playlist-row"):
            event.acceptProposedAction()
            pos = event.position().toPoint()
            row = self.rowAt(pos.y())
            if row >= 0:
                self._drop_row = row
                self.viewport().update()
        elif mime.hasFormat("application/x-playlist-path") or mime.hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasFormat("application/x-playlist-row"):
            source = event.source()
            if source is self:
                # Reorder interno (solo primer row seleccionado)
                rows_str = event.mimeData().data("application/x-playlist-row").data().decode()
                from_row = int(rows_str.split(",")[0])
                pos = event.position().toPoint()
                to_row = self.rowAt(pos.y())
                if to_row < 0:
                    to_row = self.rowCount() - 1
                if from_row != to_row and from_row >= 0:
                    self.row_moved.emit(from_row, to_row)
            elif event.mimeData().hasFormat("application/x-playlist-path"):
                # Tracks de otro deck
                paths_str = event.mimeData().data("application/x-playlist-path").data().decode()
                paths = [p for p in paths_str.split("\n") if p]
                for p in paths:
                    self.external_row_dropped.emit(p)
                # Eliminar de la playlist origen
                source = event.source()
                if source and source is not self:
                    rows_str = event.mimeData().data("application/x-playlist-row").data().decode()
                    rows = sorted([int(r) for r in rows_str.split(",")], reverse=True)
                    src_pw = source.parent()
                    while src_pw and not isinstance(src_pw, PlaylistWidget):
                        src_pw = src_pw.parent()
                    if src_pw:
                        for r in rows:
                            src_pw.playlist.remove_track(r)
                        src_pw._refresh_table()
            event.acceptProposedAction()
            self._drop_row = -1
            self.viewport().update()
        elif event.mimeData().hasFormat("application/x-playlist-path"):
            # Cross-playlist sin x-playlist-row (drop en área vacía)
            paths_str = event.mimeData().data("application/x-playlist-path").data().decode()
            paths = [p for p in paths_str.split("\n") if p]
            for p in paths:
                self.external_row_dropped.emit(p)
            event.acceptProposedAction()
        elif event.mimeData().hasUrls():
            paths = []
            for url in event.mimeData().urls():
                p = url.toLocalFile()
                if p:
                    paths.append(p)
            if paths:
                self.files_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._drop_row = -1
        self.viewport().update()
        super().dragLeaveEvent(event)


class PlaylistWidget(QWidget):
    """Panel de playlist con tabla de tracks y calculos de tiempo."""

    # Senales
    track_selected = pyqtSignal(str, bool)  # (ruta, auto_play)
    monitor_requested = pyqtSignal(str)     # ruta para pre-escucha
    playlist_changed = pyqtSignal()

    def __init__(self, deck_name: str = "PLAYLIST", compact: bool = False, parent=None):
        super().__init__(parent)
        self.playlist = Playlist()
        self.compact = compact
        self.deck_name = deck_name
        self.setAcceptDrops(True)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Encabezado
        header = QHBoxLayout()
        title = QLabel(self.deck_name)
        title.setObjectName("playlist_title")
        title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()

        # Boton agregar archivos
        self.btn_add = QPushButton("+ Agregar")
        self.btn_add.setToolTip("Agregar archivos de audio")
        self.btn_add.clicked.connect(self._add_files)
        header.addWidget(self.btn_add)

        # Limpiar
        self.btn_clear = QPushButton("Limpiar")
        self.btn_clear.setToolTip("Limpiar playlist")
        self.btn_clear.clicked.connect(self._clear)
        header.addWidget(self.btn_clear)

        layout.addLayout(header)

        # Tabla de tracks (con drag-to-reorder)
        self.table = ReorderTableWidget(0, 3)
        self.table.setObjectName("playlist_table")
        self.table.setHorizontalHeaderLabels(["#", "Titulo", "Duracion"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 25)
        self.table.setColumnWidth(2, 80)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(18)
        self.table.setFont(QFont("Segoe UI", 8))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(self._on_double_click)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        # Enter key para cargar al deck
        from PyQt6.QtGui import QShortcut, QKeySequence
        shortcut = QShortcut(QKeySequence(Qt.Key.Key_Return), self.table)
        shortcut.activated.connect(self._on_enter_key)
        shortcut_numpad = QShortcut(QKeySequence(Qt.Key.Key_Enter), self.table)
        shortcut_numpad.activated.connect(self._on_enter_key)

        # Conectar senales de la tabla
        self.table.row_moved.connect(self._on_row_moved)
        self.table.files_dropped.connect(self.add_files)
        self.table.external_row_dropped.connect(lambda p: self.add_files([p]))

        layout.addWidget(self.table)

        # Panel de informacion de tiempos
        time_panel = QWidget()
        time_panel.setObjectName("time_panel")
        time_layout = QHBoxLayout(time_panel)
        time_layout.setContentsMargins(8, 4, 8, 4)
        time_layout.setSpacing(5)

        # Info compacta en una sola linea
        self.lbl_track_count = self._value_label("0")
        time_layout.addWidget(self._info_label("Tracks:"))
        time_layout.addWidget(self.lbl_track_count)

        self.lbl_total_time = self._value_label("00:00:00")
        time_layout.addWidget(self._info_label("Total:"))
        time_layout.addWidget(self.lbl_total_time)

        self.lbl_remaining = self._value_label("00:00:00")
        time_layout.addWidget(self._info_label("Rest:"))
        time_layout.addWidget(self.lbl_remaining)

        time_layout.addStretch()

        self.lbl_end_time = self._value_label("--:--")
        self.lbl_end_time.setObjectName("end_time_label")
        time_layout.addWidget(self._info_label("Fin:"))
        time_layout.addWidget(self.lbl_end_time)

        layout.addWidget(time_panel)

        # Controles de playlist
        controls = QHBoxLayout()

        self.btn_load_deck = QPushButton("\u25B6 Cargar")
        self.btn_load_deck.setToolTip("Cargar track seleccionado al deck")
        self.btn_load_deck.clicked.connect(self._on_load_to_deck)
        controls.addWidget(self.btn_load_deck)

        self.btn_remove = QPushButton("Quitar")
        self.btn_remove.setToolTip("Quitar track seleccionado")
        self.btn_remove.clicked.connect(self._remove_selected)
        controls.addWidget(self.btn_remove)

        self.btn_up = QPushButton("Up")
        self.btn_up.setFixedWidth(45)
        self.btn_up.setToolTip("Mover arriba")
        self.btn_up.clicked.connect(self._move_up)
        controls.addWidget(self.btn_up)

        self.btn_down = QPushButton("Dn")
        self.btn_down.setFixedWidth(45)
        self.btn_down.setToolTip("Mover abajo")
        self.btn_down.clicked.connect(self._move_down)
        controls.addWidget(self.btn_down)

        controls.addStretch()

        self.btn_save = QPushButton("Guardar")
        self.btn_save.setToolTip("Guardar playlist")
        self.btn_save.clicked.connect(self._save_playlist)
        controls.addWidget(self.btn_save)

        self.btn_load = QPushButton("Cargar")
        self.btn_load.setToolTip("Cargar playlist")
        self.btn_load.clicked.connect(self._load_playlist)
        controls.addWidget(self.btn_load)

        layout.addLayout(controls)

    def _info_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setProperty("class", "info_label")
        return lbl

    def _value_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setProperty("class", "value_label")
        return lbl

    def add_files(self, file_paths: list[str]):
        """Agrega archivos a la playlist."""
        was_empty = len(self.playlist.tracks) == 0
        for path in file_paths:
            ext = Path(path).suffix.lower()
            if ext in AUDIO_EXTENSIONS:
                self.playlist.add_track(path)
        self._refresh_table()
        # Si estaba vacia, cargar el primero en el deck
        if was_empty and len(self.playlist.tracks) > 0:
            self.playlist.current_index = 0
            self.track_selected.emit(self.playlist.tracks[0].path, False)
            self.highlight_current(0)

    def _add_files(self):
        """Dialogo para agregar archivos."""
        ext_filter = "Audio (" + " ".join(f"*{e}" for e in AUDIO_EXTENSIONS) + ")"
        files, _ = QFileDialog.getOpenFileNames(
            self, "Agregar audio", "", ext_filter
        )
        if files:
            self.add_files(files)

    def _clear(self):
        self.playlist.clear()
        self._refresh_table()

    def _remove_selected(self):
        rows = sorted(set(idx.row() for idx in self.table.selectedIndexes()), reverse=True)
        for row in rows:
            self.playlist.remove_track(row)
        if rows:
            self._refresh_table()

    def _move_up(self):
        row = self.table.currentRow()
        if row > 0:
            self.playlist.move_track(row, row - 1)
            self._refresh_table()
            self.table.selectRow(row - 1)

    def _move_down(self):
        row = self.table.currentRow()
        if row >= 0 and row < len(self.playlist.tracks) - 1:
            self.playlist.move_track(row, row + 1)
            self._refresh_table()
            self.table.selectRow(row + 1)

    def _on_row_moved(self, from_row: int, to_row: int):
        """Callback cuando se arrastra una fila a otra posicion."""
        self.playlist.move_track(from_row, to_row)
        self._refresh_table()
        self.table.selectRow(to_row)

    def _on_double_click(self, index):
        """Doble clic para pre-escuchar en monitor."""
        row = index.row()
        if 0 <= row < len(self.playlist.tracks):
            self.monitor_requested.emit(self.playlist.tracks[row].path)

    def _on_enter_key(self):
        """Enter para cargar y reproducir en el deck."""
        self._on_load_to_deck()

    def _on_load_to_deck(self):
        """Carga el track seleccionado al deck SIN reproducir."""
        row = self.table.currentRow()
        if 0 <= row < len(self.playlist.tracks):
            self.playlist.current_index = row
            track = self.playlist.tracks[row]
            self._refresh_table()
            self.track_selected.emit(track.path, False)

    def get_next_track(self) -> str | None:
        """Obtiene la ruta del siguiente track (avanza el indice)."""
        track = self.playlist.advance()
        if track:
            # Eliminar el track que acaba de terminar (el anterior)
            old_index = self.playlist.current_index - 1
            if old_index >= 0:
                self.playlist.tracks.pop(old_index)
                self.playlist.current_index -= 1
                self.table.removeRow(old_index)
            # Actualizar icono del actual
            ci = self.playlist.current_index
            if 0 <= ci < self.table.rowCount():
                self.table.item(ci, 0).setText("\u25B6")
            self.highlight_current(ci)
            self._update_time_info()
        return track.path if track else None

    def get_current_track(self) -> str | None:
        """Obtiene el track actual sin avanzar."""
        if 0 <= self.playlist.current_index < len(self.playlist.tracks):
            return self.playlist.tracks[self.playlist.current_index].path
        return None

    def _refresh_table(self):
        """Actualiza la tabla con los tracks actuales."""
        self.table.setRowCount(len(self.playlist.tracks))
        for i, track in enumerate(self.playlist.tracks):
            # Numero
            # Numero + indicador de reproduccion
            if i == self.playlist.current_index:
                num_item = QTableWidgetItem("\u25B6")
            else:
                num_item = QTableWidgetItem("")
            num_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(i, 0, num_item)

            # Titulo
            self.table.setItem(i, 1, QTableWidgetItem(track.title))

            # Duracion
            dur_item = QTableWidgetItem(format_time(track.duration_ms))
            dur_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(i, 2, dur_item)

        self._update_time_info()
        self.highlight_current(self.playlist.current_index)
        self.playlist_changed.emit()

    def _update_time_info(self):
        """Actualiza la informacion de tiempos."""
        count = len(self.playlist.tracks)
        self.lbl_track_count.setText(str(count))

        total = self.playlist.total_duration_ms()
        self.lbl_total_time.setText(format_time_hms(total))

        remaining = self.playlist.remaining_duration_ms()
        self.lbl_remaining.setText(format_time_hms(remaining))

        if count > 0:
            end = self.playlist.end_time_str()
            self.lbl_end_time.setText(end)
        else:
            self.lbl_end_time.setText("--:--")

    def _save_playlist(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar Playlist", "", "Playlist JSON (*.json)"
        )
        if path:
            if not path.endswith('.json'):
                path += '.json'
            self.playlist.save(path)

    def _load_playlist(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Cargar Playlist", "", "Playlist JSON (*.json)"
        )
        if path:
            if self.playlist.load(path):
                self._refresh_table()

    def highlight_current(self, index: int):
        """Resalta la fila del track actualmente en reproduccion."""
        for row in range(self.table.rowCount()):
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item:
                    if row == index:
                        item.setBackground(Qt.GlobalColor.transparent)
                        item.setForeground(Qt.GlobalColor.cyan)
                    else:
                        item.setBackground(Qt.GlobalColor.transparent)
                        item.setForeground(Qt.GlobalColor.white)

    # --- Drag & Drop desde el explorador ---

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        """Recibe archivos arrastrados desde el explorador."""
        if event.mimeData().hasUrls():
            paths = []
            for url in event.mimeData().urls():
                path = url.toLocalFile()
                if path:
                    paths.append(path)
            if paths:
                self.add_files(paths)
            event.acceptProposedAction()