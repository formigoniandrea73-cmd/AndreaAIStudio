from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog,QFrame,QHBoxLayout,QLabel,QMainWindow,QMessageBox,QProgressBar,QPushButton,QVBoxLayout,QWidget
from andrea_ai_studio.core.settings import get_app_paths

class FileSelector(QFrame):
    def __init__(self,title,file_filter,parent=None):
        super().__init__(parent); self._title=title; self._file_filter=file_filter; self.selected_path=None
        self.setObjectName("fileSelector"); layout=QHBoxLayout(self)
        self.label=QLabel(f"{title}: nessun file selezionato"); self.label.setWordWrap(True)
        button=QPushButton(f"Scegli {title.lower()}"); button.clicked.connect(self._choose_file)
        layout.addWidget(self.label,1); layout.addWidget(button)
    def _choose_file(self):
        filename,_=QFileDialog.getOpenFileName(self,f"Seleziona {self._title.lower()}","",self._file_filter)
        if filename:
            self.selected_path=Path(filename); self.label.setText(f"{self._title}: {self.selected_path.name}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.paths=get_app_paths(); self.setWindowTitle("Andrea AI Studio Ultimate Edition"); self.setMinimumSize(960,640); self.resize(1180,760)
        container=QWidget(); self.setCentralWidget(container); root=QVBoxLayout(container); root.setContentsMargins(54,42,54,42); root.setSpacing(24)
        title=QLabel("Andrea AI Studio"); title.setObjectName("title"); title.setAlignment(Qt.AlignCenter)
        subtitle=QLabel("Ultimate Edition"); subtitle.setObjectName("subtitle"); subtitle.setAlignment(Qt.AlignCenter)
        self.face_selector=FileSelector("Volto","Immagini (*.jpg *.jpeg *.png *.webp *.bmp)")
        self.video_selector=FileSelector("Video","Video (*.mp4 *.mkv *.mov *.avi *.webm)")
        self.start_button=QPushButton("AVVIA"); self.start_button.setObjectName("startButton"); self.start_button.setMinimumHeight(64); self.start_button.clicked.connect(self._start)
        self.progress=QProgressBar(); self.progress.setRange(0,100); self.progress.setValue(0)
        self.status=QLabel("Pronto"); self.status.setObjectName("status"); self.status.setAlignment(Qt.AlignCenter)
        for w in (title,subtitle): root.addWidget(w)
        root.addStretch(1); root.addWidget(self.face_selector); root.addWidget(self.video_selector); root.addWidget(self.start_button); root.addWidget(self.progress); root.addWidget(self.status); root.addStretch(1)
        qss=Path(__file__).resolve().parent.parent/"resources"/"dark.qss"
        if qss.exists(): self.setStyleSheet(qss.read_text(encoding="utf-8"))
    def _start(self):
        missing=[]
        if self.face_selector.selected_path is None: missing.append("volto")
        if self.video_selector.selected_path is None: missing.append("video")
        if missing:
            QMessageBox.warning(self,"File mancanti","Seleziona prima: "+" e ".join(missing)+"."); return
        self.status.setText("Foundation pronta: il motore video verrà collegato nel prossimo modulo."); self.progress.setValue(10)
