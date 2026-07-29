from __future__ import annotations

from pathlib import Path
import shutil


project = Path.cwd()
target = project / "src" / "andrea_ai_studio" / "core" / "facefusion_connector.py"

if not target.exists():
    raise RuntimeError(
        "facefusion_connector.py non trovato. "
        "Esegui questo aggiornamento da C:\\Progetti\\AndreaAIStudio."
    )

backup = project / "backups" / "000008_1"
backup.mkdir(parents=True, exist_ok=True)
shutil.copy2(target, backup / target.name)

text = target.read_text(encoding="utf-8")

old_block = '''    if python_executable is not None:
        score += 20
    if detected_env and "facefusion" in detected_env.lower():
        score += 10
    if backend in {"openvino", "directml", "cuda"}:
'''

new_block = '''    if python_executable is not None:
        score += 20

    # La posizione dell'interprete determina la qualità del collegamento.
    # Un ambiente contenuto nella stessa cartella FaceFusion è più specifico
    # di un ambiente Conda condiviso e deve quindi avere la precedenza.
    python_source_bonus = {
        "ambiente locale": 30,
        "configurazione salvata": 25,
        "ambiente Conda dedicato": 15,
        "ricerca ambienti Conda": 10,
    }
    score += python_source_bonus.get(python_source, 0)

    if backend in {"openvino", "directml", "cuda"}:
'''

if old_block not in text:
    raise RuntimeError(
        "Blocco di punteggio non riconosciuto. "
        "Verifica che FaceFusion Stable 000008 sia già installato."
    )

text = text.replace(old_block, new_block, 1)
target.write_text(text, encoding="utf-8", newline="\n")

print("FaceFusion Ranking 000008.1 applicato.")
print("Priorità: ambiente locale > configurazione salvata > Conda dedicato.")
print("Il Python Conda del tuo FaceFusion resta supportato.")
print(f"Backup: {backup}")
