"""Reference adapter for the cloned Smart Water Quality prototype.

The repository is treated as design evidence and a source of candidate
interfaces, not as an automatically approved product design.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def load_waterpurity_reference(repo_dir: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_dir or Path(__file__).resolve().parents[1] / "Device" / "waterpurity")
    if not root.exists():
        return {"available": False, "status": "not_cloned"}
    files = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    def has(fragment: str) -> bool:
        return any(fragment.lower() in name.lower() for name in files)
    return {
        "available": True,
        "repository": "KAVIRAJec/Smart-Water-Quaity-Measurement-Kit",
        "local_path": str(root),
        "status": "reference_only",
        "license_claimed_by_readme": "MIT; verify repository history before redistribution",
        "evidence": [
            {"source": "README.md", "supports": "pH, ORP, TDS, turbidity, Raspberry Pi 4, Nextion display, mobile application", "confidence": "reported"},
            {"source": "PCB Module/Module.kicad_sch", "supports": "candidate PCB/schematic architecture", "confidence": "candidate"},
            {"source": "PCB Module/Module.kicad_pcb", "supports": "candidate PCB layout", "confidence": "candidate"},
            {"source": "Raspberry pi code/full final code.py", "supports": "candidate ADC channels and calibration examples", "confidence": "prototype_code"},
            {"source": "3D Designing/*.STL", "supports": "candidate sensor housing geometry", "confidence": "visual_reference"},
        ],
        "detected_assets": {
            "pcb_schematic": has("Module.kicad_sch"),
            "pcb_layout": has("Module.kicad_pcb"),
            "cad_stl": has(".STL"),
            "sensor_code": has("full final code.py"),
            "mobile_app": has("Mobile Application"),
        },
        "integration_notes": [
            "Prototype code mentions pH, ORP, TDS, and turbidity; it does not establish calibrated production performance.",
            "The source uses a Raspberry Pi and Nextion display, which are candidate architecture inputs for Pattern 257.",
            "Bluetooth, battery safety, sealing, sensor dimensions, and manufacturing tolerances still require explicit evidence.",
        ],
    }
