from pathlib import Path
import json

import pytest

from andrea_ai_studio.core.face_swap import (
    FaceSwapValidationError,
    create_face_swap_job,
    validate_face_image,
    validate_target_video,
)


def test_validate_face_image_accepts_supported_file(tmp_path: Path) -> None:
    image = tmp_path / "volto.jpg"
    image.write_bytes(b"image")

    assert validate_face_image(image) == image.resolve()


def test_validate_target_video_rejects_unsupported_format(
    tmp_path: Path,
) -> None:
    video = tmp_path / "video.txt"
    video.write_text("not a video", encoding="utf-8")

    with pytest.raises(FaceSwapValidationError):
        validate_target_video(video)


def test_create_face_swap_job_writes_metadata(tmp_path: Path) -> None:
    image = tmp_path / "volto.png"
    video = tmp_path / "filmato.mp4"
    jobs = tmp_path / "jobs"

    image.write_bytes(b"image")
    video.write_bytes(b"video")

    job = create_face_swap_job(
        face_path=image,
        video_path=video,
        jobs_root=jobs,
    )

    assert job.output_directory.exists()
    assert job.metadata_path.exists()
    assert job.output_path.name == "filmato_faceswap.mp4"

    metadata = json.loads(job.metadata_path.read_text(encoding="utf-8"))

    assert metadata["job_id"] == job.job_id
    assert metadata["status"] == "ready"
