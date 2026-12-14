"""Build the Windows x64 release using a Python 3.12 environment with Tk."""
from pathlib import Path
import os
import sys
import tkinterdnd2
import PyInstaller.__main__
from heropages import BUILDS

ROOT = Path(__file__).resolve().parent


def build():
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        raise SystemExit("Use 64-bit Windows and x64 Python.")
    os.chdir(ROOT)
    data = [
        ("hero_editor/local-data.json", "hero_editor"),
        ("heroes/blank.bin", "heroes"),
        ("LICENSE", "."),
        ("NOTICE.md", "."),
        ("hero_editor/vendor/horadric/LICENSE", "hero_editor/vendor/horadric"),
        ("hero_editor/vendor/horadric/ATTRIBUTION.md", "hero_editor/vendor/horadric"),
        ("locales/*.json", "locales"),
        ("licenses", "licenses"),
        ("item-art/index.json", "item-art"),
        (str(Path(tkinterdnd2.__file__).parent / "tkdnd/win-x64"), "tkinterdnd2/tkdnd/win-x64"),
    ]
    # Never include arbitrary save files from the developer's machine.
    data.extend((f"heroes/{name}.d2s", "heroes") for name in BUILDS)
    for folder in ("item-art", "skill-panels"):
        data.append((f"{folder}/*.png", folder))
    args = ["--noconfirm", "--onefile", "--windowed", "--name", "D2R-Editor"]
    for src, dest in data:
        args.extend(["--add-data", f"{src}:{dest}"])
    PyInstaller.__main__.run([*args, "desktop.py"])


if __name__ == "__main__":
    build()
