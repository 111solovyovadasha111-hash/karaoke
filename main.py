import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from karaoke_window import KaraokeWindow


def main() -> None:
    app = QApplication(sys.argv)

    project_dir = Path(__file__).resolve().parent
    app.setStyleSheet((project_dir / "styles.qss").read_text(encoding="utf-8"))

    window = KaraokeWindow(project_dir / "songs")
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()