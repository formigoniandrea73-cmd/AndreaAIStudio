from __future__ import annotations

from pathlib import Path
import shutil


project = Path.cwd()
payload = Path(__file__).resolve().parent / "_payload"

connector_target = (
    project
    / "src"
    / "andrea_ai_studio"
    / "core"
    / "facefusion_connector.py"
)
test_target = project / "tests" / "test_facefusion_conda_binding.py"

if not connector_target.parent.exists() or not (project / "tests").exists():
    raise RuntimeError(
        "Esegui questo aggiornamento da C:\\Progetti\\AndreaAIStudio."
    )

backup = project / "backups" / "000007_1"
backup.mkdir(parents=True, exist_ok=True)

if connector_target.exists():
    shutil.copy2(connector_target, backup / connector_target.name)

shutil.copy2(
    payload
    / "src"
    / "andrea_ai_studio"
    / "core"
    / "facefusion_connector.py",
    connector_target,
)
shutil.copy2(
    payload / "tests" / "test_facefusion_conda_binding.py",
    test_target,
)

config_candidates = [
    Path.home() / "AndreaAIStudio" / "facefusion_config.json",
    project / "facefusion_config.json",
]
for config in config_candidates:
    if config.exists():
        shutil.copy2(config, backup / config.name)
        config.unlink()

print("Conda Binding 000007.1 applicato.")
print("La configurazione precedente è stata rimossa per forzare una nuova rilevazione.")
print(f"Backup: {backup}")
