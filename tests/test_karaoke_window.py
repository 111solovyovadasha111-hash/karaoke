import karaoke_window as karaoke_module
import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtMultimedia import QMediaPlayer as QtMediaPlayer

from karaoke_window import KaraokeWindow


class FakeAudioOutput:
    """ заглушка аудиовыхода """

    def __init__(self, _parent=None):
        self.volume = 1.0

    def setVolume(self, value: float) -> None:
        self.volume = value


class FakeMediaPlayer(QObject):
    """ заглушка аудиоплеера с сигналами и нужными методами."""

    durationChanged = Signal(int)
    playbackStateChanged = Signal(object)
    errorOccurred = Signal(object, str)

    PlaybackState = QtMediaPlayer.PlaybackState

    def __init__(self, parent=None):
        super().__init__(parent)

        self._position = 0
        self._duration = 0
        self._state = self.PlaybackState.StoppedState
        self.source = None
        self.audio_output = None

    def setAudioOutput(self, audio_output) -> None:
        self.audio_output = audio_output

    def setSource(self, source) -> None:
        self.source = source
        self._position = 0
        self._duration = 10_000
        self.durationChanged.emit(self._duration)

    def setPosition(self, position: int) -> None:
        self._position = position

    def position(self) -> int:
        return self._position

    def duration(self) -> int:
        return self._duration

    def playbackState(self):
        return self._state

    def play(self) -> None:
        self._state = self.PlaybackState.PlayingState
        self.playbackStateChanged.emit(self._state)

    def pause(self) -> None:
        self._state = self.PlaybackState.PausedState
        self.playbackStateChanged.emit(self._state)

    def stop(self) -> None:
        self._state = self.PlaybackState.StoppedState
        self.playbackStateChanged.emit(self._state)


@pytest.fixture
def window(monkeypatch, qapp, tmp_path):
    # заменяем QMediaPlayer и QAudioOutput внутри karaoke_module на заглушки
    monkeypatch.setattr(karaoke_module, "QMediaPlayer", FakeMediaPlayer)
    monkeypatch.setattr(karaoke_module, "QAudioOutput", FakeAudioOutput)

    karaoke_window = KaraokeWindow(tmp_path / "songs")

    yield karaoke_window

    karaoke_window.timer.stop()
    karaoke_window.close()


def add_song(root, folder_name, title, artist, lyrics):
    """ создает тестовую папку песни и возвращает её аудио """
    song_folder = root / folder_name
    song_folder.mkdir(parents=True, exist_ok=True)

    audio_path = song_folder / "track.mp3"
    audio_path.write_bytes(b"fake audio")

    lyrics_path = song_folder / "lyrics.irc"
    lyrics_path.write_text(f"[ar: {artist}]\n"
        f"[ti: {title}]\n"
        f"{lyrics}",
        encoding="utf-8",)

    return audio_path


def test_search_filters_catalog(window):
    add_song(window.library_root,
        "песня1",
        "песня1",
        "певец1",
        "[00:00.000]песня1\n",)

    add_song(window.library_root,
        "песня2",
        "песня2",
        "певец2",
        "[00:00.000]песня2\n",)

    window.refresh_catalog()

    assert window.view.song_list.count() == 2

    window.view.search.setText("ПЕВЕЦ2")

    assert window.view.song_list.count() == 1
    assert window.view.song_list.item(0).text() == "певец2 — песня2"


def test_load_song_updates_lyrics_and_player(window):
    add_song(
        window.library_root,
        "Песня",
        "Песня",
        "Певец",
        "[00:00.000]1\n"
        "[00:05.000]2\n"
        "[00:10.000]3\n",
    )

    window.refresh_catalog()
    song = window.songs[0]

    window.load_song(song)

    assert window.view.song_title.text() == "Певец — Песня"
    assert window.view.previous_line.text() == ""
    assert window.view.current_line.text() == "1"
    assert window.view.next_line.text() == "2"
    assert window.player.playbackState() == (
        FakeMediaPlayer.PlaybackState.PlayingState
    )

    # имитация того, что трек дошёл до 5,5 секунды
    window.player.setPosition(5500)
    window._update_position()

    assert window.view.seek_slider.value() == 5500
    assert window.view.time_label.text() == "00:05 / 00:10"
    assert window.view.previous_line.text() == "1"
    assert window.view.current_line.text() == "2"
    assert window.view.next_line.text() == "3"


def test_play_button_toggles_pause_and_play(window):
    add_song(
        window.library_root,
        "песня",
        "песня",
        "певец",
        "[00:00.000]1\n",
    )

    window.refresh_catalog()
    window.load_song(window.songs[0])

    assert window.view.play_button.text() == "Пауза"

    window.toggle_playback()

    assert (window.player.playbackState() ==
            FakeMediaPlayer.PlaybackState.PausedState)
    assert window.view.play_button.text() == "Воспроизвести"

    window.toggle_playback()

    assert (window.player.playbackState() ==
        FakeMediaPlayer.PlaybackState.PlayingState)

    assert window.view.play_button.text() == "Пауза"


def test_seek_slider_changes_player_position(window):
    add_song(
        window.library_root,
        "песня",
        "песня",
        "певец",
        "[00:00.000]1\n",
    )

    window.refresh_catalog()
    window.load_song(window.songs[0])

    window.view.seek_slider.setValue(2500)
    window._seek_on_release()

    assert window.player.position() == 2500


def test_song_without_lyrics_shows_message(window):
    song_folder = window.library_root / "audio"
    song_folder.mkdir(parents=True)
    (song_folder / "track.mp3").write_bytes(b"fake audio")

    window.refresh_catalog()
    window.load_song(window.songs[0])

    assert (window.view.current_line.text() ==
            "Файл .irc/.lrc не найден")