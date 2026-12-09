from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True) # неизменяемый класс
class LyricLine:
    time_ms: int
    text: str


@dataclass
class LrcData:
    metadata: dict[str, str]
    lines: list[LyricLine]
    offset_ms: int
    times: list[int]


_TIMESTAMP_RE = re.compile( # парс [00:18.541] тут мин=0, cек=18,541
    r"\[(?:(?P<hours>\d+):)?"
    r"(?P<minutes>\d+):(?P<seconds>\d{1,2})"
    r"(?:\.(?P<fraction>\d+))?\]"
)

_METADATA_RE = re.compile( # парс [ti: All Star]
    r"^\[(?P<key>[A-Za-z][A-Za-z0-9_-]*):(?P<value>.*?)\]\s*$"
)


def _timestamp_to_ms(match: re.Match, line_number: int) -> int:
    hours = int(match.group("hours") or 0)
    minutes = int(match.group("minutes"))
    seconds = int(match.group("seconds"))

    if seconds >= 60:
        raise ValueError(
            f"некорректные секунды в lrc-файле в строке {line_number}"
        )

    if match.group("hours") is not None and minutes >= 60:
        raise ValueError(
            f"некорректные минуты в lrc-файле в строке {line_number}"
        )

    fraction = match.group("fraction") or ""
    milliseconds = int((fraction + "000")[:3]) if fraction else 0

    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + milliseconds


def parse_lrc(text: str) -> LrcData:
    metadata = {}
    raw_lines = [] # список (int, str)

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()

        if not line:
            continue

        metadata_match = _METADATA_RE.match(line)
        if metadata_match:
            key = metadata_match.group("key").lower()
            value = metadata_match.group("value").strip()
            metadata[key] = value
            continue

        timestamps = list(_TIMESTAMP_RE.finditer(line))
        if not timestamps:
            continue

        lyric_text = _TIMESTAMP_RE.sub("", line).strip()
        if not lyric_text:
            continue

        # если у строки несколько меток времени -> добавляем ее для всех меток
        for timestamp in timestamps:
            time_ms = _timestamp_to_ms(timestamp, line_number)
            raw_lines.append((time_ms, lyric_text))

    try:
        offset_ms = int(metadata.get("offset", "0").strip() or "0")
    except ValueError:
        raise ValueError(
            f"Некорректное значение тега [offset: ...]: "
            f"{metadata.get('offset')!r}"
        )

    lines = [
        LyricLine(
            time_ms=max(0, time_ms + offset_ms),
            text=lyric_text,
        )
        for time_ms, lyric_text in raw_lines
    ]

    lines.sort(key=lambda lyric_line: lyric_line.time_ms)

    return LrcData(
        metadata=metadata,
        lines=lines,
        offset_ms=offset_ms,
        times = [line.time_ms for line in lines]
    )


def load_lrc(path: str | Path) -> LrcData:
    text = Path(path).read_text(encoding="utf-8-sig")
    return parse_lrc(text)


def line_at(data: LrcData, position_ms: int) -> LyricLine | None:
    """ возвращает строку, активную в указанной позиции аудиотрека."""
    index = bisect_right(data.times, position_ms) - 1 # инд элемента, большего чем position_ms

    if index < 0:
        return None

    return data.lines[index]