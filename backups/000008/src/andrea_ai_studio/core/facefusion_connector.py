from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from typing import Iterable


class FaceFusionConnectorError(RuntimeError):
    """Raised when FaceFusion cannot be configured or validated."""


@dataclass(frozen=True)
class FaceFusionInstallation:
    root: Path
    launcher: Path
    python_executable: Path | None
    conda_environment: str | None
    backend: str
    source: str
    score: int
    is_valid: bool
    details: str

    def to_dict(self) -> dict[str, str | bool | int | None]:
        data = asdict(self)
        data["root"] = str(self.root)
        data["launcher"] = str(self.launcher)
        data["python_executable"] = (
            str(self.python_executable)
            if self.python_executable is not None
            else None
        )
        return data


def discover_facefusion(
    extra_roots: Iterable[Path] | None = None,
) -> list[FaceFusionInstallation]:
    candidates: list[tuple[Path, str]] = []

    if extra_roots:
        candidates.extend((Path(root), "percorso aggiuntivo") for root in extra_roots)

    # Compatibilità con Smart Detection 000006/000007.
    candidates.extend(_environment_variable_candidates())
    candidates.extend(_known_path_candidates())

    installations: list[FaceFusionInstallation] = []
    seen: set[Path] = set()

    for root, source in candidates:
        try:
            resolved = root.expanduser().resolve()
        except OSError:
            continue

        if resolved in seen:
            continue
        seen.add(resolved)

        installation = inspect_facefusion_root(resolved, source=source)
        if installation is not None:
            installations.append(installation)

    installations.sort(
        key=lambda item: (
            item.is_valid,
            item.score,
            item.python_executable is not None,
            item.backend != "cpu",
        ),
        reverse=True,
    )
    return installations


def inspect_facefusion_root(
    root: Path,
    source: str = "selezione manuale",
    python_hint: Path | None = None,
    conda_environment: str | None = None,
) -> FaceFusionInstallation | None:
    root = Path(root).expanduser().resolve()

    if not root.exists() or not root.is_dir():
        return None

    launcher = _find_launcher(root)
    if launcher is None:
        return None

    python_executable, detected_env, python_source = _resolve_python(
        root=root,
        python_hint=python_hint,
        conda_environment=conda_environment,
    )

    backend = detect_backend(python_executable)
    dependencies_ok, dependency_details = verify_python_dependencies(
        python_executable
    )

    score = 50
    if launcher.name.lower() == "facefusion.py":
        score += 20
    if python_executable is not None:
        score += 20
    if detected_env and "facefusion" in detected_env.lower():
        score += 10
    if backend in {"openvino", "directml", "cuda"}:
        score += 10
    elif backend == "default":
        score += 5
    if dependencies_ok:
        score += 15
    if (root / "install.py").exists():
        score += 5

    valid = python_executable is not None and dependencies_ok

    details = [
        "launcher trovato",
        (
            f"Python trovato tramite {python_source}"
            if python_executable is not None
            else "Python FaceFusion non trovato"
        ),
        f"backend suggerito: {backend}",
        dependency_details,
        f"origine installazione: {source}",
    ]

    if detected_env:
        details.append(f"ambiente Conda: {detected_env}")

    return FaceFusionInstallation(
        root=root,
        launcher=launcher,
        python_executable=python_executable,
        conda_environment=detected_env,
        backend=backend,
        source=source,
        score=score,
        is_valid=valid,
        details=" · ".join(details),
    )


def verify_python_dependencies(
    python_executable: Path | None,
) -> tuple[bool, str]:
    if python_executable is None or not python_executable.is_file():
        return False, "dipendenze non verificabili: Python assente"

    command = [
        str(python_executable),
        "-c",
        (
            "import importlib.util; "
            "mods=['tqdm','numpy','cv2']; "
            "missing=[m for m in mods if importlib.util.find_spec(m) is None]; "
            "print(','.join(missing)); "
            "raise SystemExit(1 if missing else 0)"
        ),
    ]

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            creationflags=(
                subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            ),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"verifica dipendenze fallita: {exc}"

    if completed.returncode == 0:
        return True, "dipendenze essenziali presenti"

    missing = completed.stdout.strip() or "moduli non identificati"
    return False, f"dipendenze mancanti: {missing}"


def detect_backend(python_executable: Path | None = None) -> str:
    if python_executable is None or not python_executable.is_file():
        return "cpu"

    checks = (
        ("openvino", "openvino"),
        ("directml", "onnxruntime_directml"),
        ("cuda", "onnxruntime_gpu"),
        ("default", "onnxruntime"),
    )

    for backend, module_name in checks:
        command = [
            str(python_executable),
            "-c",
            (
                "import importlib.util; "
                f"raise SystemExit(0 if importlib.util.find_spec('{module_name}') "
                "else 1)"
            ),
        ]
        try:
            result = subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=8,
                check=False,
                creationflags=(
                    subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                ),
            )
        except (OSError, subprocess.SubprocessError):
            continue

        if result.returncode == 0:
            return backend

    return "cpu"


def save_facefusion_config(
    installation: FaceFusionInstallation,
    config_path: Path,
) -> Path:
    if not installation.is_valid:
        raise FaceFusionConnectorError(
            "FaceFusion è stato trovato, ma il suo ambiente Python "
            "non è completo o non è stato riconosciuto."
        )

    config_path = Path(config_path).expanduser().resolve()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(installation.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return config_path


def load_facefusion_config(
    config_path: Path,
) -> FaceFusionInstallation | None:
    config_path = Path(config_path).expanduser().resolve()

    if not config_path.exists():
        return None

    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        root = Path(data["root"])
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return None

    installation = inspect_facefusion_root(
        root,
        source=str(data.get("source", "configurazione salvata")),
        python_hint=(
            Path(data["python_executable"])
            if data.get("python_executable")
            else None
        ),
        conda_environment=data.get("conda_environment"),
    )

    if installation is None or not installation.is_valid:
        return None

    return installation


def _resolve_python(
    root: Path,
    python_hint: Path | None,
    conda_environment: str | None,
) -> tuple[Path | None, str | None, str]:
    candidates: list[tuple[Path, str | None, str]] = []

    if python_hint is not None:
        candidates.append(
            (Path(python_hint), conda_environment, "configurazione salvata")
        )

    for relative in (
        Path("venv/Scripts/python.exe"),
        Path(".venv/Scripts/python.exe"),
        Path("env/Scripts/python.exe"),
        Path("venv/bin/python"),
        Path(".venv/bin/python"),
    ):
        candidates.append((root / relative, None, "ambiente locale"))

    for conda_root in _conda_roots():
        envs_root = conda_root / "envs"

        preferred_names = []
        if conda_environment:
            preferred_names.append(conda_environment)
        preferred_names.extend(("facefusion", "face-fusion", "face_fusion"))

        for env_name in preferred_names:
            candidates.append(
                (
                    envs_root / env_name / "python.exe",
                    env_name,
                    "ambiente Conda dedicato",
                )
            )

        if envs_root.exists():
            try:
                for env_dir in envs_root.iterdir():
                    if not env_dir.is_dir():
                        continue
                    if "facefusion" in env_dir.name.lower().replace("-", "").replace("_", ""):
                        candidates.append(
                            (
                                env_dir / "python.exe",
                                env_dir.name,
                                "ricerca ambienti Conda",
                            )
                        )
            except OSError:
                pass

    seen: set[Path] = set()
    for candidate, env_name, source in candidates:
        try:
            resolved = candidate.expanduser().resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if resolved.exists() and resolved.is_file():
            return resolved, env_name, source

    return None, None, "nessuna sorgente"


def _conda_roots() -> list[Path]:
    home = Path.home()
    roots = [
        home / "miniconda3",
        home / "anaconda3",
        Path("C:/ProgramData/miniconda3"),
        Path("C:/ProgramData/anaconda3"),
    ]

    conda_executable = shutil.which("conda")
    if conda_executable:
        conda_path = Path(conda_executable).resolve()
        roots.insert(0, conda_path.parent.parent)

    return roots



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


def _facefusion_root_candidates(
    include_environment: bool = True,
) -> list[tuple[Path, str]]:
    home = Path.home()
    roots = [
        Path("C:/FaceFusion_Automatico/facefusion"),
        Path("C:/FaceFusion"),
        Path("C:/facefusion"),
        Path("C:/Progetti/facefusion"),
        Path("C:/AI/facefusion"),
        home / "facefusion",
        home / "FaceFusion",
        home / "Downloads" / "facefusion",
        home / "Desktop" / "facefusion",
        Path.cwd() / "facefusion",
        Path.cwd().parent / "facefusion",
    ]

    results = [(root, "percorso noto") for root in roots]

    if include_environment:
        results = _environment_variable_candidates() + results

    for parent in (Path("C:/"), home, home / "Downloads", home / "Desktop"):
        if not parent.exists():
            continue
        try:
            for child in list(parent.iterdir())[:400]:
                if not child.is_dir():
                    continue
                normalized = child.name.lower().replace("-", "").replace("_", "")
                if "facefusion" not in normalized:
                    continue

                nested = child / "facefusion"
                results.append(
                    (
                        nested if nested.exists() else child,
                        "ricerca cartelle FaceFusion",
                    )
                )
        except OSError:
            continue

    return results


def _find_launcher(root: Path) -> Path | None:
    for candidate in (
        root / "facefusion.py",
        root / "run.py",
        root / "facefusion" / "__main__.py",
    ):
        if candidate.exists() and candidate.is_file():
            return candidate
    return None
