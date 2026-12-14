"""On-demand Gemma 4 vision worker for engineering image review.

Uses the already installed llama.cpp server and matching mmproj. The worker
is intentionally separate from the normal text gateway so image analysis does
not make every R&D report slower.
"""

from __future__ import annotations

import base64
import os
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import requests


ROOT = Path(__file__).resolve().parents[1]
SERVER = Path(os.environ.get("SENTINARI_VISION_LLAMA_SERVER", str(ROOT / "llama_server" / "llama-server.exe")))
MODEL = Path(os.environ.get("SENTINARI_VISION_MODEL", str(ROOT / "Gemma" / "gemma-4-26B-A4B-it-qat-q4_0-gguf" / "gemma-4-26B_q4_0-it.gguf")))
MMPROJ = Path(os.environ.get("SENTINARI_VISION_MMPROJ", str(ROOT / "Gemma" / "gemma-4-26B-A4B-it-qat-q4_0-gguf" / "gemma-4-26B-it-mmproj.gguf")))
HOST = os.environ.get("SENTINARI_VISION_HOST", "127.0.0.1")
PORT = int(os.environ.get("SENTINARI_VISION_PORT", "8103"))
GPU_LAYERS = os.environ.get("SENTINARI_VISION_NGL", "99")
CTX = os.environ.get("SENTINARI_VISION_CTX", "8192")
UBATCH = os.environ.get("SENTINARI_VISION_UBATCH", "1024")
LOG_DIR = ROOT / "data" / "vision"
LOG_PATH = LOG_DIR / "llama-server-vision.log"


class GemmaVisionManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._log = None
        self._error = ""

    @property
    def base_url(self) -> str:
        return f"http://{HOST}:{PORT}/v1"

    def healthy(self) -> bool:
        try:
            response = requests.get(f"http://{HOST}:{PORT}/health", timeout=2, proxies={"http": None, "https": None})
            return response.status_code == 200 and response.json().get("status") == "ok"
        except Exception:
            return False

    def status(self) -> dict[str, Any]:
        running = self._proc is not None and self._proc.poll() is None
        return {
            "status": "ready" if self.healthy() else ("starting" if running else "stopped"),
            "server_exists": SERVER.is_file(),
            "model_exists": MODEL.is_file(),
            "mmproj_exists": MMPROJ.is_file(),
            "server_path": str(SERVER),
            "model_path": str(MODEL),
            "mmproj_path": str(MMPROJ),
            "base_url": self.base_url,
            "port": PORT,
            "log_path": str(LOG_PATH),
            "error": self._error,
        }

    def start(self, timeout_seconds: int = 180) -> dict[str, Any]:
        if self.healthy():
            return self.status()
        with self._lock:
            if self.healthy():
                return self.status()
            missing = [str(path) for path in (SERVER, MODEL, MMPROJ) if not path.is_file()]
            if missing:
                self._error = "Missing vision runtime files: " + ", ".join(missing)
                raise FileNotFoundError(self._error)
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            self._log = open(LOG_PATH, "ab")
            command = [
                str(SERVER), "-m", str(MODEL), "--mmproj", str(MMPROJ),
                "--host", HOST, "--port", str(PORT), "-ngl", str(GPU_LAYERS),
                "-c", str(CTX), "-ub", str(UBATCH), "-fa", "on",
                "-ctk", "q8_0", "-ctv", "q8_0", "--reasoning", "off",
            ]
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            self._proc = subprocess.Popen(command, cwd=str(SERVER.parent), stdout=self._log, stderr=subprocess.STDOUT, creationflags=flags)
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            if self.healthy():
                self._error = ""
                return self.status()
            if self._proc is not None and self._proc.poll() is not None:
                self._error = f"llama-server exited with code {self._proc.returncode}; see {LOG_PATH}"
                raise RuntimeError(self._error)
            time.sleep(2)
        self._error = f"Timed out starting Gemma vision server; see {LOG_PATH}"
        raise TimeoutError(self._error)

    def stop(self) -> bool:
        with self._lock:
            if self._proc is None:
                return False
            try:
                self._proc.terminate()
                self._proc.wait(timeout=10)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None
            if self._log is not None:
                self._log.close()
                self._log = None
            return True

    def review_image(self, image_bytes: bytes, media_type: str, prompt: str) -> dict[str, Any]:
        if not self.healthy():
            self.start()
        encoded = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "model": MODEL.stem,
            "temperature": 0.0,
            "max_tokens": 900,
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{encoded}"}},
                {"type": "text", "text": prompt},
            ]}],
        }
        response = requests.post(f"{self.base_url}/chat/completions", json=payload, timeout=300, proxies={"http": None, "https": None})
        response.raise_for_status()
        data = response.json()
        message = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return {"ok": True, "model": MODEL.stem, "response": message, "status": "observation_only"}


gemma_vision = GemmaVisionManager()
