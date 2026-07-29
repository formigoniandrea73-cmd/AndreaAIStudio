from pathlib import Path

import pytest

from andrea_ai_studio.core import facefusion_connector as connector


def test_resolve_python_finds_user_conda_environment(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conda_root = tmp_path / "miniconda3"
    python = conda_root / "envs" / "facefusion" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"python")

    monkeypatch.setattr(connector, "_conda_roots", lambda: [conda_root])

    found, env_name, source = connector._resolve_python(
        tmp_path / "facefusion",
        None,
        None,
    )

    assert found == python.resolve()
    assert env_name == "facefusion"
    assert source == "ambiente Conda dedicato"


def test_inspection_uses_conda_python(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "facefusion"
    root.mkdir()
    (root / "facefusion.py").write_text("print('ok')", encoding="utf-8")

    python = tmp_path / "miniconda3" / "envs" / "facefusion" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"python")

    monkeypatch.setattr(
        connector,
        "_resolve_python",
        lambda **kwargs: (
            python,
            "facefusion",
            "ambiente Conda dedicato",
        ),
    )
    monkeypatch.setattr(connector, "detect_backend", lambda _: "openvino")
    monkeypatch.setattr(
        connector,
        "verify_python_dependencies",
        lambda _: (True, "dipendenze essenziali presenti"),
    )

    installation = connector.inspect_facefusion_root(root)

    assert installation is not None
    assert installation.python_executable == python
    assert installation.conda_environment == "facefusion"
    assert installation.is_valid is True
    assert installation.score >= 115


def test_invalid_when_dependencies_are_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "facefusion"
    root.mkdir()
    (root / "facefusion.py").write_text("print('ok')", encoding="utf-8")
    python = tmp_path / "python.exe"
    python.write_bytes(b"python")

    monkeypatch.setattr(
        connector,
        "_resolve_python",
        lambda **kwargs: (python, "facefusion", "test"),
    )
    monkeypatch.setattr(connector, "detect_backend", lambda _: "cpu")
    monkeypatch.setattr(
        connector,
        "verify_python_dependencies",
        lambda _: (False, "dipendenze mancanti: tqdm"),
    )

    installation = connector.inspect_facefusion_root(root)

    assert installation is not None
    assert installation.is_valid is False
    assert "tqdm" in installation.details
