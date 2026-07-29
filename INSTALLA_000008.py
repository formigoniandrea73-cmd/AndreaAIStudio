from __future__ import annotations

from pathlib import Path
import shutil


project = Path.cwd()
payload = Path(__file__).resolve().parent / "_payload"

required = [
    project / "src" / "andrea_ai_studio" / "core",
    project / "tests",
    project / ".venv" / "Scripts" / "python.exe",
]
if not all(path.exists() for path in required):
    raise RuntimeError(
        "Esegui questo aggiornamento da C:\\Progetti\\AndreaAIStudio."
    )

backup = project / "backups" / "000008"
backup.mkdir(parents=True, exist_ok=True)

files = [
    "src/andrea_ai_studio/core/facefusion_connector.py",
    "src/andrea_ai_studio/core/facefusion_runner.py",
    "tests/test_facefusion_connector.py",
    "tests/test_facefusion_smart_detection.py",
    "tests/test_facefusion_conda_binding.py",
    "tests/test_facefusion_runner.py",
]

for relative in files:
    target = project / relative
    source = payload / relative

    if target.exists():
        backup_target = backup / relative
        backup_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, backup_target)

    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

for config in (
    project / "facefusion_config.json",
    Path.home() / "AndreaAIStudio" / "facefusion_config.json",
):
    if config.exists():
        backup_config = backup / "config" / config.name
        backup_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(config, backup_config)
        config.unlink()

print("Andrea AI Studio FaceFusion Stable 000008 applicato.")
print("Connettore, runner e test sono ora allineati.")
print("La vecchia configurazione FaceFusion è stata rimossa.")
print(f"Backup: {backup}")
