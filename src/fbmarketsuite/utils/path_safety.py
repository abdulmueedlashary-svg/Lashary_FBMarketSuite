"""Filesystem path validation helpers for desktop user-selected files and folders."""

from __future__ import annotations

import os
from pathlib import Path


def _system_roots() -> tuple[Path, ...]:
    roots: list[Path] = []
    for env_key in ("WINDIR", "SystemRoot"):
        raw = os.environ.get(env_key, "").strip()
        if raw:
            try:
                roots.append(Path(raw).resolve())
            except OSError:
                pass
    if os.name == "nt":
        for fallback in (r"C:\Windows",):
            try:
                resolved = Path(fallback).resolve()
                if resolved not in roots:
                    roots.append(resolved)
            except OSError:
                pass
    else:
        for sys_dir in ("/etc", "/bin", "/sbin", "/usr/bin", "/usr/sbin", "/System"):
            try:
                roots.append(Path(sys_dir).resolve())
            except OSError:
                pass
    return tuple(roots)


def validate_local_path(
    raw: str | Path | None,
    *,
    label: str = "Path",
    allow_empty: bool = False,
    allowed_extensions: tuple[str, ...] | None = None,
) -> Path | None:
    """Validate that a user-supplied local path is free of traversal, UNC shares, and OS system directories."""
    text = str(raw or "").strip()
    if not text:
        if allow_empty:
            return None
        raise ValueError(f"{label} cannot be empty.")
    if any(ord(ch) < 32 for ch in text):
        raise ValueError(f"{label} contains invalid control characters.")
    if text.startswith(("\\\\", "//")):
        raise ValueError(f"{label} cannot point to a remote UNC network share.")

    candidate = Path(text).expanduser()
    if ".." in candidate.parts:
        raise ValueError(f"{label} cannot contain parent directory ('..') traversal segments.")

    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise ValueError(f"{label} is not a valid local path: {exc}") from exc

    for sys_root in _system_roots():
        if resolved == sys_root or resolved.is_relative_to(sys_root):
            raise ValueError(f"{label} cannot target operating system directories.")

    if allowed_extensions is not None:
        normalized = {ext.lower() for ext in allowed_extensions}
        if resolved.suffix.lower() not in normalized:
            exts = ", ".join(sorted(normalized))
            raise ValueError(f"{label} must use an allowed file extension ({exts}).")

    return resolved
