"""Local GitHub prototype/blueprint library for Pattern Discovery."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


_REPO_RE = re.compile(r"^https?://github\.com/([^/]+)/([^/#?]+?)(?:\.git)?/?$", re.I)
_EVIDENCE_EXTENSIONS = {".md", ".txt", ".pdf", ".stl", ".step", ".stp", ".iges", ".igs", ".kicad_pcb", ".kicad_sch", ".cpp", ".h", ".py", ".ino", ".json", ".csv", ".png", ".jpg", ".jpeg", ".svg"}
_KNOWN_URLS = {
    "waterpurity": "https://github.com/KAVIRAJec/Smart-Water-Quaity-Measurement-Kit",
    "esp-waterqualitymonitoring": "https://github.com/sau-rabh-7/ESP-WaterQualityMonitoring",
    "smart-water-quality-monitoring-system": "https://github.com/irhmaan/-Smart-Water-Quality-Monitoring-System",
}


def _root() -> Path:
    return Path(__file__).resolve().parents[1] / "Device"


def _repo_identity(url: str) -> tuple[str, str]:
    match = _REPO_RE.match(str(url or "").strip())
    if not match:
        raise ValueError("Only a direct public GitHub repository URL is supported.")
    owner, repo = match.group(1), match.group(2)
    if repo in {"", ".", ".."}:
        raise ValueError("GitHub repository name is missing.")
    return owner, repo


def _repo_summary(path: Path, *, source_url: str = "") -> dict[str, Any]:
    files = [p for p in path.rglob("*") if p.is_file() and ".git" not in p.parts]
    evidence = [p for p in files if p.suffix.lower() in _EVIDENCE_EXTENSIONS or p.name.lower().startswith("readme")]
    return {
        "name": path.name,
        "path": str(path),
        "source_url": source_url,
        "status": "reference_only",
        "file_count": len(files),
        "evidence_file_count": len(evidence),
        "has_readme": any(p.name.lower().startswith("readme") for p in files),
        "cad_files": sum(p.suffix.lower() in {".stl", ".step", ".stp", ".iges", ".igs"} for p in files),
        "pcb_files": sum(p.suffix.lower() in {".kicad_pcb", ".kicad_sch"} for p in files),
        "source_files": sum(p.suffix.lower() in {".cpp", ".h", ".py", ".ino"} for p in files),
    }


def list_blueprints() -> list[dict[str, Any]]:
    root = _root()
    if not root.exists():
        return []
    result: list[dict[str, Any]] = []
    for path in sorted(root.iterdir()):
        if path.is_dir() and path.name not in {".git", "blueprints"}:
            result.append(_repo_summary(path, source_url=_KNOWN_URLS.get(path.name, "")))
    nested = root / "blueprints"
    if nested.exists():
        for path in sorted(nested.iterdir()):
            if path.is_dir() and path.name != ".git":
                result.append(_repo_summary(path, source_url=_KNOWN_URLS.get(path.name, "")))
    return result


def clone_blueprint(repo_url: str, name: str = "") -> dict[str, Any]:
    owner, repo = _repo_identity(repo_url)
    root = _root() / "blueprints"
    root.mkdir(parents=True, exist_ok=True)
    target_name = re.sub(r"[^a-z0-9._-]+", "-", (name or repo).lower()).strip(".-") or repo.lower()
    target = (root / target_name).resolve()
    if root.resolve() not in target.parents:
        raise ValueError("Invalid blueprint target name.")
    if target.exists() and (target / ".git").exists():
        result = subprocess.run(["git", "-C", str(target), "pull", "--ff-only"], capture_output=True, text=True, timeout=180)
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "Git pull failed")[-1000:])
        summary = _repo_summary(target, source_url=f"https://github.com/{owner}/{repo}")
        summary["action"] = "updated"
        return summary
    if target.exists():
        raise ValueError(f"Blueprint folder already exists and is not a Git repository: {target.name}")
    result = subprocess.run(["git", "clone", "--depth", "1", repo_url, str(target)], capture_output=True, text=True, timeout=180)
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "Git clone failed")[-1000:])
    summary = _repo_summary(target, source_url=f"https://github.com/{owner}/{repo}")
    summary["action"] = "cloned"
    return summary
