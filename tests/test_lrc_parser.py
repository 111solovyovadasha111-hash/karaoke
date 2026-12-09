import pytest

from lrc_parser import line_at, load_lrc, parse_lrc


def test_parse_metadata_ignores_untimed_text_and_sorts_lines():
    text = """
[ar: Smash Mouth]
[ti: All Star]
[offset: +100]

Текст без временной метки — не строка песни.

[00:05.103]Second line
[00:00.000]First line
[00:09.270]Third line
[00:00.000]
"""

    data = parse_lrc(text)

    assert data.metadata["ar"] == "Smash Mouth"
    assert data.metadata["ti"] == "All Star"
    assert data.offset_ms == 100

    # строки отсортированы по времени
    assert [(line.time_ms, line.text) for line in data.lines] == [
        (100, "First line"),
        (5203, "Second line"),
        (9370, "Third line"),
    ]


def test_parse_line_with_multiple_timestamps():
    data = parse_lrc("[00:01.000][00:02.000]текст")

    assert [(line.time_ms, line.text) for line in data.lines] == [
        (1000, "текст"),
        (2000, "текст"),
    ]


def test_load_lrc_reads_utf8_bom(tmp_path):
    path = tmp_path / "lyrics.irc"
    path.write_text(
        "\ufeff[ti: Тест]\n[00:00.000]Привет\n",
        encoding="utf-8",
    )

    data = load_lrc(path)

    assert data.metadata["ti"] == "Тест"
    assert data.lines[0].text == "Привет"


def test_line_at_returns_line_for_position():
    data = parse_lrc(
        "[00:01.000]Первый\n"
        "[00:02.500]Второй\n"
    )

    assert line_at(data, 999) is None
    assert line_at(data, 1000).text == "Первый"
    assert line_at(data, 2499).text == "Первый"
    assert line_at(data, 2500).text == "Второй"


def test_parse_rejects_seconds_greater_than_59():
    with pytest.raises(ValueError, match="секунды"):
        parse_lrc("[00:60.000]плохая строка")


def test_parse_rejects_invalid_offset():
    with pytest.raises(ValueError, match="offset"):
        parse_lrc("[offset: пупупу]\n"
            "[00:00.000]текст\n")