"""Non-blocking CAD job runner for the Sentinari API."""

from __future__ import annotations

import json
import os
import subprocess
import threading
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .cadquery_pipeline import generate_pattern_257

ROOT = Path(__file__).resolve().parents[1]
JOB_ROOT = ROOT / "data" / "cadquery" / "jobs"
JOB_ROOT.mkdir(parents=True, exist_ok=True)
_LOCK = threading.Lock()
_JOBS: dict[str, dict[str, Any]] = {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def start_cadquery_job(pattern_id: int) -> dict[str, Any]:
    job_id = uuid.uuid4().hex
    output_dir = ROOT / "data" / "cadquery" / f"pattern_{int(pattern_id)}"
    job = {
        "job_id": job_id,
        "pattern_id": int(pattern_id),
        "status": "queued",
        "created_at": _now(),
        "output_dir": str(output_dir),
    }
    with _LOCK:
        _JOBS[job_id] = job
    thread = threading.Thread(target=_run, args=(job_id,), name=f"cadquery-{pattern_id}-{job_id[:8]}", daemon=True)
    thread.start()
    return dict(job)


def get_cadquery_job(job_id: str) -> dict[str, Any] | None:
    with _LOCK:
        job = _JOBS.get(job_id)
    if job:
        return dict(job)
    return None


def latest_cadquery_job(pattern_id: int) -> dict[str, Any] | None:
    with _LOCK:
        jobs = [j for j in _JOBS.values() if j["pattern_id"] == int(pattern_id)]
    return dict(max(jobs, key=lambda j: j["created_at"])) if jobs else None


def cadquery_output_dir(pattern_id: int) -> Path:
    return ROOT / "data" / "cadquery" / f"pattern_{int(pattern_id)}"


def _run(job_id: str) -> None:
    with _LOCK:
        job = _JOBS[job_id]
        job.update({"status": "running", "started_at": _now()})
    try:
        pattern_id = int(job["pattern_id"])
        manifest = generate_pattern_257(cadquery_output_dir(pattern_id), pattern_id=pattern_id)
        with _LOCK:
            job.update({"status": "completed", "completed_at": _now(), "manifest": manifest})
    except Exception as ex:
        with _LOCK:
            job.update({"status": "failed", "completed_at": _now(), "error": str(ex), "traceback": traceback.format_exc()})


def read_manifest(pattern_id: int) -> dict[str, Any] | None:
    path = cadquery_output_dir(pattern_id) / "manifest.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def open_blender_animation(pattern_id: int) -> dict[str, Any]:
    """Open the local portable Blender GUI with the generated animation file."""
    blend_path = cadquery_output_dir(int(pattern_id)) / "pattern_257_exploded.blend"
    blender_path = ROOT / "blender" / "blender.exe"
    if not blender_path.is_file():
        raise FileNotFoundError(f"Portable Blender was not found at {blender_path}")
    if not blend_path.is_file():
        raise FileNotFoundError(f"Blender animation was not found at {blend_path}")
    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    process = subprocess.Popen(
        [str(blender_path), str(blend_path)],
        cwd=str(blender_path.parent),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    return {"pid": process.pid, "blender": str(blender_path), "file": str(blend_path)}
