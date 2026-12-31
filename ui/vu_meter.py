# -*- coding: utf-8 -*-
"""VU Meter vertical compacto para visualizar nivel de entrada."""

from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QColor, QLinearGradient


class VUMeter(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._level = 0.0
        self.setFixedWidth(12)
        self.setMinimumHeight(60)

    def set_level(self, level: float):
        self._level = max(0.0, min(1.0, level))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor(30, 30, 30))

        bar_h = int(h * self._level)
        if bar_h < 1:
            painter.end()
            return

        gradient = QLinearGradient(0, h, 0, 0)
        gradient.setColorAt(0.0, QColor(0, 200, 0))
        gradient.setColorAt(0.6, QColor(220, 220, 0))
        gradient.setColorAt(0.85, QColor(255, 100, 0))
        gradient.setColorAt(1.0, QColor(255, 0, 0))

        painter.setBrush(gradient)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(1, h - bar_h, w - 2, bar_h)

        painter.end()