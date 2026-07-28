from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
import json
import re
import uuid


SUPPORTED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
}

SUPPORTED_VIDEO_EXTENSIONS = {
    ".mp4",
    ".mkv",
    ".mov",
    ".avi",
    ".webm",
}


class FaceSwapJobStatus(str, Enum):
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class FaceSwapValidationError(ValueError):
    """Raised when a Face Swap job contains invalid input files."""


@dataclass(frozen=True)
class FaceSwapJob:
    job_id: str
    face_path: Path
    video_path: Path
    output_directory: Path
    output_path: Path
    metadata_path: Path
    created_at: str
    profile: str
    status: FaceSwapJobStatus = FaceSwapJobStatus.READY

    def to_dict(self) -> dict[str, str]:
        return {
            "job_id": self.job_id,
            "face_path": str(self.face_path),
            "video_path": str(self.video_path),
            "output_directory": str(self.output_directory),
            "output_path": str(self.output_path),
            "metadata_path": str(self.metadata_path),
            "created_at": self.created_at,
            "profile": self.profile,
            "status": self.status.value,
        }


def validate_face_image(path: Path) -> Path:
    return _validate_input_file(
        path=path,
        supported_extensions=SUPPORTED_IMAGE_EXTENSIONS,
        label="immagine del volto",
    )


def validate_target_video(path: Path) -> Path:
    return _validate_input_file(
        path=path,
        supported_extensions=SUPPORTED_VIDEO_EXTENSIONS,
        label="video di destinazione",
    )


def create_face_swap_job(
    face_path: Path,
    video_path: Path,
    jobs_root: Path,
    profile: str = "balanced-iris-xe",
) -> FaceSwapJob:
    validated_face = validate_face_image(face_path)
    validated_video = validate_target_video(video_path)

    jobs_root = Path(jobs_root).expanduser().resolve()
    jobs_root.mkdir(parents=True, exist_ok=True)

    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_video_name = _safe_stem(validated_video.stem)
    short_id = uuid.uuid4().hex[:8]

    job_id = f"{timestamp}_{safe_video_name}_{short_id}"
    output_directory = jobs_root / job_id
    output_directory.mkdir(parents=True, exist_ok=False)

    output_path = output_directory / f"{safe_video_name}_faceswap.mp4"
    metadata_path = output_directory / "job.json"

    job = FaceSwapJob(
        job_id=job_id,
        face_path=validated_face,
        video_path=validated_video,
        output_directory=output_directory,
        output_path=output_path,
        metadata_path=metadata_path,
        created_at=created_at,
        profile=profile,
    )

    metadata_path.write_text(
        json.dumps(job.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return job


def _validate_input_file(
    path: Path,
    supported_extensions: set[str],
    label: str,
) -> Path:
    resolved = Path(path).expanduser().resolve()

    if not resolved.exists():
        raise FaceSwapValidationError(
            f"Il file selezionato per {label} non esiste."
        )

    if not resolved.is_file():
        raise FaceSwapValidationError(
            f"Il percorso selezionato per {label} non è un file."
        )

    if resolved.suffix.lower() not in supported_extensions:
        extensions = ", ".join(sorted(supported_extensions))
        raise FaceSwapValidationError(
            f"Formato non supportato per {label}. Formati accettati: {extensions}."
        )

    if resolved.stat().st_size <= 0:
        raise FaceSwapValidationError(
            f"Il file selezionato per {label} è vuoto."
        )

    return resolved


def _safe_stem(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_")
    return cleaned or "video"
