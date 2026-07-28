from andrea_ai_studio.ui.main_window import MainWindow


def test_main_window_title(qtbot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.windowTitle() == "Andrea AI Studio Ultimate Edition"


def test_navigation_contains_expected_pages(qtbot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.navigation.count() == 5
    assert window.pages.count() == 5


def test_navigation_changes_page(qtbot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    window.navigation.setCurrentRow(1)

    assert window.pages.currentIndex() == 1
