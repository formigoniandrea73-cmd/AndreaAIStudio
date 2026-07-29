from __future__ import annotations

from pathlib import Path
import shutil


project = Path.cwd()
target = project / "tests" / "test_facefusion_smart_detection.py"
source = Path(__file__).resolve().parent / "_payload" / "tests" / target.name

if not target.exists():
    raise RuntimeError(
        "Test FaceFusion non trovato. "
        "Esegui questo aggiornamento da C:\\Progetti\\AndreaAIStudio."
    )

backup = project / "backups" / "000008_2"
backup.mkdir(parents=True, exist_ok=True)
shutil.copy2(target, backup / target.name)
shutil.copy2(source, target)

print("FaceFusion Test Fix 000008.2 applicato.")
print("Il test Smart Detection è ora isolato dagli ambienti Conda reali.")
print(f"Backup: {backup}")
