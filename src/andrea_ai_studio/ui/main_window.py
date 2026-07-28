from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from andrea_ai_studio.core.settings import get_app_paths


class FileSelector(QFrame):
    def __init__(
        self,
        title: str,
        file_filter: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._title = title
        self._file_filter = file_filter
        self.selected_path: Path | None = None

        self.setObjectName("fileSelector")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(14)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(3)

        title_label = QLabel(title)
        title_label.setObjectName("selectorTitle")

        self.path_label = QLabel("Nessun file selezionato")
        self.path_label.setObjectName("selectorPath")
        self.path_label.setWordWrap(True)

        text_layout.addWidget(title_label)
        text_layout.addWidget(self.path_label)

        button = QPushButton("Scegli file")
        button.setObjectName("secondaryButton")
        button.clicked.connect(self._choose_file)

        layout.addLayout(text_layout, 1)
        layout.addWidget(button)

    def _choose_file(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            f"Seleziona {self._title.lower()}",
            "",
            self._file_filter,
        )

        if filename:
            self.selected_path = Path(filename)
            self.path_label.setText(str(self.selected_path))


class DashboardPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(22)

        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Gestisci i tuoi progetti e accedi rapidamente "
            "agli strumenti principali."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        cards = QHBoxLayout()
        cards.setSpacing(18)
        cards.addWidget(
            self._create_card(
                "Face Swap",
                "Sostituzione del volto nei video",
            )
        )
        cards.addWidget(
            self._create_card(
                "Upscaling",
                "Miglioramento della qualità video",
            )
        )
        cards.addWidget(
            self._create_card(
                "Traduzione",
                "Audio e sottotitoli multilingua",
            )
        )

        recent_title = QLabel("Attività recente")
        recent_title.setObjectName("sectionTitle")

        recent = QFrame()
        recent.setObjectName("panel")

        recent_layout = QVBoxLayout(recent)
        recent_layout.setContentsMargins(20, 18, 20, 18)

        placeholder = QLabel(
            "Nessun progetto recente.\n"
            "Avvia il tuo primo lavoro dalla sezione Face Swap."
        )
        placeholder.setObjectName("emptyState")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder.setMinimumHeight(180)

        recent_layout.addWidget(placeholder)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addLayout(cards)
        root.addWidget(recent_title)
        root.addWidget(recent, 1)

    @staticmethod
    def _create_card(title: str, description: str) -> QFrame:
        card = QFrame()
        card.setObjectName("toolCard")
        card.setMinimumHeight(135)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)

        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")

        description_label = QLabel(description)
        description_label.setObjectName("cardDescription")
        description_label.setWordWrap(True)

        state = QLabel("In preparazione")
        state.setObjectName("badge")

        layout.addWidget(title_label)
        layout.addWidget(description_label)
        layout.addStretch()
        layout.addWidget(
            state,
            alignment=Qt.AlignmentFlag.AlignLeft,
        )

        return card


class FaceSwapPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(20)

        title = QLabel("Face Swap")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Seleziona un volto e un video. Il motore di elaborazione "
            "verrà collegato nel prossimo modulo."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        self.face_selector = FileSelector(
            "Immagine del volto",
            "Immagini (*.jpg *.jpeg *.png *.webp *.bmp)",
        )

        self.video_selector = FileSelector(
            "Video di destinazione",
            "Video (*.mp4 *.mkv *.mov *.avi *.webm)",
        )

        options_panel = QFrame()
        options_panel.setObjectName("panel")

        options_layout = QVBoxLayout(options_panel)
        options_layout.setContentsMargins(20, 18, 20, 18)
        options_layout.setSpacing(12)

        options_title = QLabel("Impostazioni elaborazione")
        options_title.setObjectName("sectionTitle")

        options_note = QLabel(
            "Profilo attivo: bilanciato per Intel Iris Xe · "
            "qualità media · esportazione MP4"
        )
        options_note.setObjectName("mutedText")
        options_note.setWordWrap(True)

        options_layout.addWidget(options_title)
        options_layout.addWidget(options_note)

        self.start_button = QPushButton("AVVIA ELABORAZIONE")
        self.start_button.setObjectName("primaryButton")
        self.start_button.setMinimumHeight(54)
        self.start_button.clicked.connect(self._start)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.status = QLabel("Pronto")
        self.status.setObjectName("statusText")

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addWidget(self.face_selector)
        root.addWidget(self.video_selector)
        root.addWidget(options_panel)
        root.addStretch(1)
        root.addWidget(self.start_button)
        root.addWidget(self.progress)
        root.addWidget(self.status)

    def _start(self) -> None:
        missing: list[str] = []

        if self.face_selector.selected_path is None:
            missing.append("l'immagine del volto")

        if self.video_selector.selected_path is None:
            missing.append("il video di destinazione")

        if missing:
            QMessageBox.warning(
                self,
                "File mancanti",
                "Seleziona prima " + " e ".join(missing) + ".",
            )
            return

        self.progress.setValue(10)
        self.status.setText(
            "File verificati. Il motore Face Swap verrà "
            "collegato nel prossimo modulo."
        )


class PlaceholderPage(QWidget):
    def __init__(
        self,
        title: str,
        description: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)

        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")

        description_label = QLabel(description)
        description_label.setObjectName("pageSubtitle")
        description_label.setWordWrap(True)

        panel = QFrame()
        panel.setObjectName("panel")

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 24, 24, 24)

        placeholder = QLabel("Modulo in preparazione")
        placeholder.setObjectName("emptyState")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)

        panel_layout.addWidget(placeholder)

        root.addWidget(title_label)
        root.addWidget(description_label)
        root.addSpacing(18)
        root.addWidget(panel, 1)


class MainWindow(QMainWindow):
    NAVIGATION = (
        ("Dashboard", "Panoramica del progetto"),
        ("Face Swap", "Sostituzione volto nei video"),
        ("Upscaling", "Miglioramento video e immagini"),
        ("Traduzione", "Audio e sottotitoli"),
        ("Impostazioni", "Configurazione applicazione"),
    )

    def __init__(self) -> None:
        super().__init__()

        self.paths = get_app_paths()

        self.setWindowTitle("Andrea AI Studio Ultimate Edition")
        self.setMinimumSize(1100, 700)
        self.resize(1280, 800)

        shell = QWidget()
        shell.setObjectName("appShell")
        self.setCentralWidget(shell)

        layout = QHBoxLayout(shell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.pages = self._build_pages()
        sidebar = self._build_sidebar()

        layout.addWidget(sidebar)
        layout.addWidget(self.pages, 1)

        self.navigation.setCurrentRow(0)
        self.pages.setCurrentIndex(0)

        self._load_stylesheet()

    def _build_pages(self) -> QStackedWidget:
        pages = QStackedWidget()
        pages.setObjectName("pageStack")

        pages.addWidget(DashboardPage())
        pages.addWidget(FaceSwapPage())
        pages.addWidget(
            PlaceholderPage(
                "Upscaling",
                "Migliora la risoluzione mantenendo tempi "
                "e dimensioni sotto controllo.",
            )
        )
        pages.addWidget(
            PlaceholderPage(
                "Traduzione",
                "Traduci audio e sottotitoli dei video "
                "in modo guidato.",
            )
        )
        pages.addWidget(
            PlaceholderPage(
                "Impostazioni",
                "Configura cartelle, prestazioni e "
                "preferenze dell'applicazione.",
            )
        )

        return pages

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 20)
        layout.setSpacing(18)

        brand = QLabel("ANDREA\nAI STUDIO")
        brand.setObjectName("brand")

        edition = QLabel("ULTIMATE EDITION")
        edition.setObjectName("edition")

        self.navigation = QListWidget()
        self.navigation.setObjectName("navigation")
        self.navigation.setSpacing(4)
        self.navigation.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        for title, tooltip in self.NAVIGATION:
            item = QListWidgetItem(title)
            item.setToolTip(tooltip)
            self.navigation.addItem(item)

        self.navigation.currentRowChanged.connect(self._change_page)

        version = QLabel("Versione 0.2.0-alpha")
        version.setObjectName("versionLabel")

        layout.addWidget(brand)
        layout.addWidget(edition)
        layout.addSpacing(10)
        layout.addWidget(self.navigation, 1)
        layout.addWidget(version)

        return sidebar

    def _change_page(self, index: int) -> None:
        if 0 <= index < self.pages.count():
            self.pages.setCurrentIndex(index)

    def _load_stylesheet(self) -> None:
        qss_path = (
            Path(__file__).resolve().parent.parent
            / "resources"
            / "dark.qss"
        )

        if qss_path.exists():
            self.setStyleSheet(
                qss_path.read_text(encoding="utf-8")
            )
