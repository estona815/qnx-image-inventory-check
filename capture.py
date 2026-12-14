"""Collect plain inventory from an explicitly selected, trusted host tool."""
import hashlib
from pathlib import Path
import subprocess


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(tool: Path, image: Path, timeout=60):
    if not tool.is_absolute() or tool.name not in ("dumpifs", "dumpifs.exe"):
        raise ValueError("Select an absolute path to your trusted dumpifs executable")
    if any(p.is_symlink() or not p.is_file() for p in (tool, image)):
        raise ValueError("Expected regular files for dumpifs and the image")
    tool, image = tool.resolve(strict=True), image.resolve(strict=True)
    before = digest(image)
    binary = digest(tool)
    try:
        proc = subprocess.run([str(tool), str(image)], stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=timeout, shell=False)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("dumpifs timed out, no verdict") from exc
    if proc.returncode:
        raise ValueError(f"dumpifs exited with status {proc.returncode}, no verdict")
    if proc.stderr:
        raise ValueError("dumpifs wrote diagnostics, inspect manually before comparing")
    if before != digest(image) or binary != digest(tool):
        raise ValueError("Image or tool changed during capture, no verdict")
    return proc.stdout, {"image_sha256": before, "tool_sha256": binary}
