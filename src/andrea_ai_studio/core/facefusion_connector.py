from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import shutil
import subprocess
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
            str(self.python_executable) if self.python_executable else None
        )
        return data


def discover_facefusion(
    extra_roots: Iterable[Path] | None = None,
) -> list[FaceFusionInstallation]:
    candidates: list[tuple[Path, str]] = []

    if extra_roots:
        candidates.extend((Path(root), "percorso aggiuntivo") for root in extra_roots)

    candidates.extend(_environment_variable_candidates())
    candidates.extend(_conda_candidates())
    candidates.extend(_virtual_environment_candidates())
    candidates.extend(_default_candidate_roots())
    candidates.extend(_limited_user_folder_search())

    installations: list[FaceFusionInstallation] = []
    seen: set[Path] = set()

    for root, source in candidates:
        try:
            resolved = Path(root).expanduser().resolve()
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
    if not root.is_dir():
        return None

    launcher = _find_launcher(root)
    if launcher is None:
        return None

    python_executable, detected_env, python_source = _resolve_python(
        root=root,
        python_hint=python_hint,
        conda_environment=conda_environment,
    )
    dependencies_ok, dependency_details = verify_python_dependencies(python_executable)
    backend = detect_backend(python_executable) if dependencies_ok else "cpu"

    score = 50
    if launcher.name.lower() == "facefusion.py":
        score += 20
    if (root / "install.py").is_file():
        score += 5
    if python_executable is not None:
        score += 20
    if detected_env and "facefusion" in detected_env.lower().replace("-", "").replace("_", ""):
        score += 10
    if backend in {"openvino", "directml", "cuda"}:
        score += 10
    elif backend == "default":
        score += 5
    if dependencies_ok:
        score += 15

    is_valid = bool(python_executable and dependencies_ok)
    details = [
        "launcher trovato",
        (
            f"Python trovato tramite {python_source}"
            if python_executable
            else "Python FaceFusion non trovato"
        ),
        dependency_details,
        f"backend suggerito: {backend}",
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
        is_valid=is_valid,
        details=" · ".join(details),
    )


def verify_python_dependencies(
    python_executable: Path | None,
) -> tuple[bool, str]:
    if python_executable is None or not python_executable.is_file():
        return False, "dipendenze non verificabili: Python assente"

    script = (
        "import importlib.util; "
        "mods=['tqdm','numpy','cv2','onnxruntime']; "
        "missing=[m for m in mods if importlib.util.find_spec(m) is None]; "
        "print(','.join(missing)); "
        "raise SystemExit(1 if missing else 0)"
    )
    try:
        completed = subprocess.run(
            [str(python_executable), "-c", script],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"verifica dipendenze fallita: {exc}"

    if completed.returncode == 0:
        return True, "dipendenze essenziali presenti"
    missing = completed.stdout.strip() or completed.stderr.strip() or "moduli non identificati"
    return False, f"dipendenze mancanti: {missing}"


def detect_backend(python_executable: Path | None = None) -> str:
    if python_executable is None or not python_executable.is_file():
        return "cpu"

    script = (
        "import onnxruntime as ort; "
        "print('|'.join(ort.get_available_providers()))"
    )
    try:
        completed = subprocess.run(
            [str(python_executable), "-c", script],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except (OSError, subprocess.SubprocessError):
        return "cpu"

    providers = (completed.stdout or "").lower()
    if "openvinoexecutionprovider" in providers:
        return "openvino"
    if "dmlexecutionprovider" in providers:
        return "directml"
    if "cudaexecutionprovider" in providers:
        return "cuda"
    if "cpuexecutionprovider" in providers:
        return "default"
    return "cpu"


def save_facefusion_config(
    installation: FaceFusionInstallation,
    config_path: Path,
) -> Path:
    if not installation.is_valid or installation.python_executable is None:
        raise FaceFusionConnectorError(
            "FaceFusion è stato trovato, ma il suo ambiente Python non è valido."
        )
    config_path = Path(config_path).expanduser().resolve()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(installation.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return config_path


def load_facefusion_config(config_path: Path) -> FaceFusionInstallation | None:
    config_path = Path(config_path).expanduser().resolve()
    if not config_path.is_file():
        return None
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        root = Path(data["root"])
        python_hint = Path(data["python_executable"]) if data.get("python_executable") else None
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return None

    installation = inspect_facefusion_root(
        root,
        source=str(data.get("source", "configurazione salvata")),
        python_hint=python_hint,
        conda_environment=data.get("conda_environment"),
    )
    return installation if installation and installation.is_valid else None


def _resolve_python(
    root: Path,
    python_hint: Path | None,
    conda_environment: str | None,
) -> tuple[Path | None, str | None, str]:
    candidates: list[tuple[Path, str | None, str]] = []
    if python_hint:
        candidates.append((Path(python_hint), conda_environment, "configurazione salvata"))

    for relative in (
        "venv/Scripts/python.exe",
        ".venv/Scripts/python.exe",
        "env/Scripts/python.exe",
        "venv/bin/python",
        ".venv/bin/python",
    ):
        candidates.append((root / relative, None, "ambiente locale"))

    for conda_root in _conda_roots():
        envs_root = conda_root / "envs"
        preferred = [conda_environment] if conda_environment else []
        preferred.extend(["facefusion", "face-fusion", "face_fusion"])
        for env_name in preferred:
            if env_name:
                candidates.append(
                    (envs_root / env_name / "python.exe", env_name, "ambiente Conda dedicato")
                )
        if envs_root.is_dir():
            try:
                for env_dir in envs_root.iterdir():
                    normalized = env_dir.name.lower().replace("-", "").replace("_", "")
                    if env_dir.is_dir() and "facefusion" in normalized:
                        candidates.append(
                            (env_dir / "python.exe", env_dir.name, "ricerca ambienti Conda")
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
        if resolved.is_file():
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
    conda = shutil.which("conda")
    if conda:
        roots.insert(0, Path(conda).resolve().parent.parent)
    return roots


def _environment_variable_candidates() -> list[tuple[Path, str]]:
    results: list[tuple[Path, str]] = []
    for variable in ("FACEFUSION_HOME", "FACEFUSION_PATH", "FACEFUSION_ROOT"):
        value = os.environ.get(variable)
        if value:
            results.append((Path(value), f"variabile d'ambiente {variable}"))
    return results


def _conda_candidates() -> list[tuple[Path, str]]:
    """FaceFusion roots located next to known Conda installations."""
    results: list[tuple[Path, str]] = []
    for conda_root in _conda_roots():
        for candidate in (conda_root / "facefusion", conda_root.parent / "facefusion"):
            results.append((candidate, "percorso associato a Conda"))
    return results


def _virtual_environment_candidates() -> list[tuple[Path, str]]:
    """Candidate roots inferred from the currently active virtual environment."""
    results: list[tuple[Path, str]] = []
    for variable in ("VIRTUAL_ENV", "CONDA_PREFIX"):
        value = os.environ.get(variable)
        if value:
            prefix = Path(value)
            results.extend(
                [
                    (prefix / "facefusion", f"{variable} attivo"),
                    (prefix.parent / "facefusion", f"{variable} attivo"),
                ]
            )
    return results


def _default_candidate_roots() -> list[tuple[Path, str]]:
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
    return [(root, "percorso noto") for root in roots]


def _limited_user_folder_search() -> list[tuple[Path, str]]:
    results: list[tuple[Path, str]] = []
    home = Path.home()
    for parent in (Path("C:/"), home, home / "Downloads", home / "Desktop"):
        if not parent.is_dir():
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
                    (nested if nested.is_dir() else child, "ricerca limitata cartelle utente")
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
        if candidate.is_file():
            return candidate.resolve()
    return None
