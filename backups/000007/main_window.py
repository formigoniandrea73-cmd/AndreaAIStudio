from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os

from PySide6.QtCore import QProcess, Qt, QUrl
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
    QPlainTextEdit,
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
from andrea_ai_studio.core.facefusion_runner import (
    FaceFusionRunError,
    create_run_plan,
    find_best_facefusion,
    verify_facefusion_cli,
)
from andrea_ai_studio.core.settings import get_app_paths


class FileSelector(QFrame):
    def __init__(self, title: str, file_filter: str, parent=None) -> None:
        super().__init__(parent)
        self._title = title
        self._file_filter = file_filter
        self.selected_path: Path | None = None
        self.setObjectName("fileSelector")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        text_layout = QVBoxLayout()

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
            self, f"Seleziona {self._title.lower()}", "", self._file_filter
        )
        if filename:
            self.set_path(Path(filename))

    def set_path(self, path: Path) -> None:
        self.selected_path = Path(path)
        self.path_label.setText(str(self.selected_path))


class DashboardPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(22)

        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Andrea AI Studio è pronto per eseguire FaceFusion direttamente "
            "dall'interfaccia."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        panel = QFrame()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)
        status = QLabel(
            "Integrazione completa: rilevamento, esecuzione, log, arresto "
            "e apertura del risultato."
        )
        status.setObjectName("emptyState")
        status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status.setWordWrap(True)
        panel_layout.addWidget(status)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addWidget(panel, 1)


class FaceSwapPage(QWidget):
    def __init__(
        self,
        jobs_root: Path,
        config_path: Path,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.jobs_root = Path(jobs_root)
        self.config_path = Path(config_path)
        self.current_job_directory: Path | None = None
        self.current_output_path: Path | None = None
        self.current_log_path: Path | None = None
        self.process = QProcess(self)
        self.process.setProcessChannelMode(
            QProcess.ProcessChannelMode.MergedChannels
        )
        self.process.readyReadStandardOutput.connect(self._read_process_output)
        self.process.finished.connect(self._process_finished)
        self.process.errorOccurred.connect(self._process_error)

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(14)

        title = QLabel("Face Swap completo")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Seleziona volto e video, quindi avvia FaceFusion. "
            "L'interfaccia resta utilizzabile durante l'elaborazione."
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

        self.status = QLabel("Pronto")
        self.status.setObjectName("statusText")
        self.status.setWordWrap(True)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(180)
        self.log.setPlaceholderText("Qui compariranno i messaggi di FaceFusion.")

        self.start_button = QPushButton("ESEGUI FACE SWAP")
        self.start_button.setObjectName("primaryButton")
        self.start_button.clicked.connect(self._start_face_swap)

        self.stop_button = QPushButton("INTERROMPI")
        self.stop_button.setObjectName("secondaryButton")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop_process)

        self.open_button = QPushButton("APRI RISULTATO")
        self.open_button.setObjectName("secondaryButton")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self._open_result)

        buttons = QHBoxLayout()
        buttons.addWidget(self.start_button, 1)
        buttons.addWidget(self.stop_button)
        buttons.addWidget(self.open_button)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addWidget(self.face_selector)
        root.addWidget(self.video_selector)
        root.addLayout(buttons)
        root.addWidget(self.progress)
        root.addWidget(self.status)
        root.addWidget(self.log, 1)

    def _resolve_installation(self) -> FaceFusionInstallation | None:
        configured = load_facefusion_config(self.config_path)
        if configured is not None:
            return configured

        detected = find_best_facefusion()
        if detected is not None:
            save_facefusion_config(detected, self.config_path)
        return detected

    def _start_face_swap(self) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return

        if self.face_selector.selected_path is None:
            QMessageBox.warning(self, "Immagine mancante", "Seleziona il volto.")
            return
        if self.video_selector.selected_path is None:
            QMessageBox.warning(self, "Video mancante", "Seleziona il video.")
            return

        installation = self._resolve_installation()
        if installation is None:
            QMessageBox.warning(
                self,
                "FaceFusion non trovato",
                "FaceFusion non è stato rilevato. Apri Impostazioni e "
                "seleziona C:\\FaceFusion_Automatico\\facefusion.",
            )
            return

        try:
            job = create_face_swap_job(
                face_path=self.face_selector.selected_path,
                video_path=self.video_selector.selected_path,
                jobs_root=self.jobs_root,
            )
            plan = create_run_plan(
                installation,
                self.face_selector.selected_path,
                self.video_selector.selected_path,
                job.output_directory,
            )
        except (FaceSwapValidationError, FaceFusionRunError, OSError) as exc:
            QMessageBox.critical(self, "Preparazione non riuscita", str(exc))
            return

        self.current_job_directory = job.output_directory
        self.current_output_path = plan.output_path
        self.current_log_path = plan.log_path
        self.current_log_path.write_text("", encoding="utf-8")
        self.open_button.setEnabled(False)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.progress.setRange(0, 0)
        self.status.setText("FaceFusion in esecuzione...")
        self.log.clear()
        self._append_log(
            "Comando avviato:\n" + " ".join(plan.command) + "\n"
        )

        self.process.setWorkingDirectory(str(plan.working_directory))
        self.process.setProgram(plan.command[0])
        self.process.setArguments(list(plan.command[1:]))
        self.process.start()

    def _read_process_output(self) -> None:
        data = bytes(self.process.readAllStandardOutput())
        text = data.decode("utf-8", errors="replace")
        if text:
            self._append_log(text)

    def _append_log(self, text: str) -> None:
        self.log.moveCursor(self.log.textCursor().MoveOperation.End)
        self.log.insertPlainText(text)
        self.log.ensureCursorVisible()
        if self.current_log_path is not None:
            with self.current_log_path.open("a", encoding="utf-8") as handle:
                handle.write(text)

    def _stop_process(self) -> None:
        if self.process.state() == QProcess.ProcessState.NotRunning:
            return
        self.status.setText("Interruzione richiesta...")
        self._append_log("\nInterruzione richiesta dall'utente.\n")
        self.process.terminate()
        if not self.process.waitForFinished(3000):
            self.process.kill()

    def _process_finished(
        self,
        exit_code: int,
        exit_status: QProcess.ExitStatus,
    ) -> None:
        self.progress.setRange(0, 100)
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

        success = (
            exit_status == QProcess.ExitStatus.NormalExit
            and exit_code == 0
            and self.current_output_path is not None
            and self.current_output_path.exists()
        )

        if success:
            self.progress.setValue(100)
            self.status.setText(
                f"Face Swap completato:\n{self.current_output_path}"
            )
            self.open_button.setEnabled(True)
            self._append_log("\nElaborazione completata correttamente.\n")
            QMessageBox.information(
                self,
                "Face Swap completato",
                f"Video creato:\n{self.current_output_path}",
            )
        else:
            self.progress.setValue(0)
            self.status.setText(
                f"FaceFusion terminato con codice {exit_code}. "
                "Consulta il log."
            )
            self._append_log(
                f"\nProcesso terminato con codice {exit_code}.\n"
            )

    def _process_error(self, error) -> None:
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        message = self.process.errorString()
        self.status.setText(f"Errore di avvio: {message}")
        self._append_log(f"\nErrore QProcess: {message}\n")

    def _open_result(self) -> None:
        if self.current_output_path is None:
            return
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self.current_output_path.resolve()))
        )


class FaceFusionSettingsPage(QWidget):
    def __init__(self, config_path: Path, parent=None) -> None:
        super().__init__(parent)
        self.config_path = Path(config_path)
        self.installation: FaceFusionInstallation | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(18)

        title = QLabel("Impostazioni FaceFusion")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "La ricerca include automaticamente "
            "C:\\FaceFusion_Automatico\\facefusion."
        )
        subtitle.setObjectName("pageSubtitle")

        panel = QFrame()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)

        self.status = QLabel("Configurazione non verificata")
        self.status.setObjectName("statusText")
        self.status.setWordWrap(True)

        detect = QPushButton("RILEVA E VERIFICA")
        detect.setObjectName("primaryButton")
        detect.clicked.connect(self._detect)

        choose = QPushButton("SCEGLI CARTELLA")
        choose.setObjectName("secondaryButton")
        choose.clicked.connect(self._choose)

        save = QPushButton("SALVA")
        save.setObjectName("secondaryButton")
        save.clicked.connect(self._save)

        row = QHBoxLayout()
        row.addWidget(detect)
        row.addWidget(choose)
        row.addWidget(save)

        panel_layout.addWidget(self.status)
        panel_layout.addLayout(row)

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addWidget(panel)
        root.addStretch()

        existing = load_facefusion_config(self.config_path)
        if existing is not None:
            self._show(existing, "Configurazione caricata")

    def _detect(self) -> None:
        self.status.setText("Ricerca e verifica in corso...")
        installation = find_best_facefusion()
        if installation is None:
            self.status.setText("FaceFusion non trovato.")
            return
        ok, output = verify_facefusion_cli(installation)
        prefix = "FaceFusion verificato" if ok else "FaceFusion trovato; verifica CLI non riuscita"
        self._show(installation, prefix)
        if output:
            self.status.setText(self.status.text() + "\n\n" + output[-1200:])

    def _choose(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleziona FaceFusion",
            "C:\\FaceFusion_Automatico\\facefusion",
        )
        if not folder:
            return
        installation = inspect_facefusion_root(Path(folder))
        if installation is None:
            QMessageBox.warning(
                self, "Cartella non valida", "facefusion.py non trovato."
            )
            return
        self._show(installation, "FaceFusion selezionato")

    def _show(self, installation, prefix: str) -> None:
        self.installation = installation
        self.status.setText(
            f"{prefix}\n"
            f"Cartella: {installation.root}\n"
            f"Launcher: {installation.launcher}\n"
            f"Python: {installation.python_executable or 'python dal PATH'}\n"
            f"Backend: {installation.backend}\n"
            f"Punteggio: {installation.score}"
        )

    def _save(self) -> None:
        if self.installation is None:
            QMessageBox.warning(
                self, "Nessuna configurazione", "Rileva prima FaceFusion."
            )
            return
        save_facefusion_config(self.installation, self.config_path)
        QMessageBox.information(
            self, "Salvato", "Configurazione FaceFusion salvata."
        )


class PlaceholderPage(QWidget):
    def __init__(self, title: str, description: str, parent=None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")
        description_label = QLabel(description)
        description_label.setObjectName("pageSubtitle")
        root.addWidget(title_label)
        root.addWidget(description_label)
        root.addStretch()


class MainWindow(QMainWindow):
    NAVIGATION = (
        ("Dashboard", "Panoramica"),
        ("Face Swap", "Esecuzione completa"),
        ("Upscaling", "In preparazione"),
        ("Traduzione", "In preparazione"),
        ("Impostazioni", "FaceFusion"),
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
        self.resize(1280, 820)

        shell = QWidget()
        shell.setObjectName("appShell")
        self.setCentralWidget(shell)
        layout = QHBoxLayout(shell)
        layout.setContentsMargins(0, 0, 0, 0)

        self.pages = QStackedWidget()
        self.pages.addWidget(DashboardPage())
        self.pages.addWidget(
            FaceSwapPage(
                self.jobs_root,
                self.facefusion_config_path,
            )
        )
        self.pages.addWidget(
            PlaceholderPage("Upscaling", "Modulo successivo.")
        )
        self.pages.addWidget(
            PlaceholderPage("Traduzione", "Modulo successivo.")
        )
        self.pages.addWidget(
            FaceFusionSettingsPage(self.facefusion_config_path)
        )

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(18, 22, 18, 20)

        brand = QLabel("ANDREA\nAI STUDIO")
        brand.setObjectName("brand")
        edition = QLabel("ULTIMATE EDITION")
        edition.setObjectName("edition")

        self.navigation = QListWidget()
        self.navigation.setObjectName("navigation")
        for title, tooltip in self.NAVIGATION:
            item = QListWidgetItem(title)
            item.setToolTip(tooltip)
            self.navigation.addItem(item)
        self.navigation.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )

        version = QLabel("Versione 1.0.0-beta")
        version.setObjectName("versionLabel")

        side_layout.addWidget(brand)
        side_layout.addWidget(edition)
        side_layout.addWidget(self.navigation, 1)
        side_layout.addWidget(version)

        layout.addWidget(sidebar)
        layout.addWidget(self.pages, 1)

        self.navigation.setCurrentRow(0)
        self._load_stylesheet()

    def _resolve_jobs_root(self) -> Path:
        for attribute in ("data_dir", "projects_dir", "workspace_dir"):
            value = getattr(self.paths, attribute, None)
            if value:
                return Path(value) / "face_swap_jobs"
        return Path.home() / "AndreaAIStudio" / "face_swap_jobs"

    def _load_stylesheet(self) -> None:
        qss_path = (
            Path(__file__).resolve().parent.parent
            / "resources"
            / "dark.qss"
        )
        if qss_path.exists():
            self.setStyleSheet(qss_path.read_text(encoding="utf-8"))
