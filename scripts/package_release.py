"""Assemble deterministic GitHub Release assets from a verified build."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
RELEASE = ROOT / "release"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    arguments = parser.parse_args()
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    expected_tag = f"v{metadata['project']['version']}"
    if arguments.tag != expected_tag:
        parser.error(f"--tag must match package version: {expected_tag}")

    _recreate(RELEASE)
    artifacts = sorted((*DIST.glob("*.whl"), *DIST.glob("*.tar.gz")))
    if len(artifacts) != 2:
        raise SystemExit("dist must contain exactly one wheel and one sdist")
    for artifact in artifacts:
        shutil.copy2(artifact, RELEASE / artifact.name)

    example_pack = RELEASE / f"grozecheck-examples-{arguments.tag}.zip"
    with zipfile.ZipFile(example_pack, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for source in sorted((ROOT / "examples").glob("*.svg")):
            info = zipfile.ZipInfo(f"grozecheck-examples-{arguments.tag}/{source.name}")
            info.date_time = (1980, 1, 1, 0, 0, 0)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)

    checksum_targets = sorted((*artifacts, example_pack), key=lambda path: path.name)
    checksums = "".join(
        f"{_sha256(RELEASE / path.name)}  {path.name}\n" for path in checksum_targets
    )
    (RELEASE / "SHA256SUMS").write_text(checksums, encoding="ascii", newline="\n")
    print(f"RELEASE_ASSETS={len(checksum_targets) + 1}")
    return 0


def _recreate(path: Path) -> None:
    path.resolve().relative_to(ROOT.resolve())
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
