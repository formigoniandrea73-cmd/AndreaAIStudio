from __future__ import annotations

from pathlib import Path
import os

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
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

from andrea_ai_studio.core.face_swap import (
    FaceSwapValidationError,
    create_face_swap_job,
)
from andrea_ai_studio.core.facefusion_connector import (
    FaceFusionInstallation,
    discover_facefusion,
    inspect_facefusion_root,
    load_facefusion_config,
    save_facefusion_config,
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
            self.set_path(Path(filename))

    def set_path(self, path: Path) -> None:
        self.selected_path = Path(path)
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
                "Preparazione lavori e collegamento FaceFusion",
                "Connector attivo",
            )
        )
        cards.addWidget(
            self._create_card(
                "Upscaling",
                "Miglioramento della qualità video",
                "In preparazione",
            )
        )
        cards.addWidget(
            self._create_card(
                "Traduzione",
                "Audio e sottotitoli multilingua",
                "In preparazione",
            )
        )

        recent_title = QLabel("Attività recente")
        recent_title.setObjectName("sectionTitle")

        recent = QFrame()
        recent.setObjectName("panel")
        recent_layout = QVBoxLayout(recent)
        recent_layout.setContentsMargins(20, 18, 20, 18)

        placeholder = QLabel(
            "I lavori Face Swap vengono salvati automaticamente "
            "nella cartella del progetto."
        )
        placeholder.setObjectName("emptyState")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder.setWordWrap(True)
        placeholder.setMinimumHeight(180)

        recent_layout.addWidget(placeholder)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addLayout(cards)
        root.addWidget(recent_title)
        root.addWidget(recent, 1)

    @staticmethod
    def _create_card(
        title: str,
        description: str,
        state_text: str,
    ) -> QFrame:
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

        state = QLabel(state_text)
        state.setObjectName("badge")

        layout.addWidget(title_label)
        layout.addWidget(description_label)
        layout.addStretch()
        layout.addWidget(state, alignment=Qt.AlignmentFlag.AlignLeft)

        return card


class FaceSwapPage(QWidget):
    def __init__(
        self,
        jobs_root: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.jobs_root = Path(jobs_root)
        self.current_job_directory: Path | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(20)

        title = QLabel("Face Swap")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Seleziona un volto e un video. Il programma verifica i file "
            "e prepara automaticamente il lavoro."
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

        output_note = QLabel(f"Cartella lavori: {self.jobs_root}")
        output_note.setObjectName("mutedText")
        output_note.setWordWrap(True)

        options_layout.addWidget(options_title)
        options_layout.addWidget(options_note)
        options_layout.addWidget(output_note)

        self.start_button = QPushButton("PREPARA LAVORO FACE SWAP")
        self.start_button.setObjectName("primaryButton")
        self.start_button.setMinimumHeight(54)
        self.start_button.clicked.connect(self._prepare_job)

        self.open_folder_button = QPushButton("APRI CARTELLA LAVORO")
        self.open_folder_button.setObjectName("secondaryButton")
        self.open_folder_button.setEnabled(False)
        self.open_folder_button.clicked.connect(self._open_job_folder)

        buttons = QHBoxLayout()
        buttons.addWidget(self.start_button, 1)
        buttons.addWidget(self.open_folder_button)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.status = QLabel("Pronto")
        self.status.setObjectName("statusText")
        self.status.setWordWrap(True)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addWidget(self.face_selector)
        root.addWidget(self.video_selector)
        root.addWidget(options_panel)
        root.addStretch(1)
        root.addLayout(buttons)
        root.addWidget(self.progress)
        root.addWidget(self.status)

    def _prepare_job(self) -> None:
        if self.face_selector.selected_path is None:
            QMessageBox.warning(
                self,
                "Immagine mancante",
                "Seleziona prima l'immagine del volto.",
            )
            return

        if self.video_selector.selected_path is None:
            QMessageBox.warning(
                self,
                "Video mancante",
                "Seleziona prima il video di destinazione.",
            )
            return

        self.start_button.setEnabled(False)
        self.progress.setValue(15)
        self.status.setText("Verifica dei file in corso...")

        try:
            job = create_face_swap_job(
                face_path=self.face_selector.selected_path,
                video_path=self.video_selector.selected_path,
                jobs_root=self.jobs_root,
            )
        except FaceSwapValidationError as exc:
            self.progress.setValue(0)
            self.status.setText("Verifica non riuscita.")
            QMessageBox.warning(
                self,
                "File non valido",
                str(exc),
            )
            return
        except OSError as exc:
            self.progress.setValue(0)
            self.status.setText("Impossibile creare la cartella di lavoro.")
            QMessageBox.critical(
                self,
                "Errore cartella",
                f"Non è stato possibile preparare il lavoro:\n{exc}",
            )
            return
        finally:
            self.start_button.setEnabled(True)

        self.current_job_directory = job.output_directory
        self.progress.setValue(100)
        self.open_folder_button.setEnabled(True)
        self.status.setText(
            "Lavoro pronto. Configurazione creata in:\n"
            f"{job.metadata_path}"
        )

        QMessageBox.information(
            self,
            "Lavoro preparato",
            "Il lavoro Face Swap è stato creato correttamente.\n\n"
            f"Cartella:\n{job.output_directory}",
        )

    def _open_job_folder(self) -> None:
        if self.current_job_directory is None:
            return

        directory = self.current_job_directory.resolve()

        if os.name == "nt":
            os.startfile(str(directory))  # type: ignore[attr-defined]
            return

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))


class FaceFusionSettingsPage(QWidget):
    def __init__(
        self,
        config_path: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.config_path = Path(config_path)
        self.installation: FaceFusionInstallation | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(18)

        title = QLabel("Impostazioni FaceFusion")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Rileva automaticamente FaceFusion oppure seleziona "
            "manualmente la sua cartella."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        panel = QFrame()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(20, 18, 20, 18)
        panel_layout.setSpacing(12)

        self.status = QLabel("Configurazione non ancora verificata")
        self.status.setObjectName("statusText")
        self.status.setWordWrap(True)

        auto_button = QPushButton("RILEVA AUTOMATICAMENTE")
        auto_button.setObjectName("primaryButton")
        auto_button.clicked.connect(self._auto_detect)

        choose_button = QPushButton("SCEGLI CARTELLA FACEFUSION")
        choose_button.setObjectName("secondaryButton")
        choose_button.clicked.connect(self._choose_folder)

        self.save_button = QPushButton("SALVA CONFIGURAZIONE")
        self.save_button.setObjectName("secondaryButton")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self._save)

        buttons = QHBoxLayout()
        buttons.addWidget(auto_button)
        buttons.addWidget(choose_button)
        buttons.addWidget(self.save_button)

        panel_layout.addWidget(self.status)
        panel_layout.addLayout(buttons)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addWidget(panel)
        root.addStretch(1)

        self._load_existing()

    def _load_existing(self) -> None:
        installation = load_facefusion_config(self.config_path)
        if installation is None:
            return

        self._set_installation(installation, "Configurazione caricata")

    def _auto_detect(self) -> None:
        self.status.setText(
            "Ricerca intelligente in corso: Conda, ambienti virtuali, "
            "PATH e cartelle utente..."
        )

        installations = discover_facefusion()

        if not installations:
            self.installation = None
            self.save_button.setEnabled(False)
            self.status.setText(
                "FaceFusion non è stato trovato automaticamente. "
                "La ricerca ha controllato Conda, virtual environment, "
                "PATH e le cartelle più comuni. Usa il pulsante per "
                "scegliere manualmente la cartella."
            )
            return

        best = installations[0]
        self._set_installation(
            best,
            (
                "Migliore installazione FaceFusion rilevata "
                f"(punteggio {best.score})"
            ),
        )

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleziona la cartella principale di FaceFusion",
            str(Path.home()),
        )

        if not folder:
            return

        installation = inspect_facefusion_root(Path(folder))

        if installation is None:
            self.installation = None
            self.save_button.setEnabled(False)
            QMessageBox.warning(
                self,
                "Installazione non riconosciuta",
                "Nella cartella selezionata non è stato trovato "
                "un launcher FaceFusion valido.",
            )
            return

        self._set_installation(
            installation,
            "FaceFusion selezionato manualmente",
        )

    def _set_installation(
        self,
        installation: FaceFusionInstallation,
        prefix: str,
    ) -> None:
        self.installation = installation
        self.save_button.setEnabled(True)
        python_text = (
            str(installation.python_executable)
            if installation.python_executable
            else "Python dedicato non rilevato"
        )

        self.status.setText(
            f"{prefix}\n\n"
            f"Cartella: {installation.root}\n"
            f"Launcher: {installation.launcher}\n"
            f"Python: {python_text}\n"
            f"Backend suggerito: {installation.backend}\n"
            f"Dettagli: {installation.details}"
        )

    def _save(self) -> None:
        if self.installation is None:
            return

        try:
            saved_path = save_facefusion_config(
                self.installation,
                self.config_path,
            )
        except OSError as exc:
            QMessageBox.critical(
                self,
                "Errore salvataggio",
                f"Impossibile salvare la configurazione:\n{exc}",
            )
            return

        QMessageBox.information(
            self,
            "Configurazione salvata",
            f"Configurazione FaceFusion salvata in:\n{saved_path}",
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
        ("Impostazioni", "Configurazione FaceFusion"),
    )

    def __init__(self) -> None:
        super().__init__()

        self.paths = get_app_paths()
        self.jobs_root = self._resolve_jobs_root()
        self.facefusion_config_path = (
            self.jobs_root.parent / "facefusion_config.json"
        )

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

    def _resolve_jobs_root(self) -> Path:
        for attribute in (
            "data_dir",
            "projects_dir",
            "workspace_dir",
        ):
            value = getattr(self.paths, attribute, None)
            if value:
                return Path(value) / "face_swap_jobs"

        return Path.home() / "AndreaAIStudio" / "face_swap_jobs"

    def _build_pages(self) -> QStackedWidget:
        pages = QStackedWidget()
        pages.setObjectName("pageStack")

        pages.addWidget(DashboardPage())
        pages.addWidget(FaceSwapPage(self.jobs_root))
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
            FaceFusionSettingsPage(self.facefusion_config_path)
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

        version = QLabel("Versione 0.5.0-alpha")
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
