"""Permission-gated lightweight file workspace for Gemma-assisted editing."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any


ROOT = Path(os.environ.get("SENTINARI_IDE_ROOT", str(Path(__file__).resolve().parents[1]))).resolve()
IGNORED = {".git", ".venv", "__pycache__", "node_modules", "data", "logs", "dist", "build"}
TEXT_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".md", ".json", ".yaml", ".yml", ".toml", ".txt", ".bat", ".ps1", ".sql", ".java", ".cpp", ".h", ".ino", ".kicad_pro", ".kicad_sch", ".kicad_pcb"}


def _safe_path(relative: str) -> Path:
    candidate = (ROOT / str(relative or "").replace("/", os.sep)).resolve()
    if ROOT != candidate and ROOT not in candidate.parents:
        raise ValueError("Path is outside the approved Sentinari workspace.")
    if any(part in IGNORED for part in candidate.relative_to(ROOT).parts):
        raise ValueError("This workspace area is protected from IDE access.")
    return candidate


def list_tree(max_items: int = 1000) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(ROOT.rglob("*")):
        if len(rows) >= max_items:
            break
        rel = path.relative_to(ROOT)
        if any(part in IGNORED for part in rel.parts):
            continue
        if path.is_dir():
            rows.append({"path": rel.as_posix(), "kind": "directory"})
        elif path.suffix.lower() in TEXT_EXTENSIONS and path.stat().st_size <= 2_000_000:
            rows.append({"path": rel.as_posix(), "kind": "file", "bytes": path.stat().st_size})
    return rows


def read_file(relative: str, max_chars: int = 250_000) -> dict[str, Any]:
    path = _safe_path(relative)
    if not path.is_file() or path.suffix.lower() not in TEXT_EXTENSIONS:
        raise ValueError("Only approved text/code files can be read.")
    content = path.read_text(encoding="utf-8", errors="replace")
    return {"path": path.relative_to(ROOT).as_posix(), "content": content[:max_chars], "truncated": len(content) > max_chars, "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest()}


def apply_file(relative: str, expected_sha256: str, content: str) -> dict[str, Any]:
    path = _safe_path(relative)
    current = read_file(relative)
    if current["sha256"] != expected_sha256:
        raise ValueError("File changed since the proposal was created; review it again before applying.")
    if len(content) > 2_000_000:
        raise ValueError("Proposed file exceeds the 2 MB safety limit.")
    path.write_text(content, encoding="utf-8", newline="")
    return read_file(relative)
