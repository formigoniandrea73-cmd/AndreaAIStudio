from __future__ import annotations

from pathlib import Path
import shutil


project = Path.cwd()

connector_target = (
    project
    / "src"
    / "andrea_ai_studio"
    / "core"
    / "facefusion_connector.py"
)
test_target = project / "tests" / "test_facefusion_smart_detection.py"
window_target = (
    project
    / "src"
    / "andrea_ai_studio"
    / "ui"
    / "main_window.py"
)
init_target = project / "src" / "andrea_ai_studio" / "__init__.py"

if not connector_target.exists() or not window_target.exists():
    raise RuntimeError(
        "File del progetto non trovati. Esegui questo aggiornamento da "
        "C:\\Progetti\\AndreaAIStudio."
    )

backup_dir = project / "backups" / "000006_1"
backup_dir.mkdir(parents=True, exist_ok=True)

for target in (window_target, init_target):
    if target.exists():
        shutil.copy2(target, backup_dir / target.name)

text = window_target.read_text(encoding="utf-8")

old_detect = """    def _auto_detect(self) -> None:
        installations = discover_facefusion()

        if not installations:
            self.installation = None
            self.save_button.setEnabled(False)
            self.status.setText(
                "FaceFusion non è stato trovato automaticamente. "
                "Usa il pulsante per scegliere la cartella."
            )
            return

        self._set_installation(
            installations[0],
            "FaceFusion rilevato automaticamente",
        )
"""

new_detect = """    def _auto_detect(self) -> None:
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
"""

if new_detect not in text:
    if old_detect not in text:
        raise RuntimeError(
            "La funzione _auto_detect non è nel formato previsto. "
            "Il file non è stato modificato."
        )
    text = text.replace(old_detect, new_detect)

text = text.replace(
    'version = QLabel("Versione 0.4.0-alpha")',
    'version = QLabel("Versione 0.5.0-alpha")',
)

window_target.write_text(text, encoding="utf-8", newline="\n")

if init_target.exists():
    init_text = init_target.read_text(encoding="utf-8")
    init_text = init_text.replace(
        '__version__ = "0.4.0"',
        '__version__ = "0.5.0"',
    )
    init_target.write_text(init_text, encoding="utf-8", newline="\n")

print("Correzione 000006.1 applicata.")
print(f"Backup: {backup_dir}")
print(f"Connettore già presente: {connector_target}")
print(f"Test già presente: {test_target.exists()}")
