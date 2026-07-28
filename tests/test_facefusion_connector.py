from pathlib import Path

from andrea_ai_studio.core.facefusion_connector import (
    inspect_facefusion_root,
    load_facefusion_config,
    save_facefusion_config,
)


def test_inspect_facefusion_root_detects_launcher(
    tmp_path: Path,
) -> None:
    root = tmp_path / "facefusion"
    root.mkdir()
    launcher = root / "facefusion.py"
    launcher.write_text("print('ok')", encoding="utf-8")

    installation = inspect_facefusion_root(root)

    assert installation is not None
    assert installation.root == root.resolve()
    assert installation.launcher == launcher.resolve()
    assert installation.is_valid is True


def test_inspect_facefusion_root_rejects_empty_directory(
    tmp_path: Path,
) -> None:
    assert inspect_facefusion_root(tmp_path) is None


def test_save_and_load_facefusion_config(
    tmp_path: Path,
) -> None:
    root = tmp_path / "facefusion"
    root.mkdir()
    (root / "facefusion.py").write_text(
        "print('ok')",
        encoding="utf-8",
    )

    installation = inspect_facefusion_root(root)
    assert installation is not None

    config_path = tmp_path / "config" / "facefusion.json"
    save_facefusion_config(installation, config_path)

    loaded = load_facefusion_config(config_path)

    assert loaded is not None
    assert loaded.root == installation.root
    assert loaded.launcher == installation.launcher
