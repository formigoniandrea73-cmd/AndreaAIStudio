from pathlib import Path

import pytest

from andrea_ai_studio.core.facefusion_connector import (
    FaceFusionInstallation,
)
from andrea_ai_studio.core.facefusion_runner import (
    FaceFusionRunError,
    build_facefusion_command,
    create_run_plan,
)


def installation(tmp_path: Path) -> FaceFusionInstallation:
    root = tmp_path / "facefusion"
    root.mkdir()
    launcher = root / "facefusion.py"
    launcher.write_text("print('ok')", encoding="utf-8")
    python = root / "venv" / "Scripts" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"python")
    return FaceFusionInstallation(
        root=root,
        launcher=launcher,
        python_executable=python,
        conda_environment=None,
        backend="openvino",
        source="test",
        score=100,
        is_valid=True,
        details="test",
    )


def test_build_command_contains_required_paths(tmp_path: Path) -> None:
    face = tmp_path / "face.png"
    video = tmp_path / "video.mp4"
    output = tmp_path / "output.mp4"
    face.write_bytes(b"x")
    video.write_bytes(b"x")

    command = build_facefusion_command(
        installation(tmp_path),
        face,
        video,
        output,
    )

    assert "headless-run" in command
    assert "--source-path" in command
    assert str(face.resolve()) in command
    assert "--target-path" in command
    assert str(video.resolve()) in command
    assert "--output-path" in command
    assert str(output.resolve()) in command
    assert "face_swapper" in command
    assert "openvino" in command


def test_create_run_plan_writes_metadata(tmp_path: Path) -> None:
    face = tmp_path / "face.jpg"
    video = tmp_path / "clip.mp4"
    face.write_bytes(b"x")
    video.write_bytes(b"x")

    plan = create_run_plan(
        installation(tmp_path),
        face,
        video,
        tmp_path / "job",
    )

    assert plan.output_path.name == "clip_faceswap.mp4"
    assert plan.log_path.name == "facefusion.log"
    assert (tmp_path / "job" / "run_plan.json").exists()


def test_missing_source_is_rejected(tmp_path: Path) -> None:
    video = tmp_path / "video.mp4"
    video.write_bytes(b"x")

    with pytest.raises(FaceFusionRunError):
        build_facefusion_command(
            installation(tmp_path),
            tmp_path / "missing.jpg",
            video,
            tmp_path / "out.mp4",
        )
