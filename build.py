#!/usr/bin/env python3
"""Build the NVDA add-on package from the addon/ source tree."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
ADDON = ROOT / "addon"
MANIFEST = ADDON / "manifest.ini"
if not MANIFEST.is_file():
    raise SystemExit("Missing addon/manifest.ini")
LICENSE = ROOT / "COPYING.txt"
if not LICENSE.is_file():
    raise SystemExit("Missing repository-root COPYING.txt")
OUTPUT = ROOT / "PhoneticDictionary-1.0.nvda-addon"
with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in ADDON.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            archive.write(path, path.relative_to(ADDON).as_posix())
    archive.write(LICENSE, "COPYING.txt")
print(f"Built {OUTPUT.name}")
