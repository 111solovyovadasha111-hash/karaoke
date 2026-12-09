from dataclasses import dataclass
from pathlib import Path

from lrc_parser import LrcData, load_lrc


AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac"}
LYRIC_EXTENSIONS = {".irc", ".lrc"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@dataclass
class Song:
    audio_path: Path
    lyrics_path: Path | None
    background_path: Path | None
    title: str
    artist: str
    lyrics: LrcData | None = None
    lyrics_error: str | None = None


def _find_companion(files: list[Path],
        audio_path: Path,
        extensions: set[str], # ищем текст или картинку для аудио
        generic_name: str,) -> Path | None:

    candidates = sorted((file for file in files if file.suffix.lower() in extensions),
        key=lambda file: file.name.casefold())# сортировка без учета регистра

    for file in candidates:
        if file.stem.casefold() == audio_path.stem.casefold(): # названия аудио совпадает с файлом
            return file

    for file in candidates: # ищем файл background/lyrics
        if file.stem.casefold() == generic_name:
            return file

    return candidates[0] if len(candidates) == 1 else None


def scan_library(root: Path) -> list[Song]:
    root.mkdir(parents=True, exist_ok=True)
    songs = []

    audio_files = sorted(( path for path in root.rglob("*")
            if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS),
        key=lambda path: path.as_posix().casefold(), # сортировка по полному пути
    )

    for audio_path in audio_files:
        folder_files = [ path for path in audio_path.parent.iterdir()
            if path.is_file() ] # все файлы в директории аудио

        lyrics_path = _find_companion(folder_files, audio_path, LYRIC_EXTENSIONS, "lyrics")

        lyrics = None
        lyrics_error = None
        metadata = {}

        if lyrics_path is not None:
            try:
                lyrics = load_lrc(lyrics_path)
                metadata = lyrics.metadata
            except (OSError, UnicodeError, ValueError) as error:
                lyrics_error = str(error)

        background_path = _find_companion(folder_files, audio_path, IMAGE_EXTENSIONS, "background")

        songs.append(Song(
                audio_path=audio_path,
                lyrics_path=lyrics_path,
                background_path=background_path,
                title=metadata.get("ti") or audio_path.stem,
                artist=metadata.get("ar") or "",
                lyrics=lyrics,
                lyrics_error=lyrics_error,))

    return songs