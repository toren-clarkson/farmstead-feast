"""Save a reviewable development checkpoint without caches or supplied repos."""

from __future__ import annotations

import zipfile

from catalog import ROOT


def main():
    destination = ROOT / "Farmstead-Feast-Development.zip"
    roots = [ROOT / name for name in ["tools", "tests", "config", "reports", "build", "dist", "artwork", "plugin"]]
    files = [file for root in roots for file in root.rglob("*") if file.is_file() and "__pycache__" not in file.parts and file.name != "crop-test-server.log"]
    files += list(ROOT.glob("*.md")) + [ROOT / "project.json", ROOT / "source-lock.json"]
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(set(files)):
            archive.write(file, file.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(destination) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt archive entry: {bad}")
    print(f"{destination.name}: {len(files)} files; {destination.stat().st_size} bytes")


if __name__ == "__main__":
    main()
