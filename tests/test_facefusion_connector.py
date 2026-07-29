from pathlib import Path

import pytest

from andrea_ai_studio.core import facefusion_connector as connector
from andrea_ai_studio.core.facefusion_connector import (
    FaceFusionConnectorError,
    inspect_facefusion_root,
    load_facefusion_config,
    save_facefusion_config,
)


def test_inspect_requires_python_and_dependencies_for_validity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "facefusion"
    root.mkdir()
    launcher = root / "facefusion.py"
    launcher.write_text("print('ok')", encoding="utf-8")

    monkeypatch.setattr(
        connector,
        "_resolve_python",
        lambda **kwargs: (None, None, "nessuna sorgente"),
    )

    installation = inspect_facefusion_root(root)

    assert installation is not None
    assert installation.root == root.resolve()
    assert installation.launcher == launcher.resolve()
    assert installation.is_valid is False


def test_inspect_valid_facefusion_environment(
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
    monkeypatch.setattr(
        connector,
        "verify_python_dependencies",
        lambda _: (True, "dipendenze essenziali presenti"),
    )
    monkeypatch.setattr(connector, "detect_backend", lambda _: "openvino")

    installation = inspect_facefusion_root(root)

    assert installation is not None
    assert installation.is_valid is True
    assert installation.python_executable == python
    assert installation.backend == "openvino"


def test_save_and_load_facefusion_config(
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
    monkeypatch.setattr(
        connector,
        "verify_python_dependencies",
        lambda _: (True, "dipendenze essenziali presenti"),
    )
    monkeypatch.setattr(connector, "detect_backend", lambda _: "openvino")

    installation = inspect_facefusion_root(root)
    assert installation is not None and installation.is_valid

    config_path = tmp_path / "config" / "facefusion.json"
    save_facefusion_config(installation, config_path)
    loaded = load_facefusion_config(config_path)

    assert loaded is not None
    assert loaded.root == installation.root
    assert loaded.python_executable == python


def test_invalid_installation_cannot_be_saved(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "facefusion"
    root.mkdir()
    (root / "facefusion.py").write_text("print('ok')", encoding="utf-8")
    monkeypatch.setattr(
        connector,
        "_resolve_python",
        lambda **kwargs: (None, None, "nessuna sorgente"),
    )
    installation = inspect_facefusion_root(root)
    assert installation is not None

    with pytest.raises(FaceFusionConnectorError):
        save_facefusion_config(installation, tmp_path / "config.json")
