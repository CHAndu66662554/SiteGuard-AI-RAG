"""Pack or restore the saved SiteGuard inference artifacts without loading Qwen."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from uuid import uuid4
import zipfile

from prepare_data import SOURCE, main as prepare_data

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts/siteguard_full"
MANIFEST = ROOT / "data/artifact-manifest.json"
SOURCE_SHA256 = "e09a2b4106e024a6dd909eba76f03fa444005e753792ce3bc659d53d617d7a23"


def check(path: Path, expected: str, size: int | None = None) -> None:
    if size is not None and path.stat().st_size != size:
        raise ValueError(f"Size mismatch for {path.name}")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")


def pack(archive: Path, files: list[dict]) -> None:
    for item in files:
        check(ARTIFACTS / item["file"], item["sha256"], item["bytes"])
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for item in sorted(files, key=lambda entry: entry["file"]):
            name = item["file"]
            bundle.writestr(name, (ARTIFACTS / name).read_bytes())
    print(f"Created {archive} ({len(files)} verified artifacts).")


def restore(archive: Path, source: Path, files: list[dict]) -> None:
    check(source, SOURCE_SHA256)
    ARTIFACTS.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle, TemporaryDirectory(dir=ARTIFACTS.parent) as temporary:
        names = sorted(item.filename for item in bundle.infolist())
        if names != sorted(item["file"] for item in files):
            raise ValueError("Archive members differ from the checked-in manifest.")
        staging = Path(temporary)
        for item in files:
            name = item["file"]
            if bundle.getinfo(name).file_size != item["bytes"]:
                raise ValueError(f"Size mismatch for {name}")
            with bundle.open(name) as incoming, (staging / name).open("wb") as output:
                shutil.copyfileobj(incoming, output)
            check(staging / name, item["sha256"], item["bytes"])
        ARTIFACTS.mkdir(exist_ok=True)
        for item in files:
            destination = ARTIFACTS / item["file"]
            temporary_file = ARTIFACTS / f".restore-{uuid4().hex}.tmp"
            try:
                shutil.copyfile(staging / item["file"], temporary_file)
                temporary_file.replace(destination)
            finally:
                temporary_file.unlink(missing_ok=True)
    if source.resolve() != SOURCE.resolve():
        SOURCE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, SOURCE)
    prepare_data()
    print(f"Restored {len(files)} verified artifacts. Existing annotations were preserved.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pack", "restore"))
    parser.add_argument("archive", type=Path)
    parser.add_argument("--dataset", type=Path, default=SOURCE)
    args = parser.parse_args()
    files = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    try:
        if args.action == "pack":
            pack(args.archive, files)
        else:
            restore(args.archive, args.dataset, files)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Artifact {args.action} failed: {error}\n")


if __name__ == "__main__":
    main()
