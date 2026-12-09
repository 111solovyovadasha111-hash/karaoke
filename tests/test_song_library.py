from song_library import scan_library


def test_scan_library_reads_metadata_and_background_path(tmp_path):
    library = tmp_path / "songs"
    song_folder = library / "какой-то певец - какая-то песня"
    song_folder.mkdir(parents=True)

    audio_path = song_folder / "track.mp3"
    audio_path.write_bytes(b"fake audio")

    lyrics_path = song_folder / "lyrics.irc"
    lyrics_path.write_text(
        "[ar: какой-то певец]\n"
        "[ti: какая-то песня]\n"
        "[background: cover.png]\n"
        "[00:00.000]строка\n",
        encoding="utf-8",
    )

    background_path = song_folder / "cover.png"
    background_path.write_bytes(b"fake image")

    songs = scan_library(library)

    assert len(songs) == 1

    song = songs[0]
    assert song.audio_path == audio_path
    assert song.lyrics_path == lyrics_path
    assert song.background_path == background_path
    assert song.title == "какая-то песня"
    assert song.artist == "какой-то певец"
    assert song.lyrics is not None
    assert song.lyrics.lines[0].text == "строка"
    assert song.lyrics_error is None


def test_scan_library_prefers_files_matching_audio_name(tmp_path):
    library = tmp_path / "songs"
    song_folder = library / "какая-то песня"
    song_folder.mkdir(parents=True)

    (song_folder / "track.mp3").write_bytes(b"fake audio")

    # общий файл текста
    (song_folder / "lyrics.irc").write_text(
        "[ti: какая-то песня]\n[00:00.000]какая-то песня\n",
        encoding="utf-8",
    )

    # файл, у которого имя совпадает с аудио - приоритетнее
    matching_lyrics = song_folder / "track.lrc"
    matching_lyrics.write_text(
        "[ti: другая песня]\n[00:00.000]другая песня\n",
        encoding="utf-8",
    )

    (song_folder / "background.jpg").write_bytes(b"fake image")

    # картинка с таким же именем тоже приоритетнее
    matching_background = song_folder / "track.png"
    matching_background.write_bytes(b"priority image")

    songs = scan_library(library)

    assert len(songs) == 1
    assert songs[0].lyrics_path == matching_lyrics
    assert songs[0].title == "другая песня"
    assert songs[0].background_path == matching_background


def test_scan_library_handles_song_without_lyrics_or_background(tmp_path):
    library = tmp_path / "songs"
    song_folder = library / "песня"
    song_folder.mkdir(parents=True)

    audio_path = song_folder / "track.mp3"
    audio_path.write_bytes(b"fake audio")

    songs = scan_library(library)

    assert len(songs) == 1
    assert songs[0].audio_path == audio_path
    assert songs[0].lyrics_path is None
    assert songs[0].lyrics is None
    assert songs[0].background_path is None


def test_scan_library_reports_lyrics_parse_error(tmp_path):
    library = tmp_path / "songs"
    song_folder = library / "песня"
    song_folder.mkdir(parents=True)

    (song_folder / "track.mp3").write_bytes(b"fake audio")
    (song_folder / "lyrics.irc").write_text(
        "[offset: ааааааа]\n"
        "[00:00.000]аааа\n",
        encoding="utf-8",
    )

    songs = scan_library(library)

    assert len(songs) == 1
    assert songs[0].lyrics is None
    assert songs[0].lyrics_error is not None