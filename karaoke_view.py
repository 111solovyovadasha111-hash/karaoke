from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QSlider, QVBoxLayout, QWidget)


from background_widget import BackgroundWidget


def lyric_label(name: str) -> QLabel:
    """ настройка текста """
    label = QLabel()
    label.setObjectName(name)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setMinimumHeight(42)
    return label


class KaraokeView(QWidget):
    def __init__(self):
        super().__init__()

        layout = QHBoxLayout(self) # главный контейнер окна, где будет каталог и экран караоке
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QWidget() # каталог
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(320)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 18, 18, 18)

        app_title = QLabel("Караоке") # заголовок сверху
        app_title.setObjectName("appTitle")
        sidebar_layout.addWidget(app_title)

        self.search = QLineEdit() # поле поиска песни
        self.search.setPlaceholderText("Поиск песни")
        sidebar_layout.addWidget(self.search)

        catalog_buttons = QHBoxLayout()

        self.refresh_button = QPushButton("Обновить")
        self.folder_button = QPushButton("Папка…")

        catalog_buttons.addWidget(self.refresh_button)
        catalog_buttons.addWidget(self.folder_button)
        sidebar_layout.addLayout(catalog_buttons)

        self.song_list = QListWidget() # список песен
        sidebar_layout.addWidget(self.song_list, 1)

        self.status = QLabel()
        self.status.setWordWrap(True)
        sidebar_layout.addWidget(self.status)

        layout.addWidget(sidebar)

        self.background = BackgroundWidget() # текст и фон
        karaoke_layout = QVBoxLayout(self.background)
        karaoke_layout.setContentsMargins(36, 28, 36, 24)
        karaoke_layout.setSpacing(14)

        self.song_title = QLabel("Выберите песню из каталога")
        self.song_title.setObjectName("songTitle")
        self.song_title.setTextFormat(Qt.TextFormat.PlainText)
        karaoke_layout.addWidget(self.song_title)

        karaoke_layout.addStretch()

        self.previous_line = lyric_label("previousLine")
        self.current_line = lyric_label("currentLine")
        self.next_line = lyric_label("nextLine")

        karaoke_layout.addWidget(self.previous_line)
        karaoke_layout.addWidget(self.current_line)
        karaoke_layout.addWidget(self.next_line)

        karaoke_layout.addStretch()

        controls = QWidget() # управление воспроизведением
        controls.setObjectName("controls")
        controls_layout = QVBoxLayout(controls)

        playback_row = QHBoxLayout()

        self.play_button = QPushButton("▶ Воспроизвести")
        self.time_label = QLabel("00:00 / 00:00")

        playback_row.addWidget(self.play_button)
        playback_row.addStretch()
        playback_row.addWidget(self.time_label)
        controls_layout.addLayout(playback_row)

        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        controls_layout.addWidget(self.seek_slider)

        volume_row = QHBoxLayout()
        volume_row.addWidget(QLabel("Громкость"))

        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        volume_row.addWidget(self.volume_slider)

        controls_layout.addLayout(volume_row)
        karaoke_layout.addWidget(controls)

        layout.addWidget(self.background, 1)

    def set_lines(self,
        previous: str = "",
        current: str = "",
        next_: str = "") -> None:
        self.previous_line.setText(previous)
        self.current_line.setText(current)
        self.next_line.setText(next_)