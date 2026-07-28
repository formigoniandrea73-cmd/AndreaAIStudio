import sys
from PySide6.QtWidgets import QApplication
from andrea_ai_studio.core.logging_setup import configure_logging
from andrea_ai_studio.ui.main_window import MainWindow

def main():
    configure_logging()
    app=QApplication(sys.argv)
    app.setApplicationName("Andrea AI Studio Ultimate Edition")
    window=MainWindow()
    window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
