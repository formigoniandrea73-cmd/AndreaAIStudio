from pathlib import Path
import json

import pytest

from andrea_ai_studio.core import facefusion_connector as connector
from andrea_ai_studio.core.facefusion_connector import (
    discover_facefusion,
    inspect_facefusion_root,
    load_facefusion_config,
    save_facefusion_config,
)


def make_installation(root: Path) -> Path:
    root.mkdir(parents=True)
    (root / "facefusion.py").write_text(
        "print('facefusion')",
        encoding="utf-8",
    )
    (root / "install.py").write_text(
        "print('install')",
        encoding="utf-8",
    )
    return root


def test_inspection_detects_facefusion_launcher(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_installation(tmp_path / "facefusion")
    monkeypatch.setattr(connector, "detect_backend", lambda _: "cpu")

    installation = inspect_facefusion_root(root)

    assert installation is not None
    assert installation.launcher.name == "facefusion.py"
    assert installation.score >= 75


def test_discovery_orders_best_installation_first(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = make_installation(tmp_path / "facefusion-basic")
    second = make_installation(tmp_path / "facefusion-conda")

    python_path = second / "venv" / "Scripts" / "python.exe"
    python_path.parent.mkdir(parents=True)
    python_path.write_bytes(b"python")

    monkeypatch.setattr(connector, "_environment_variable_candidates", lambda: [])
    monkeypatch.setattr(connector, "_conda_candidates", lambda: [])
    monkeypatch.setattr(connector, "_virtual_environment_candidates", lambda: [])
    monkeypatch.setattr(connector, "_default_candidate_roots", lambda: [])
    monkeypatch.setattr(connector, "_limited_user_folder_search", lambda: [])
    monkeypatch.setattr(connector, "detect_backend", lambda path: "openvino" if path else "cpu")

    found = discover_facefusion([first, second])

    assert len(found) == 2
    assert found[0].root == second.resolve()
    assert found[0].backend == "openvino"


def test_save_and_load_new_configuration(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_installation(tmp_path / "facefusion")
    monkeypatch.setattr(connector, "detect_backend", lambda _: "openvino")

    installation = inspect_facefusion_root(
        root,
        source="test",
        conda_environment="facefusion",
    )
    assert installation is not None

    config = tmp_path / "facefusion_config.json"
    save_facefusion_config(installation, config)

    payload = json.loads(config.read_text(encoding="utf-8"))
    assert payload["source"] == "test"
    assert payload["conda_environment"] == "facefusion"
    assert payload["score"] >= 80

    loaded = load_facefusion_config(config)
    assert loaded is not None
    assert loaded.root == root.resolve()
