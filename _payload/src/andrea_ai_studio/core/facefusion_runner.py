from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import os
import subprocess

from andrea_ai_studio.core.facefusion_connector import (
    FaceFusionInstallation,
    discover_facefusion,
    inspect_facefusion_root,
)


class FaceFusionRunError(RuntimeError):
    """Raised when a FaceFusion execution cannot be prepared."""


@dataclass(frozen=True)
class FaceFusionRunPlan:
    installation: FaceFusionInstallation
    command: tuple[str, ...]
    working_directory: Path
    output_path: Path
    log_path: Path

    def to_dict(self) -> dict[str, object]:
        return {
            "installation": self.installation.to_dict(),
            "command": list(self.command),
            "working_directory": str(self.working_directory),
            "output_path": str(self.output_path),
            "log_path": str(self.log_path),
        }


def find_best_facefusion() -> FaceFusionInstallation | None:
    candidates = discover_facefusion(
        extra_roots=[Path("C:/FaceFusion_Automatico/facefusion")]
    )
    return next((item for item in candidates if item.is_valid), None)


def inspect_known_facefusion() -> FaceFusionInstallation | None:
    return inspect_facefusion_root(
        Path("C:/FaceFusion_Automatico/facefusion"),
        source="installazione automatica Andrea",
    )


def build_facefusion_command(
    installation: FaceFusionInstallation,
    source_path: Path,
    target_path: Path,
    output_path: Path,
    *,
    execution_provider: str | None = None,
) -> tuple[str, ...]:
    source = Path(source_path).expanduser().resolve()
    target = Path(target_path).expanduser().resolve()
    output = Path(output_path).expanduser().resolve()

    if not installation.is_valid or installation.python_executable is None:
        raise FaceFusionRunError(
            "Installazione FaceFusion non valida: selezionare l'ambiente Python corretto."
        )
    if not installation.python_executable.is_file():
        raise FaceFusionRunError(
            f"Python FaceFusion non trovato: {installation.python_executable}"
        )
    if not source.is_file():
        raise FaceFusionRunError(f"Immagine sorgente non trovata: {source}")
    if not target.is_file():
        raise FaceFusionRunError(f"Video di destinazione non trovato: {target}")
    if not installation.launcher.is_file():
        raise FaceFusionRunError(f"Launcher FaceFusion non trovato: {installation.launcher}")

    provider = _normalize_provider(execution_provider or installation.backend)
    command = [
        str(installation.python_executable),
        str(installation.launcher),
        "headless-run",
        "--source-path",
        str(source),
        "--target-path",
        str(target),
        "--output-path",
        str(output),
        "--processors",
        "face_swapper",
    ]
    if provider:
        command.extend(["--execution-providers", provider])
    return tuple(command)


def create_run_plan(
    installation: FaceFusionInstallation,
    source_path: Path,
    target_path: Path,
    output_directory: Path,
) -> FaceFusionRunPlan:
    output_directory = Path(output_directory).expanduser().resolve()
    output_directory.mkdir(parents=True, exist_ok=True)
    target = Path(target_path).expanduser().resolve()
    suffix = target.suffix.lower() if target.suffix else ".mp4"
    output_path = output_directory / f"{target.stem}_faceswap{suffix}"
    log_path = output_directory / "facefusion.log"

    plan = FaceFusionRunPlan(
        installation=installation,
        command=build_facefusion_command(
            installation, source_path, target, output_path
        ),
        working_directory=installation.root,
        output_path=output_path,
        log_path=log_path,
    )
    (output_directory / "run_plan.json").write_text(
        json.dumps(plan.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return plan


def verify_facefusion_cli(
    installation: FaceFusionInstallation,
    timeout: int = 20,
) -> tuple[bool, str]:
    if not installation.is_valid or installation.python_executable is None:
        return False, "Installazione FaceFusion non valida o Python assente."
    command = [
        str(installation.python_executable),
        str(installation.launcher),
        "--help",
    ]
    try:
        completed = subprocess.run(
            command,
            cwd=installation.root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    output = (completed.stdout or "") + (completed.stderr or "")
    return completed.returncode == 0, output.strip()


def _normalize_provider(provider: str | None) -> str | None:
    if not provider:
        return None
    mapping = {
        "openvino": "openvino",
        "directml": "directml",
        "cuda": "cuda",
        "default": "cpu",
        "cpu": "cpu",
    }
    return mapping.get(provider.lower(), provider.lower())
