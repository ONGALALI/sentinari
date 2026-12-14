"""Small, deterministic CadQuery bridge for Sentinari engineering artifacts.

This module deliberately consumes an engineering specification rather than
free-form report prose.  It produces editable CadQuery source, a STEP assembly,
component STEP/STL files, and a manifest suitable for linking from an R&D
report or handing to an animation tool.
"""

from __future__ import annotations

import json
import importlib
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .waterpurity_reference import load_waterpurity_reference
from .blueprint_library import list_blueprints


@dataclass(frozen=True)
class WaterDeviceSpec:
    """Initial Pattern 257 enclosure assumptions, in millimetres.

    These are provisional CAD inputs, not verified product requirements.
    Replace them with approved dimensions before prototype release.
    """

    width: float = 160.0
    depth: float = 90.0
    height: float = 45.0
    wall: float = 3.0
    lid_thickness: float = 3.0
    sensor_chamber_diameter: float = 34.0
    sensor_chamber_depth: float = 24.0
    pcb_width: float = 70.0
    pcb_depth: float = 45.0
    battery_width: float = 55.0
    battery_depth: float = 30.0
    battery_height: float = 12.0
    front_panel_thickness: float = 3.0
    display_width: float = 45.0
    display_height: float = 18.0
    probe_length: float = 55.0
    sensor_mount_diameter: float = 12.0
    carry_handle_clearance: float = 28.0
    bluetooth_module_width: float = 25.0
    bluetooth_module_depth: float = 18.0


def engineering_design_spec() -> dict[str, Any]:
    """Return the evidence-qualified Pattern 257 design specification.

    Requirements are intentionally separated from geometry.  Discovery may
    suggest these functions, but supplier drawings and engineering approval
    are still required before release.
    """
    return {
        "title": "Portable water-quality screening instrument",
        "design_status": "conceptual_provisional",
        "readiness_gate": "not_build_ready",
        "system_targets": {
            "form_factor": "hand-carried field instrument",
            "ingress_protection": {"target": "IP67", "status": "unverified"},
            "wireless": {"protocol": "Bluetooth Low Energy", "status": "candidate"},
            "power": {"mode": "rechargeable battery", "status": "candidate"},
            "operating_environment": {"target": "outdoor/wet field use", "status": "to be specified"},
            "manufacturing": {"pilot": "FDM/SLA prototype", "scale_path": "injection moulding candidate"},
        },
        "stage_gates": [
            {"gate": "G0", "name": "System architecture and PRD", "status": "in_progress", "exit_criteria": ["requirements baselined", "power and sensor interfaces identified", "risk register opened"]},
            {"gate": "G1", "name": "Breadboard and ECAD", "status": "not_started", "exit_criteria": ["sensor signals demonstrated", "power budget measured", "KiCad schematic and preliminary PCB reviewed"]},
            {"gate": "G2", "name": "Parametric MCAD", "status": "provisional", "exit_criteria": ["approved PCB STEP aligned", "service interfaces defined", "seals, probe ports, and mounting features reviewed"]},
            {"gate": "G3", "name": "DFM and verification", "status": "not_started", "exit_criteria": ["prototype test passed", "leak/ingress test passed", "calibration and environmental tests passed", "manufacturing review signed"]},
        ],
        "requirements": [
            {"id": "REQ-001", "name": "Hand-carried operation", "status": "assumed", "verification": "ergonomic review and field trial"},
            {"id": "REQ-002", "name": "pH measurement", "status": "functional_target", "verification": "calibration and reference-sample test"},
            {"id": "REQ-003", "name": "Conductivity measurement", "status": "functional_target", "verification": "calibration and reference-sample test"},
            {"id": "REQ-004", "name": "Turbidity measurement", "status": "functional_target", "verification": "calibration and reference-sample test"},
            {"id": "REQ-005", "name": "Bluetooth connectivity", "status": "assumed", "verification": "range, pairing, security, and data-transfer test"},
            {"id": "REQ-006", "name": "Battery operation and charging", "status": "assumed", "verification": "electrical, thermal, and battery safety review"},
            {"id": "REQ-007", "name": "Serviceable sensor chamber", "status": "design_intent", "verification": "leak, cleanability, and service review"},
        ],
        "components": [
            {"id": "CMP-01", "name": "Outer enclosure", "role": "protective housing"},
            {"id": "CMP-02", "name": "Removable front panel", "role": "service and user interface access"},
            {"id": "CMP-03", "name": "Sensor chamber", "role": "controlled water sampling volume"},
            {"id": "CMP-04", "name": "pH probe assembly", "role": "pH sensing envelope"},
            {"id": "CMP-05", "name": "Conductivity sensor assembly", "role": "conductivity sensing envelope"},
            {"id": "CMP-06", "name": "Turbidity measurement assembly", "role": "optical turbidity sensing envelope"},
            {"id": "CMP-07", "name": "Circuit board and processor", "role": "measurement and control electronics"},
            {"id": "CMP-08", "name": "Battery and charging assembly", "role": "portable power"},
            {"id": "CMP-09", "name": "Display and control buttons", "role": "local user interface"},
        ],
        "missing_evidence": [
            "Approved sensor part numbers and supplier drawings",
            "PCB schematic, board outline, connectors, and mounting holes",
            "Battery chemistry, capacity, charger, protection, and certification requirements",
            "Bluetooth module, antenna keep-out, protocol, and security requirements",
            "Water path, seals, materials, flow rate, cleaning, and ingress protection target",
            "Manufacturing process, tolerances, fasteners, and service strategy",
        ],
    }


def validate_spec(spec: WaterDeviceSpec) -> None:
    values = asdict(spec)
    if any(float(value) <= 0 for value in values.values()):
        raise ValueError("All CAD dimensions must be positive")
    if spec.wall * 2 >= min(spec.width, spec.depth, spec.height):
        raise ValueError("Wall thickness leaves no usable enclosure volume")
    if spec.sensor_chamber_diameter >= min(spec.width, spec.depth):
        raise ValueError("Sensor chamber is too large for the enclosure")
    if spec.pcb_width + 2 * spec.wall > spec.width or spec.pcb_depth + 2 * spec.wall > spec.depth:
        raise ValueError("PCB footprint does not fit inside the enclosure")
    if spec.battery_width + 2 * spec.wall > spec.width or spec.battery_depth + 2 * spec.wall > spec.depth:
        raise ValueError("Battery footprint does not fit inside the enclosure")
    if spec.display_width > spec.width or spec.display_height > spec.height:
        raise ValueError("Display envelope does not fit the front panel")


def _build_components(spec: WaterDeviceSpec) -> dict[str, Any]:
    # Lazy import keeps the rest of Sentinari importable when CAD is optional.
    cq = _import_cadquery()

    outer = cq.Workplane("XY").box(spec.width, spec.depth, spec.height)
    inner = (
        cq.Workplane("XY")
        .box(spec.width - 2 * spec.wall, spec.depth - 2 * spec.wall, spec.height - spec.wall)
        .translate((0, 0, spec.wall / 2))
    )
    enclosure = outer.cut(inner)
    lid = cq.Workplane("XY").box(spec.width, spec.depth, spec.lid_thickness).translate(
        (0, 0, spec.height / 2 + spec.lid_thickness / 2)
    )
    chamber = (
        cq.Workplane("XY")
        .circle(spec.sensor_chamber_diameter / 2)
        .extrude(spec.sensor_chamber_depth)
        .translate((spec.width / 2 - spec.sensor_chamber_diameter, 0, -spec.height / 2 + spec.wall))
    )
    front_panel = cq.Workplane("XY").box(spec.width - 2 * spec.wall, spec.front_panel_thickness, spec.height - 2 * spec.wall).translate(
        (0, -spec.depth / 2 + spec.front_panel_thickness / 2, 0)
    )
    pcb = cq.Workplane("XY").box(spec.pcb_width, spec.pcb_depth, 1.6).translate(
        (-spec.width / 2 + spec.wall + spec.pcb_width / 2, 0, -spec.height / 2 + spec.wall + 0.8)
    )
    battery = cq.Workplane("XY").box(spec.battery_width, spec.battery_depth, spec.battery_height).translate(
        (spec.width / 2 - spec.wall - spec.battery_width / 2, 0, -spec.height / 2 + spec.wall + spec.battery_height / 2)
    )
    probe = cq.Workplane("XY").cylinder(spec.probe_length, spec.sensor_mount_diameter / 2).translate(
        (spec.width / 2 - spec.sensor_chamber_diameter / 2, 0, -spec.height / 2 + spec.wall + spec.probe_length / 2)
    )
    conductivity = cq.Workplane("XY").box(18, 10, 26).translate((spec.width / 2 - 24, 0, 0))
    turbidity = cq.Workplane("XY").box(22, 18, 22).translate((spec.width / 2 - 24, 20, 0))
    bluetooth = cq.Workplane("XY").box(spec.bluetooth_module_width, spec.bluetooth_module_depth, 3).translate(
        (-spec.width / 2 + spec.wall + spec.bluetooth_module_width / 2, -spec.depth / 2 + 18, 5)
    )
    display = cq.Workplane("XY").box(spec.display_width, 2, spec.display_height).translate((0, -spec.depth / 2 - 1, 7))
    buttons = cq.Workplane("XY").circle(3).extrude(3).translate((spec.display_width / 2 + 12, -spec.depth / 2 - 1, 7))
    return {
        "enclosure": enclosure, "front_panel": front_panel, "lid": lid,
        "sensor_chamber": chamber, "ph_probe_assembly": probe,
        "conductivity_sensor_assembly": conductivity, "turbidity_measurement_assembly": turbidity,
        "pcb_processor": pcb, "battery_charging_assembly": battery,
        "display_and_control_buttons": display.union(buttons), "bluetooth_module": bluetooth,
    }


def _import_cadquery() -> Any:
    """Import the editable install even though the checkout is named cadquery.

    Running Sentinari from its repository puts ``D:\\sentinari`` on
    ``sys.path``.  That makes ``D:\\sentinari\\cadquery`` look like a
    namespace package before the actual editable install is considered.
    """

    existing = sys.modules.get("cadquery")
    if existing is not None and getattr(existing, "__file__", None):
        return existing
    repo_root = Path(__file__).resolve().parents[1]
    original_path = list(sys.path)
    try:
        sys.modules.pop("cadquery", None)
        sys.path[:] = [item for item in sys.path if Path(item or ".").resolve() != repo_root]
        module = importlib.import_module("cadquery")
        if not getattr(module, "__file__", None):
            raise ImportError("CadQuery checkout shadowed the installed package")
        return module
    finally:
        sys.path[:] = original_path


def generate_pattern_257(
    output_dir: str | Path,
    spec: WaterDeviceSpec | None = None,
    *,
    pattern_id: int = 257,
) -> dict[str, Any]:
    """Generate the provisional Pattern 257 CAD package and return its manifest."""

    spec = spec or WaterDeviceSpec()
    validate_spec(spec)
    cq = _import_cadquery()
    Assembly, exporters = cq.Assembly, cq.exporters

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    components = _build_components(spec)
    assembly = Assembly(name="sentinari_pattern_257")
    manifest_components: list[dict[str, str]] = []
    for name, shape in components.items():
        step_path = out / f"{name}.step"
        stl_path = out / f"{name}.stl"
        exporters.export(shape, str(step_path))
        exporters.export(shape, str(stl_path))
        assembly.add(shape, name=name)
        manifest_components.append({"name": name, "step": step_path.name, "stl": stl_path.name})
    assembly_path = out / "pattern_257_assembly.step"
    assembly.save(str(assembly_path), exportType="STEP")
    manifest = {
        "pattern_id": int(pattern_id),
        "status": "provisional_cad_only",
        "units": "mm",
        "spec": asdict(spec),
        "engineering_design_spec": engineering_design_spec(),
        "prototype_reference": load_waterpurity_reference(),
        "blueprint_references": list_blueprints(),
        "components": manifest_components,
        "assembly_step": assembly_path.name,
        "limitations": [
            "Dimensions are provisional and require engineering approval.",
            "No sensor, sealing, structural, thermal, electrical, or manufacturing validation is implied.",
            "Sensor, PCB, battery, Bluetooth, display, and button geometry are envelope placeholders until source specifications are supplied.",
        ],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    target = root / "data" / "cadquery" / "pattern_257"
    print(json.dumps(generate_pattern_257(target), indent=2))
