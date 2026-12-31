# -*- coding: utf-8 -*-
"""Explorador de archivos con carpetas favoritas y envio a Deck A/B."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTreeView, QFileDialog,
    QListWidget, QListWidgetItem, QSplitter,
    QAbstractItemView
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFileSystemModel
from core.playlist import AUDIO_EXTENSIONS
from pathlib import Path
import json
import os
import sys


def _get_data_dir():
    """Carpeta de datos persistente (sobrevive actualizaciones)."""
    if sys.platform == 'win32':
        base = os.environ.get('APPDATA', os.path.expanduser('~'))
    else:
        base = os.path.expanduser('~/.config')
    return os.path.join(base, 'RadioPlayer')

BOOKMARKS_FILE = os.path.join(_get_data_dir(), "bookmarks.json")


class BrowserWidget(QWidget):
    """Explorador de archivos con carpetas favoritas y navegacion."""

    # Senales
    files_to_deck_a = pyqtSignal(list)      # Enviar a playlist Deck A
    files_to_deck_b = pyqtSignal(list)      # Enviar a playlist Deck B
    file_double_clicked = pyqtSignal(str)   # Ruta del archivo (doble clic)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bookmarks: list[dict] = []  # [{name, path}]
        self._load_bookmarks()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        self.setMinimumHeight(500)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Encabezado
        header = QHBoxLayout()
        title = QLabel("EXPLORADOR")
        title.setObjectName("browser_title")
        title.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()

        # Boton retroceder un nivel
        self.btn_back = QPushButton("\u25C0 Atrás")
        self.btn_back.setToolTip("Subir un nivel de carpeta")
        self.btn_back.clicked.connect(self._go_up)
        header.addWidget(self.btn_back)

        # Boton agregar carpeta favorita
        self.btn_add_folder = QPushButton("+ Carpeta")
        self.btn_add_folder.setToolTip("Agregar carpeta favorita")
        self.btn_add_folder.clicked.connect(self._add_bookmark)
        header.addWidget(self.btn_add_folder)

        self.btn_remove_folder = QPushButton("- Quitar")
        self.btn_remove_folder.setToolTip("Quitar carpeta seleccionada de favoritos")
        self.btn_remove_folder.clicked.connect(self._remove_bookmark)
        header.addWidget(self.btn_remove_folder)

        # Botones para enviar a cada deck
        self.btn_to_a = QPushButton("> Deck A")
        self.btn_to_a.setObjectName("btn_to_deck_a")
        self.btn_to_a.setToolTip("Enviar seleccionados a playlist Deck A")
        self.btn_to_a.clicked.connect(lambda: self._send_to_deck('a'))
        header.addWidget(self.btn_to_a)

        self.btn_to_b = QPushButton("> Deck B")
        self.btn_to_b.setObjectName("btn_to_deck_b")
        self.btn_to_b.setToolTip("Enviar seleccionados a playlist Deck B")
        self.btn_to_b.clicked.connect(lambda: self._send_to_deck('b'))
        header.addWidget(self.btn_to_b)

        layout.addLayout(header)

        # Splitter: favoritos (arriba) | explorador (abajo)
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Lista de carpetas favoritas
        self.bookmark_list = QListWidget()
        self.bookmark_list.setObjectName("bookmark_list")
        self.bookmark_list.setMaximumHeight(500)
        self.bookmark_list.itemClicked.connect(self._on_bookmark_click)
        self.bookmark_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.bookmark_list.customContextMenuRequested.connect(self._bookmark_context_menu)
        self._refresh_bookmark_list()
        splitter.addWidget(self.bookmark_list)

        # Explorador de sistema de archivos
        self.fs_model = QFileSystemModel()
        self.fs_model.setRootPath("")
        # Filtrar solo archivos de audio y carpetas
        audio_filters = [f"*{ext}" for ext in AUDIO_EXTENSIONS]
        self.fs_model.setNameFilters(audio_filters)
        self.fs_model.setNameFilterDisables(False)

        self.tree_view = QTreeView()
        self.tree_view.setModel(self.fs_model)
        self.tree_view.setFont(QFont("Segoe UI", 8))
        self.tree_view.setRootIndex(self.fs_model.index(str(Path.home())))
        self.tree_view.setDragEnabled(True)
        # Mostrar solo nombre y tamano
        self.tree_view.hideColumn(2)  # Tipo
        self.tree_view.hideColumn(3)  # Fecha
        self.tree_view.setColumnWidth(0, 350)
        self.tree_view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree_view.doubleClicked.connect(self._on_file_double_click)
        splitter.addWidget(self.tree_view)

        # Proporciones
        splitter.setSizes([400, 400])
        layout.addWidget(splitter)

        # Ruta actual (con elipsis para no expandir el ancho)
        self.path_label = QLabel(str(Path.home()))
        self.path_label.setObjectName("path_label")
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.path_label.setWordWrap(False)
        from PyQt6.QtWidgets import QSizePolicy
        self.path_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        layout.addWidget(self.path_label)

    def _add_bookmark(self):
        """Agrega una carpeta a favoritos."""
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta")
        if folder:
            name = Path(folder).name
            self.bookmarks.append({"name": name, "path": folder})
            self._save_bookmarks()
            self._refresh_bookmark_list()

    def _on_bookmark_click(self, item: QListWidgetItem):
        """Navega a la carpeta favorita seleccionada."""
        idx = self.bookmark_list.row(item)
        if 0 <= idx < len(self.bookmarks):
            path = self.bookmarks[idx]["path"]
            index = self.fs_model.index(path)
            self.tree_view.setRootIndex(index)
            self.path_label.setText(path)

    def _on_file_double_click(self, index):
        """Doble clic en archivo o carpeta."""
        path = self.fs_model.filePath(index)
        if self.fs_model.isDir(index):
            self.tree_view.setRootIndex(index)
            self.path_label.setText(path)
        else:
            self.file_double_clicked.emit(path)

    def _get_selected_files(self) -> list[str]:
        """Obtiene archivos seleccionados en el explorador."""
        indexes = self.tree_view.selectedIndexes()
        files = []
        seen = set()
        for idx in indexes:
            if idx.column() == 0:
                path = self.fs_model.filePath(idx)
                if not self.fs_model.isDir(idx) and path not in seen:
                    files.append(path)
                    seen.add(path)
        return files

    def _send_to_deck(self, deck: str):
        """Envia archivos seleccionados al deck indicado."""
        files = self._get_selected_files()
        if files:
            if deck == 'a':
                self.files_to_deck_a.emit(files)
            else:
                self.files_to_deck_b.emit(files)

    def _refresh_bookmark_list(self):
        self.bookmark_list.clear()
        for bm in self.bookmarks:
            item = QListWidgetItem(bm['name'])
            item.setToolTip(bm['path'])
            self.bookmark_list.addItem(item)

    def _load_bookmarks(self):
        try:
            with open(BOOKMARKS_FILE, 'r') as f:
                self.bookmarks = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.bookmarks = []

    def _go_up(self):
        """Retrocede un nivel en el explorador."""
        current = self.tree_view.rootIndex()
        parent = current.parent()
        if parent.isValid():
            self.tree_view.setRootIndex(parent)
            self.path_label.setText(self.fs_model.filePath(parent))
        else:
            # Ir a la raiz del sistema
            root_path = str(Path.home())
            self.tree_view.setRootIndex(self.fs_model.index(root_path))
            self.path_label.setText(root_path)

    def _remove_bookmark(self):
        """Quita la carpeta seleccionada de favoritos."""
        row = self.bookmark_list.currentRow()
        if 0 <= row < len(self.bookmarks):
            self.bookmarks.pop(row)
            self._save_bookmarks()
            self._refresh_bookmark_list()

    def _bookmark_context_menu(self, pos):
        """Menú contextual para carpetas favoritas."""
        item = self.bookmark_list.itemAt(pos)
        if not item:
            return
        from PyQt6.QtWidgets import QMenu
        menu = QMenu(self)
        action_remove = menu.addAction("Quitar de favoritos")
        action = menu.exec(self.bookmark_list.mapToGlobal(pos))
        if action == action_remove:
            row = self.bookmark_list.row(item)
            if 0 <= row < len(self.bookmarks):
                self.bookmarks.pop(row)
                self._save_bookmarks()
                self._refresh_bookmark_list()

    def _save_bookmarks(self):
        os.makedirs(os.path.dirname(BOOKMARKS_FILE), exist_ok=True)
        with open(BOOKMARKS_FILE, 'w') as f:
            json.dump(self.bookmarks, f, indent=2)
