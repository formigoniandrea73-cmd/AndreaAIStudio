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
    backend: str
    is_valid: bool
    details: str

    def to_dict(self) -> dict[str, str | bool | None]:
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
    candidates: list[Path] = []

    if extra_roots:
        candidates.extend(Path(item) for item in extra_roots)

    candidates.extend(_default_candidate_roots())

    seen: set[Path] = set()
    installations: list[FaceFusionInstallation] = []

    for candidate in candidates:
        try:
            resolved = candidate.expanduser().resolve()
        except OSError:
            continue

        if resolved in seen:
            continue
        seen.add(resolved)

        installation = inspect_facefusion_root(resolved)
        if installation is not None:
            installations.append(installation)

    return installations


def inspect_facefusion_root(
    root: Path,
) -> FaceFusionInstallation | None:
    root = Path(root).expanduser().resolve()

    if not root.exists() or not root.is_dir():
        return None

    launcher = _find_launcher(root)
    if launcher is None:
        return None

    python_executable = _find_python(root)
    backend = detect_backend(python_executable)

    details: list[str] = ["Launcher trovato"]

    if python_executable is None:
        details.append("Python dedicato non trovato")
    else:
        details.append("Python dedicato trovato")

    details.append(f"Backend suggerito: {backend}")

    return FaceFusionInstallation(
        root=root,
        launcher=launcher,
        python_executable=python_executable,
        backend=backend,
        is_valid=True,
        details=" · ".join(details),
    )


def detect_backend(
    python_executable: Path | None = None,
) -> str:
    executable = (
        str(python_executable)
        if python_executable is not None
        else sys.executable
    )

    checks = (
        ("openvino", "openvino"),
        ("directml", "onnxruntime_directml"),
        ("cuda", "onnxruntime_gpu"),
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
                timeout=8,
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
    except (OSError, json.JSONDecodeError):
        return None

    try:
        installation = FaceFusionInstallation(
            root=Path(data["root"]),
            launcher=Path(data["launcher"]),
            python_executable=(
                Path(data["python_executable"])
                if data.get("python_executable")
                else None
            ),
            backend=str(data["backend"]),
            is_valid=bool(data["is_valid"]),
            details=str(data["details"]),
        )
    except (KeyError, TypeError, ValueError):
        return None

    current = inspect_facefusion_root(installation.root)
    return current


def _default_candidate_roots() -> list[Path]:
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

    path_value = os.environ.get("FACEFUSION_HOME")
    if path_value:
        roots.insert(0, Path(path_value))

    command = shutil.which("facefusion")
    if command:
        roots.insert(0, Path(command).resolve().parent)

    return roots


def _find_launcher(root: Path) -> Path | None:
    preferred = (
        root / "facefusion.py",
        root / "run.py",
        root / "facefusion" / "__main__.py",
    )

    for candidate in preferred:
        if candidate.exists() and candidate.is_file():
            return candidate

    for candidate in root.glob("*.py"):
        if "facefusion" in candidate.name.lower():
            return candidate

    return None


def _find_python(root: Path) -> Path | None:
    candidates = (
        root / "venv" / "Scripts" / "python.exe",
        root / ".venv" / "Scripts" / "python.exe",
        root / "env" / "Scripts" / "python.exe",
        root / "venv" / "bin" / "python",
        root / ".venv" / "bin" / "python",
    )

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate

    return None
