from __future__ import annotations

from pathlib import Path
import shutil


project = Path.cwd()
target = project / "src" / "andrea_ai_studio" / "core" / "facefusion_connector.py"

if not target.exists():
    raise RuntimeError(
        "facefusion_connector.py non trovato. "
        "Esegui l'aggiornamento da C:\\Progetti\\AndreaAIStudio."
    )

backup = project / "backups" / "000007_2"
backup.mkdir(parents=True, exist_ok=True)
shutil.copy2(target, backup / target.name)

text = target.read_text(encoding="utf-8")

old_discovery = '''    candidates: list[tuple[Path, str]] = []

    if extra_roots:
        candidates.extend((Path(root), "percorso aggiuntivo") for root in extra_roots)

    candidates.extend(_facefusion_root_candidates())
'''

new_discovery = '''    candidates: list[tuple[Path, str]] = []

    if extra_roots:
        candidates.extend((Path(root), "percorso aggiuntivo") for root in extra_roots)

    # Compatibilità con Smart Detection 000006/000007.
    candidates.extend(_environment_variable_candidates())
    candidates.extend(_known_path_candidates())
'''

if old_discovery not in text:
    raise RuntimeError(
        "Struttura del connettore non riconosciuta. "
        "Il file potrebbe essere già stato modificato."
    )

text = text.replace(old_discovery, new_discovery, 1)

marker = "def _facefusion_root_candidates() -> list[tuple[Path, str]]:\n"

compatibility = '''
def _environment_variable_candidates() -> list[tuple[Path, str]]:
    """Percorsi FaceFusion dichiarati esplicitamente nell'ambiente."""
    results: list[tuple[Path, str]] = []

    for variable in (
        "FACEFUSION_HOME",
        "FACEFUSION_PATH",
        "FACEFUSION_ROOT",
    ):
        value = os.environ.get(variable)
        if value:
            results.append(
                (Path(value), f"variabile d'ambiente {variable}")
            )

    return results


def _known_path_candidates() -> list[tuple[Path, str]]:
    """Percorsi standard e cartelle individuate automaticamente."""
    return _facefusion_root_candidates(include_environment=False)


'''

if marker not in text:
    raise RuntimeError("Punto di inserimento delle funzioni compatibili non trovato.")

text = text.replace(marker, compatibility + marker, 1)

old_signature = "def _facefusion_root_candidates() -> list[tuple[Path, str]]:\n"
new_signature = '''def _facefusion_root_candidates(
    include_environment: bool = True,
) -> list[tuple[Path, str]]:
'''
text = text.replace(old_signature, new_signature, 1)

old_environment_block = '''    value = os.environ.get("FACEFUSION_HOME")
    if value:
        roots.insert(0, Path(value))

    results = [(root, "percorso noto") for root in roots]
'''

new_environment_block = '''    results = [(root, "percorso noto") for root in roots]

    if include_environment:
        results = _environment_variable_candidates() + results
'''

if old_environment_block not in text:
    raise RuntimeError("Blocco variabile FACEFUSION_HOME non trovato.")

text = text.replace(old_environment_block, new_environment_block, 1)

target.write_text(text, encoding="utf-8", newline="\n")

print("Compatibilità Smart Detection 000007.2 applicata.")
print("Il rilevamento Conda resta attivo.")
print(f"Backup: {backup}")
