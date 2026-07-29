from pathlib import Path

import pytest

from andrea_ai_studio.core import facefusion_connector as connector
from andrea_ai_studio.core.facefusion_connector import discover_facefusion


def make_installation(root: Path, with_python: bool = False) -> Path:
    root.mkdir(parents=True)
    (root / "facefusion.py").write_text("print('facefusion')", encoding="utf-8")
    (root / "install.py").write_text("print('install')", encoding="utf-8")
    if with_python:
        python = root / "venv" / "Scripts" / "python.exe"
        python.parent.mkdir(parents=True)
        python.write_bytes(b"python")
    return root


def test_discovery_orders_valid_installation_first(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = make_installation(tmp_path / "facefusion-basic")
    second = make_installation(tmp_path / "facefusion-local", with_python=True)

    monkeypatch.setattr(connector, "_environment_variable_candidates", lambda: [])
    monkeypatch.setattr(connector, "_conda_candidates", lambda: [])
    monkeypatch.setattr(connector, "_virtual_environment_candidates", lambda: [])
    monkeypatch.setattr(connector, "_default_candidate_roots", lambda: [])
    monkeypatch.setattr(connector, "_limited_user_folder_search", lambda: [])
    # Isola il test dagli ambienti Conda realmente installati sul computer.
    # Qui si verifica soltanto che un ambiente Python locale abbia priorità.
    monkeypatch.setattr(connector, "_conda_roots", lambda: [])
    monkeypatch.setattr(
        connector,
        "verify_python_dependencies",
        lambda path: (
            (True, "dipendenze essenziali presenti")
            if path
            else (False, "Python assente")
        ),
    )
    monkeypatch.setattr(
        connector,
        "detect_backend",
        lambda path: "openvino" if path else "cpu",
    )

    found = discover_facefusion([first, second])

    assert len(found) == 2
    assert found[0].root == second.resolve()
    assert found[0].is_valid is True
    assert found[0].backend == "openvino"
    assert found[1].is_valid is False
