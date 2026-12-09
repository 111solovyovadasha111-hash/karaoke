from bisect import bisect_right
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl, Qt
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QFileDialog, QListWidgetItem, QMainWindow

from karaoke_view import KaraokeView
from song_library import Song, scan_library


class KaraokeWindow(QMainWindow): # наследуемся от класса для создания главного окна
    def __init__(self, library_root: Path):
        super().__init__()

        self.setWindowTitle("Караоке-плеер")
        self.resize(1200, 720)

        self.library_root = library_root
        self.songs: list[Song] = []
        self.current_song: Song | None = None
        self.line_times: list[int] = [] # тайминги текущей песни
        self.displayed_line_index: int | None = None # индекс выведенной строки

        self.view = KaraokeView() # интерфейс караоке
        self.setCentralWidget(self.view)

        self.player = QMediaPlayer(self) # создаем аудиоплеер
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0.7)

        self._connect_signals()

        self.timer = QTimer(self)
        self.timer.setInterval(40) # каждые 40мс проверяет позицию трека
        self.timer.timeout.connect(self._update_position)
        self.timer.start()

        self.refresh_catalog() # сканируем папку с песнями

    def _connect_signals(self) -> None:
        """ подключение событий """
        view = self.view

        # реакция на нажатие кнопок
        view.search.textChanged.connect(self._show_catalog)
        view.refresh_button.clicked.connect(self.refresh_catalog)
        view.folder_button.clicked.connect(self.choose_library)
        view.song_list.itemClicked.connect(self._on_song_clicked)

        view.play_button.clicked.connect(self.toggle_playback)
        view.seek_slider.sliderMoved.connect(self.player.setPosition)
        view.seek_slider.sliderReleased.connect(self._seek_on_release)
        view.volume_slider.valueChanged.connect(
            lambda value: self.audio_output.setVolume(value / 100)
        ) # ползунок громкости

        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.playbackStateChanged.connect(self._on_playback_state_changed)
        self.player.errorOccurred.connect(self._on_player_error)

    def refresh_catalog(self) -> None:
        self.songs = scan_library(self.library_root)
        self._show_catalog()

    def choose_library(self) -> None:
        folder = QFileDialog.getExistingDirectory(self,
            "Выберите папку с песнями",
            str(self.library_root))
        if folder:
            self.library_root = Path(folder)
            self.refresh_catalog()

    def _show_catalog(self, _text: str = "") -> None:
        query = self.view.search.text().strip().casefold()
        self.view.song_list.clear()

        shown = 0
        for index, song in enumerate(self.songs):
            if query not in f"{song.artist} {song.title}".casefold():
                continue

            name = (f"{song.artist} — {song.title}" if song.artist else song.title)
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, index)
            self.view.song_list.addItem(item)
            shown += 1

        if not self.songs:
            self.view.status.setText("Песни не найдены. Добавьте аудио в папку songs.")
        else:
            self.view.status.setText(f"Песен: {len(self.songs)} · показано: {shown}")

    def _on_song_clicked(self, item: QListWidgetItem) -> None:
        index = item.data(Qt.ItemDataRole.UserRole)
        self.load_song(self.songs[int(index)])

    def load_song(self, song: Song) -> None:
        self.player.stop()

        self.current_song = song
        self.line_times = ([line.time_ms for line in song.lyrics.lines]
            if song.lyrics else [])
        self.displayed_line_index = None

        title = (f"{song.artist} — {song.title}"
            if song.artist else song.title)
        self.view.song_title.setText(title)
        self.view.background.set_image(song.background_path)
        self.view.set_lines()

        if song.lyrics_error:
            self.view.set_lines(current="Ошибка чтения текста",
                next_=song.lyrics_error)
        elif song.lyrics_path is None:
            self.view.set_lines(current="Файл .irc/.lrc не найден")
        elif not self.line_times:
            self.view.set_lines(current="В файле нет строк с временными метками")
        else:
            self._update_lyrics(0)

        self.view.seek_slider.setValue(0)
        self.view.time_label.setText("00:00 / 00:00")

        self.player.setSource(QUrl.fromLocalFile(str(song.audio_path.resolve())))
        self.player.play()

    def toggle_playback(self) -> None:
        if self.current_song is None:
            return

        if self.player.playbackState()== QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            return

        duration = self.player.duration()
        if duration > 0 and self.player.position() >= duration:
            self.player.setPosition(0)

        self.player.play()

    def _seek_on_release(self) -> None:
        self.player.setPosition(self.view.seek_slider.value())

    def _on_duration_changed(self, duration: int) -> None:
        self.view.seek_slider.setRange(0, max(0, duration))

    def _on_playback_state_changed(self, state) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.view.play_button.setText("Пауза" if playing else "Воспроизвести" )

    def _on_player_error(self, _error, message: str) -> None:
        self.view.status.setText(f"Ошибка воспроизведения: {message or 'неизвестная ошибка'}")

    def _update_position(self) -> None:
        if self.current_song is None:
            return

        position = max(0, self.player.position())
        duration = max(0, self.player.duration())

        if not self.view.seek_slider.isSliderDown(): # если не удерживается ползунок
            self.view.seek_slider.setValue(min(position, duration)) # обновляется позиция ползунка


        self.view.time_label.setText( # 00:12 / 03:22
            f"{self._format_time(position)} / "
            f"{self._format_time(duration)}")
        self._update_lyrics(position)

    def _update_lyrics(self, position_ms: int) -> None:
        if not self.current_song or not self.current_song.lyrics:
            return

        lines = self.current_song.lyrics.lines
        if not lines:
            return

        index = bisect_right(self.line_times, position_ms) - 1 # индекс строки которая последняя началась
        if index == self.displayed_line_index:
            return

        self.displayed_line_index = index
        # передвигаем индекс текущей строки
        self.view.set_lines(previous=lines[index - 1].text if index > 0 else "",
            current=lines[index].text if index >= 0 else "",
            next_=lines[index + 1].text
            if index + 1 < len(lines) else "",)

    @staticmethod
    def _format_time(milliseconds: int) -> str:
        seconds = max(0, milliseconds) // 1000
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"