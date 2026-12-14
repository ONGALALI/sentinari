"""Deterministic technical-manual PDF generation from approved artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .text_pdf import build_pdf_bytes


def build_technical_manual_bytes(
    *,
    pattern_id: int,
    title: str,
    manifest: dict[str, Any],
) -> bytes:
    """Build a conservative, evidence-qualified manual from CAD metadata."""
    spec = manifest.get("spec") or {}
    design = manifest.get("engineering_design_spec") or {}
    reference = manifest.get("prototype_reference") or {}
    blueprint_refs = manifest.get("blueprint_references") or []
    components = manifest.get("components") or []
    lines = [
        "SENTINARI ENGINEERING DEVELOPMENT MANUAL",
        str(title or f"Pattern {pattern_id}"),
        "",
        f"Pattern ID: {int(pattern_id)}",
        "Document status: PROVISIONAL DEVELOPMENT DOCUMENT",
        "Revision: 0.1",
        "",
        "IMPORTANT STATUS NOTICE",
        "This manual describes a provisional CAD development package. It is not a certified operating manual and does not establish safety, manufacturing, electrical, sealing, sensor, structural, or regulatory compliance.",
        "All dimensions and component placements require engineering review before manufacture or physical operation.",
        "",
        "1. PURPOSE AND SCOPE",
        "The package documents the current editable CAD concept and its intended assembly structure. It supports design review, visual inspection, and animation preparation.",
        "",
        "2. CAD PACKAGE CONTENTS",
        f"Assembly file: {manifest.get('assembly_step') or 'Not available'}",
        f"Units: {manifest.get('units') or 'Not specified'}",
        "",
        "Components:",
    ]
    for index, item in enumerate(components, start=1):
        lines.append(f"  {index}. {item.get('name', 'Unnamed')}: STEP={item.get('step', '')}; STL={item.get('stl', '')}")
    lines.extend([
        "",
        "3. PROVISIONAL DESIGN SPECIFICATION",
        f"Design intent: {design.get('title', 'Not specified')}",
        f"Readiness gate: {design.get('readiness_gate', 'Not specified')}",
        "",
        "Functional requirements:",
    ])
    for req in design.get("requirements") or []:
        lines.append(f"  {req.get('id', '')} {req.get('name', '')} [{req.get('status', 'unclassified')}] — verify by {req.get('verification', 'engineering review')}")
    lines.extend(["", "System targets (not yet verified):"])
    for key, value in (design.get("system_targets") or {}).items():
        details = "; ".join(f"{k}={v}" for k, v in value.items()) if isinstance(value, dict) else str(value)
        lines.append(f"  {key.replace('_', ' ').title()}: {details}")
    lines.extend(["", "Stage-gate status:"])
    for gate in design.get("stage_gates") or []:
        lines.append(f"  {gate.get('gate', '')} {gate.get('name', '')} [{gate.get('status', 'unclassified')}]")
        for criterion in gate.get("exit_criteria") or []:
            lines.append(f"    - {criterion}")
    lines.extend(["", "Component architecture:"])
    for item in design.get("components") or []:
        lines.append(f"  {item.get('id', '')} {item.get('name', '')}: {item.get('role', '')}")
    lines.extend(["", "Evidence still required before build release:"])
    for item in design.get("missing_evidence") or []:
        lines.append(f"- {item}")
    lines.extend(["", "Geometry parameters:"])
    for key, value in spec.items():
        lines.append(f"  {key.replace('_', ' ').title()}: {value} {manifest.get('units', '')}".rstrip())
    lines.extend([
        "",
        "4. ASSEMBLY OVERVIEW",
        "1. Exploded view: enclosure, front panel, lid, chamber, sensor assemblies, electronics, power, and user interface.",
        "2. Sampling path: water enters the sensor chamber and is presented to the pH, conductivity, and turbidity sensing envelopes.",
        "3. Measurement sequence: processor activates sensors, acquires readings, applies calibration, and presents results locally or through Bluetooth.",
        "4. Service path: front panel and sensor chamber are intended to support inspection and replacement, subject to detailed sealing and fastener design.",
        "5. Do not manufacture or operate the device until the design review is signed off.",
        "",
        "5. REFERENCE PROTOTYPE EVIDENCE",
        f"Reference status: {reference.get('status', 'not available')}",
        f"Repository: {reference.get('repository', 'not available')}",
        "The cloned prototype is candidate design evidence only. Its code, CAD, PCB, and images require technical review before adoption.",
        f"Local blueprint library entries available for review: {len(blueprint_refs)}",
        "",
        "6. REVIEW AND VERIFICATION CHECKLIST",
        "[ ] Requirements and dimensions approved",
        "[ ] Component datasheets and interfaces confirmed",
        "[ ] Materials and manufacturing process selected",
        "[ ] Mechanical fit and tolerance analysis completed",
        "[ ] Electrical, thermal, sealing, and environmental review completed",
        "[ ] Sensor calibration and measurement validation completed",
        "[ ] Prototype test plan and acceptance criteria approved",
        "[ ] Regulatory and safety review completed where applicable",
        "",
        "7. LIMITATIONS",
    ])
    for limitation in manifest.get("limitations") or ["No limitations were recorded."]:
        lines.append(f"- {limitation}")
    lines.extend([
        "",
        "8. RELEASE RECORD",
        "Generated by Sentinari's deterministic technical-manual renderer from the associated CAD manifest.",
        "This document must be revised when the engineering specification, CAD geometry, components, or verification status changes.",
    ])
    return build_pdf_bytes("\n".join(lines), title=f"Technical Manual — {title}"[:110])


def cached_manual_path(output_dir: str | Path) -> Path:
    return Path(output_dir) / "technical_manual.pdf"


def write_cached_manual(
    *,
    output_dir: str | Path,
    pattern_id: int,
    title: str,
    manifest: dict[str, Any],
) -> Path:
    path = cached_manual_path(output_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(build_technical_manual_bytes(pattern_id=pattern_id, title=title, manifest=manifest))
    return path
