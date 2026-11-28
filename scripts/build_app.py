#!/usr/bin/env python3
"""Build a self-contained GUI application for the current operating system."""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
WORK = ROOT / "build" / "pyinstaller"


def pyinstaller_command() -> list[str]:
    executable_dir = "Scripts" if platform.system() == "Windows" else "bin"
    executable_name = "pyinstaller.exe" if platform.system() == "Windows" else "pyinstaller"
    candidates = [
        Path(sys.prefix) / executable_dir / executable_name,
        ROOT / ".venv" / executable_dir / executable_name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return [str(candidate)]
    installed_launcher = shutil.which("pyinstaller")
    if installed_launcher:
        return [installed_launcher]
    return [sys.executable, "-m", "PyInstaller"]


def main() -> None:
    system = platform.system()
    machine = platform.machine().lower()
    if system == "Darwin":
        mac_architecture = {
            "arm64": "arm64",
            "aarch64": "arm64",
            "x86_64": "x86_64",
            "amd64": "x86_64",
        }.get(machine)
        if mac_architecture is None:
            raise SystemExit(f"Unsupported macOS architecture: {machine}.")
        artifact_name = f"SimpleCalc-macos-{mac_architecture}.dmg"
    elif system == "Windows":
        if machine not in {"amd64", "x86_64"}:
            raise SystemExit(f"Windows packaging currently targets x86_64, not {machine}.")
        artifact_name = "SimpleCalc-windows-x86_64.exe"
    else:
        raise SystemExit(f"Packaging is supported on macOS and Windows, not {system}.")

    DIST.mkdir(exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    command = [
        *pyinstaller_command(),
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "SimpleCalc",
        "--distpath",
        str(DIST),
        "--workpath",
        str(WORK),
        "--specpath",
        str(WORK),
        "--collect-data",
        "matplotlib",
        "--collect-all",
        "sympy",
        "--hidden-import",
        "matplotlib.backends.backend_tkagg",
        str(ROOT / "gui.py"),
    ]
    if system == "Darwin":
        command.extend(["--osx-bundle-identifier", "com.simplecalc.app"])
        command.extend(["--target-architecture", mac_architecture])
    else:
        command.append("--onefile")

    print(f"Building SimpleCalc for {system} ({machine})...")
    subprocess.run(command, cwd=ROOT, check=True)
    if system == "Darwin":
        app_bundle = DIST / "SimpleCalc.app"
        if not app_bundle.is_dir():
            raise SystemExit(f"PyInstaller did not produce the expected app bundle: {app_bundle}")
        artifact = DIST / artifact_name
        if artifact.exists():
            artifact.unlink()
        subprocess.run(
            [
                "hdiutil",
                "create",
                "-volname",
                "SimpleCalc",
                "-srcfolder",
                str(app_bundle),
                "-ov",
                "-format",
                "UDZO",
                str(artifact),
            ],
            cwd=ROOT,
            check=True,
        )
        auxiliary_output = DIST / "SimpleCalc"
        if auxiliary_output.is_dir():
            shutil.rmtree(auxiliary_output)
    else:
        executable = DIST / "SimpleCalc.exe"
        if not executable.is_file():
            raise SystemExit(f"PyInstaller did not produce the expected executable: {executable}")
        artifact = DIST / artifact_name
        shutil.copy2(executable, artifact)

    print(f"Built standalone package: {artifact}")


if __name__ == "__main__":
    main()
