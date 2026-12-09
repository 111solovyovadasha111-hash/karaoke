import os

# устанавливаем режим без вывода на экран
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def qapp():
    """ создает приложение в фоновом режиме для всех тестов"""
    app = QApplication.instance()

    if app is None:
        app = QApplication([])

    yield app