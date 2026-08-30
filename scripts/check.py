"""Run the release-equivalent local quality gate."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMP_ROOT = ROOT / ".tmp"
CACHE = ROOT / ".uv-cache"
DIST = ROOT / "dist"


def main() -> int:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv is required: https://docs.astral.sh/uv/getting-started/installation/")

    TEMP_ROOT.mkdir(exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix="release-gate-", dir=TEMP_ROOT))
    _run(uv, "--cache-dir", str(CACHE), "run", "ruff", "check", ".")
    _run(uv, "--cache-dir", str(CACHE), "run", "ruff", "format", "--check", ".")
    _run(uv, "--cache-dir", str(CACHE), "run", "mypy", "src", "tests", "scripts")
    _run(
        uv,
        "--cache-dir",
        str(CACHE),
        "run",
        "pytest",
        "-p",
        "no:cacheprovider",
        f"--basetemp={temporary / 'pytest'}",
        "--cov=grozecheck",
        "--cov-branch",
        "--cov-report=term-missing",
        "--cov-fail-under=90",
    )
    _run(uv, "--cache-dir", str(CACHE), "audit", "--locked")

    first = temporary / "build-a"
    second = temporary / "build-b"
    _run(uv, "--cache-dir", str(CACHE), "build", "--no-sources", "--out-dir", str(first))
    _run(uv, "--cache-dir", str(CACHE), "build", "--no-sources", "--out-dir", str(second))
    _compare_builds(first, second)
    _inspect_archives(first)

    _recreate(DIST)
    for artifact in _artifacts(first):
        shutil.copy2(artifact, DIST / artifact.name)
    _isolated_smoke(uv, temporary)
    print("RELEASE_GATE=PASS")
    return 0


def _run(*command: str, expected: int = 0) -> subprocess.CompletedProcess[str]:
    print(f"+ {' '.join(command)}", flush=True)
    result = subprocess.run(command, cwd=ROOT, text=True, check=False)
    if result.returncode != expected:
        raise SystemExit(
            f"command exited {result.returncode}; expected {expected}: {' '.join(command)}"
        )
    return result


def _recreate(path: Path) -> None:
    path.resolve().relative_to(ROOT.resolve())
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)


def _compare_builds(first: Path, second: Path) -> None:
    first_files = {path.name: _sha256(path) for path in _artifacts(first)}
    second_files = {path.name: _sha256(path) for path in _artifacts(second)}
    if first_files != second_files:
        raise SystemExit("two clean builds produced different artifact bytes")
    if len(first_files) != 2 or not any(name.endswith(".whl") for name in first_files):
        raise SystemExit(f"expected one wheel and one sdist, found: {sorted(first_files)}")
    if not any(name.endswith(".tar.gz") for name in first_files):
        raise SystemExit(f"expected one wheel and one sdist, found: {sorted(first_files)}")


def _artifacts(directory: Path) -> tuple[Path, ...]:
    return tuple(sorted((*directory.glob("*.whl"), *directory.glob("*.tar.gz"))))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _inspect_archives(directory: Path) -> None:
    wheel = next(directory.glob("*.whl"))
    sdist = next(directory.glob("*.tar.gz"))
    with zipfile.ZipFile(wheel) as archive:
        wheel_names = set(archive.namelist())
    required_wheel = {
        "grozecheck/__init__.py",
        "grozecheck/__main__.py",
        "grozecheck/cli.py",
        "grozecheck/models.py",
        "grozecheck/reports.py",
        "grozecheck/rules.py",
        "grozecheck/svg_input.py",
    }
    if not required_wheel.issubset(wheel_names):
        raise SystemExit(f"wheel is missing: {sorted(required_wheel - wheel_names)}")

    with tarfile.open(sdist, "r:gz") as archive:
        sdist_names = {Path(name).name for name in archive.getnames()}
    if not {"LICENSE", "README.md", "pyproject.toml"}.issubset(sdist_names):
        raise SystemExit("sdist is missing license, README, or package metadata")


def _isolated_smoke(uv: str, temporary: Path) -> None:
    smoke = temporary / "smoke"
    _run(uv, "--cache-dir", str(CACHE), "venv", "--python", sys.executable, str(smoke))
    python = smoke / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    wheel = next(DIST.glob("*.whl"))
    _run(uv, "--cache-dir", str(CACHE), "pip", "install", "--python", str(python), str(wheel))

    clean_output = temporary / "clean-report"
    risky_output = temporary / "risky-report"
    invalid_output = temporary / "invalid-report"
    _run(
        str(python),
        "-m",
        "grozecheck",
        "analyze",
        str(ROOT / "examples" / "clean-panel.svg"),
        "--out",
        str(clean_output),
    )
    _run(
        str(python),
        "-m",
        "grozecheck",
        "analyze",
        str(ROOT / "examples" / "risky-panel.svg"),
        "--out",
        str(risky_output),
        expected=1,
    )
    _run(
        str(python),
        "-m",
        "grozecheck",
        "analyze",
        str(ROOT / "examples" / "invalid-scale.svg"),
        "--out",
        str(invalid_output),
        expected=2,
    )
    if invalid_output.exists():
        raise SystemExit("invalid smoke input left a partial report directory")


if __name__ == "__main__":
    raise SystemExit(main())
