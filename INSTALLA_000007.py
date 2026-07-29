from __future__ import annotations

from pathlib import Path
import shutil


project = Path.cwd()
package_root = Path(__file__).resolve().parent
payload = package_root / "_payload"

required = [
    project / "src" / "andrea_ai_studio" / "core",
    project / "src" / "andrea_ai_studio" / "ui",
    project / "tests",
]
if not all(path.exists() for path in required):
    raise RuntimeError(
        "Esegui l'aggiornamento dalla cartella principale "
        "C:\\Progetti\\AndreaAIStudio."
    )

backup = project / "backups" / "000007"
backup.mkdir(parents=True, exist_ok=True)

targets = [
    project / "src" / "andrea_ai_studio" / "ui" / "main_window.py",
    project / "src" / "andrea_ai_studio" / "core" / "facefusion_runner.py",
    project / "tests" / "test_facefusion_runner.py",
]

for target in targets:
    if target.exists():
        shutil.copy2(target, backup / target.name)

for relative in [
    Path("src/andrea_ai_studio/core/facefusion_runner.py"),
    Path("src/andrea_ai_studio/ui/main_window.py"),
    Path("tests/test_facefusion_runner.py"),
]:
    source = payload / relative
    destination = project / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)

init_file = project / "src" / "andrea_ai_studio" / "__init__.py"
if init_file.exists():
    text = init_file.read_text(encoding="utf-8")
    import re
    text = re.sub(
        r'__version__\s*=\s*"[^"]+"',
        '__version__ = "1.0.0-beta"',
        text,
    )
    init_file.write_text(text, encoding="utf-8", newline="\n")

print("Andrea AI Studio Complete Integration 000007 installata.")
print(f"Backup: {backup}")
