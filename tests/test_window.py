from andrea_ai_studio.ui.main_window import MainWindow
def test_main_window_title(qtbot):
    w=MainWindow(); qtbot.addWidget(w); assert w.windowTitle()=="Andrea AI Studio Ultimate Edition"
