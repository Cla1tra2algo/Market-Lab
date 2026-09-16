from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
BUILD = ROOT / "build"
SPEC = ROOT / "build"


def run(cmd: list[str], *, cwd: Path | None = None) -> None:
    print(f"$ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(cwd or ROOT), check=True)


def main() -> None:
    if sys.platform.startswith("win"):
        python_exe = sys.executable
    else:
        python_exe = str(ROOT / ".venv" / "bin" / "python")

    if not Path(python_exe).exists():
        raise FileNotFoundError(f"Python interpreter not found: {python_exe}")

    run([python_exe, "-m", "pip", "install", "pyinstaller"], cwd=ROOT)

    spec_file = ROOT / "desktop.py"
    if not spec_file.exists():
        raise FileNotFoundError(f"Entry script not found: {spec_file}")

    run([
        python_exe,
        "-m",
        "PyInstaller",
        "--onefile",
        "--name",
        "MarketLab",
        "--distpath",
        str(DIST),
        "--workpath",
        str(BUILD),
        "--specpath",
        str(SPEC),
        "--clean",
        str(spec_file),
    ], cwd=ROOT)

    exe_path = DIST / "MarketLab.exe"
    if exe_path.exists():
        print(f"\nInstaller created: {exe_path}")
    else:
        print("\nPyInstaller finished, but the expected EXE was not found.")
        print(f"Check the dist folder: {DIST}")


if __name__ == "__main__":
    main()
