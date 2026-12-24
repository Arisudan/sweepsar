import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
DESKTOP = ROOT / "packaging" / "linux" / "sweepsar.desktop"


def test_desktop_entry_has_required_keys():
    keys = dict(
        line.split("=", 1) for line in DESKTOP.read_text(encoding="utf-8").splitlines() if "=" in line
    )
    assert keys["Type"] == "Application"
    assert keys["Exec"] == "sweepsar-gui"
    assert keys["Icon"] == "sweepsar"
    assert keys["Terminal"] == "false"
    assert keys["Categories"].endswith(";")


def test_icon_assets_exist():
    assert (ROOT / "packaging" / "linux" / "sweepsar.svg").is_file()
    assert (ROOT / "sweepsar" / "assets" / "icon.png").is_file()


@pytest.mark.skipif(shutil.which("dpkg-deb") is None, reason="dpkg-deb not installed")
def test_deb_builds_with_expected_contents(tmp_path):
    script = ROOT / "packaging" / "linux" / "build-deb.sh"
    out = subprocess.run([str(script), str(tmp_path)], capture_output=True, text=True, check=True)
    deb = Path(out.stdout.strip())
    assert deb.name.startswith("sweepsar_") and deb.suffix == ".deb"

    info = subprocess.run(["dpkg-deb", "-I", str(deb)], capture_output=True, text=True, check=True).stdout
    assert "Package: sweepsar" in info
    assert "Depends: python3 (>= 3.9), python3-tk" in info

    listing = subprocess.run(["dpkg-deb", "-c", str(deb)], capture_output=True, text=True, check=True).stdout
    for expected in (
        "./usr/bin/sweepsar-gui",
        "./usr/bin/sweepsar\n",
        "./usr/share/applications/sweepsar.desktop",
        "./usr/lib/python3/dist-packages/sweepsar/gui.py",
        "./usr/share/icons/hicolor/scalable/apps/sweepsar.svg",
    ):
        assert expected in listing + "\n"
    assert "__pycache__" not in listing
