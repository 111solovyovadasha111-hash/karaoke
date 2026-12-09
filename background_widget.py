from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QWidget


class BackgroundWidget(QWidget):
    def __init__(self):
        super().__init__()
        self._image = QPixmap() # пустое изображение
        self.setMinimumWidth(500)

    def set_image(self, path: Path | None) -> None: # загружаем картинку при смене аудио
        self._image = QPixmap(str(path)) if path else QPixmap()
        self.update()

    def paintEvent(self, _event) -> None: # вызывается каждый раз при перерисовке виджета
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10131a"))

        if not self._image.isNull(): # если загружена картинка -> создаем ее масшт копию
            scaled = self._image.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)

        painter.fillRect(self.rect(), QColor(0, 0, 0, 125)) # затемнение поверх