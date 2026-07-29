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
    """Find FaceFusion installations without scanning the entire disk."""

    candidates: list[tuple[Path, str, Path | None, str | None]] = []

    if extra_roots:
        for root in extra_roots:
            candidates.append((Path(root), "percorso aggiuntivo", None, None))

    candidates.extend(_environment_variable_candidates())
    candidates.extend(_conda_candidates())
    candidates.extend(_virtual_environment_candidates())
    candidates.extend(_default_candidate_roots())
    candidates.extend(_limited_user_folder_search())

    installations: list[FaceFusionInstallation] = []
    seen: set[tuple[Path, Path | None]] = set()

    for root, source, python_hint, conda_environment in candidates:
        try:
            resolved_root = root.expanduser().resolve()
            resolved_python = (
                python_hint.expanduser().resolve()
                if python_hint is not None
                else None
            )
        except OSError:
            continue

        key = (resolved_root, resolved_python)
        if key in seen:
            continue
        seen.add(key)

        installation = inspect_facefusion_root(
            resolved_root,
            source=source,
            python_hint=resolved_python,
            conda_environment=conda_environment,
        )
        if installation is not None:
            installations.append(installation)

    installations.sort(
        key=lambda item: (
            item.is_valid,
            item.score,
            item.backend != "cpu",
            item.python_executable is not None,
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

    python_executable = _find_python(root, python_hint)
    backend = detect_backend(python_executable)
    score = _score_installation(
        root=root,
        launcher=launcher,
        python_executable=python_executable,
        backend=backend,
        conda_environment=conda_environment,
    )

    details = [
        "launcher trovato",
        (
            "Python dedicato trovato"
            if python_executable is not None
            else "Python dedicato non trovato"
        ),
        f"backend suggerito: {backend}",
        f"origine: {source}",
    ]

    if conda_environment:
        details.append(f"ambiente Conda: {conda_environment}")

    return FaceFusionInstallation(
        root=root,
        launcher=launcher,
        python_executable=python_executable,
        conda_environment=conda_environment,
        backend=backend,
        source=source,
        score=score,
        is_valid=True,
        details=" · ".join(details),
    )


def detect_backend(python_executable: Path | None = None) -> str:
    executable = (
        str(python_executable)
        if python_executable is not None
        else sys.executable
    )

    checks = (
        ("openvino", "openvino"),
        ("directml", "onnxruntime_directml"),
        ("cuda", "onnxruntime_gpu"),
        ("default", "onnxruntime"),
    )

    for backend, module_name in checks:
        command = [
            executable,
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
                timeout=7,
                check=False,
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
            "L'installazione FaceFusion selezionata non è valida."
        )

    config_path = Path(config_path).expanduser().resolve()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(
            installation.to_dict(),
            ensure_ascii=False,
            indent=2,
        ),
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

    return inspect_facefusion_root(
        root,
        source=str(data.get("source", "configurazione salvata")),
        python_hint=(
            Path(data["python_executable"])
            if data.get("python_executable")
            else None
        ),
        conda_environment=data.get("conda_environment"),
    )


def _environment_variable_candidates(
) -> list[tuple[Path, str, Path | None, str | None]]:
    results: list[tuple[Path, str, Path | None, str | None]] = []

    for name in ("FACEFUSION_HOME", "FACEFUSION_PATH"):
        value = os.environ.get(name)
        if value:
            results.append(
                (Path(value), f"variabile {name}", None, None)
            )

    return results


def _conda_candidates(
) -> list[tuple[Path, str, Path | None, str | None]]:
    results: list[tuple[Path, str, Path | None, str | None]] = []
    conda = shutil.which("conda")

    if conda:
        try:
            completed = subprocess.run(
                [conda, "info", "--envs", "--json"],
                capture_output=True,
                text=True,
                timeout=12,
                check=False,
            )
            if completed.returncode == 0:
                payload = json.loads(completed.stdout)
                for env_value in payload.get("envs", []):
                    env_path = Path(env_value)
                    env_name = env_path.name
                    python_path = env_path / "python.exe"

                    for root in _roots_near_conda_environment(env_path):
                        results.append(
                            (
                                root,
                                "Conda rilevato automaticamente",
                                python_path,
                                env_name,
                            )
                        )
        except (
            OSError,
            subprocess.SubprocessError,
            json.JSONDecodeError,
        ):
            pass

    home = Path.home()
    common_envs = (
        home / "miniconda3" / "envs" / "facefusion",
        home / "anaconda3" / "envs" / "facefusion",
        Path("C:/ProgramData/miniconda3/envs/facefusion"),
        Path("C:/ProgramData/anaconda3/envs/facefusion"),
        Path("C:/Users") / home.name / "miniconda3" / "envs" / "facefusion",
    )

    for env_path in common_envs:
        python_path = env_path / "python.exe"
        for root in _roots_near_conda_environment(env_path):
            results.append(
                (
                    root,
                    "ambiente Conda facefusion",
                    python_path,
                    "facefusion",
                )
            )

    return results


def _roots_near_conda_environment(env_path: Path) -> list[Path]:
    home = Path.home()
    return [
        Path.cwd() / "facefusion",
        home / "facefusion",
        home / "FaceFusion",
        home / "Downloads" / "facefusion",
        home / "Desktop" / "facefusion",
        env_path / "facefusion",
        env_path.parent.parent / "facefusion",
        Path("C:/FaceFusion"),
        Path("C:/facefusion"),
        Path("C:/Progetti/facefusion"),
        Path("C:/AI/facefusion"),
    ]


def _virtual_environment_candidates(
) -> list[tuple[Path, str, Path | None, str | None]]:
    home = Path.home()
    roots = [
        home / "facefusion",
        home / "FaceFusion",
        home / "Downloads" / "facefusion",
        home / "Desktop" / "facefusion",
        Path("C:/FaceFusion"),
        Path("C:/facefusion"),
        Path("C:/Progetti/facefusion"),
        Path("C:/AI/facefusion"),
    ]

    results: list[tuple[Path, str, Path | None, str | None]] = []
    for root in roots:
        for relative_python in (
            Path("venv/Scripts/python.exe"),
            Path(".venv/Scripts/python.exe"),
            Path("env/Scripts/python.exe"),
        ):
            results.append(
                (
                    root,
                    "virtual environment",
                    root / relative_python,
                    None,
                )
            )

    return results


def _default_candidate_roots(
) -> list[tuple[Path, str, Path | None, str | None]]:
    home = Path.home()
    roots = [
        Path.cwd() / "facefusion",
        Path.cwd().parent / "facefusion",
        home / "facefusion",
        home / "FaceFusion",
        home / "Documents" / "facefusion",
        home / "Downloads" / "facefusion",
        home / "Desktop" / "facefusion",
        Path("C:/FaceFusion"),
        Path("C:/facefusion"),
        Path("C:/Progetti/facefusion"),
        Path("C:/AI/facefusion"),
        Path("C:/RIFE/facefusion"),
    ]

    command = shutil.which("facefusion")
    if command:
        roots.insert(0, Path(command).resolve().parent)

    return [(root, "percorso comune", None, None) for root in roots]


def _limited_user_folder_search(
) -> list[tuple[Path, str, Path | None, str | None]]:
    results: list[tuple[Path, str, Path | None, str | None]] = []
    home = Path.home()

    parents = (
        home,
        home / "Desktop",
        home / "Documents",
        home / "Downloads",
        Path("C:/Progetti"),
        Path("C:/AI"),
    )

    for parent in parents:
        if not parent.exists() or not parent.is_dir():
            continue

        try:
            children = list(parent.iterdir())
        except OSError:
            continue

        for child in children[:300]:
            if not child.is_dir():
                continue

            lowered = child.name.lower()
            if "facefusion" in lowered or lowered in {"face-fusion", "face_fusion"}:
                results.append(
                    (
                        child,
                        "ricerca rapida nelle cartelle utente",
                        None,
                        None,
                    )
                )

    return results


def _find_launcher(root: Path) -> Path | None:
    preferred = (
        root / "facefusion.py",
        root / "run.py",
        root / "facefusion" / "__main__.py",
    )

    for candidate in preferred:
        if candidate.exists() and candidate.is_file():
            return candidate

    try:
        for candidate in root.glob("*.py"):
            if "facefusion" in candidate.name.lower():
                return candidate
    except OSError:
        return None

    return None


def _find_python(
    root: Path,
    python_hint: Path | None,
) -> Path | None:
    candidates: list[Path] = []

    if python_hint is not None:
        candidates.append(python_hint)

    candidates.extend(
        (
            root / "venv" / "Scripts" / "python.exe",
            root / ".venv" / "Scripts" / "python.exe",
            root / "env" / "Scripts" / "python.exe",
            root / "venv" / "bin" / "python",
            root / ".venv" / "bin" / "python",
        )
    )

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()

    return None


def _score_installation(
    root: Path,
    launcher: Path,
    python_executable: Path | None,
    backend: str,
    conda_environment: str | None,
) -> int:
    score = 50

    if launcher.name.lower() == "facefusion.py":
        score += 20

    if python_executable is not None:
        score += 15

    if conda_environment and "facefusion" in conda_environment.lower():
        score += 10

    if backend in {"openvino", "directml", "cuda"}:
        score += 10
    elif backend == "default":
        score += 5

    if (root / "install.py").exists():
        score += 5

    return score
