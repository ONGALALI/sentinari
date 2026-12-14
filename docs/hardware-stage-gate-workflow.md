# Sentinari Hardware Stage-Gate Workflow

This workflow is the reusable engineering path for Pattern 257 and future
devices. Gemma may draft calculations, firmware, requirements, KiCad/SKiDL
artifacts, and CadQuery geometry, but each gate requires human review and
recorded evidence before the next maturity level is claimed.

## G0 — System architecture and PRD

Define intended use, hand-carried constraints, sensor accuracy, power budget,
BLE/Wi-Fi protocol, environmental limits, target ingress protection, service
concept, risk register, and acceptance tests. `IP67` is a target until an
actual ingress test passes.

## G1 — Breadboard and ECAD

Validate sensors and signal conditioning on development hardware. Record ADC
range, calibration, noise, warm-up time, battery runtime, charging behaviour,
and communications. Then create the KiCad schematic, PCB layout, BOM, and
preliminary design review. Export a PCB STEP model for mechanical alignment.

## G2 — Parametric MCAD

Use the approved PCB STEP and supplier sensor models as inputs to CadQuery or
Build123d. Generate enclosure, panel, probe ports, cable paths, mounting
bosses, USB-C access, O-ring glands, inserts, and service clearances from
parameters. Keep prototype geometry suitable for FDM/SLA while retaining a
production path with uniform walls, draft, ribs, and mouldable features.

## G3 — DFM and verification

Run fit, leak/ingress, drop, temperature, battery, EMC, calibration, sensor
repeatability, and service tests. Release only after the evidence is attached
to the specification and the CAD, BOM, firmware, and manual revisions agree.

## Reference guidance

- TI's *Analog Engineer's Pocket Reference* supports analog, ADC, sensor, and
  power calculations.
- Parker's *O-Ring Handbook* supports seal selection and gland design.
- Protolabs mouldability guidance supports wall thickness, ribs, and draft.
- KiCad documentation and the PCB supplier's rules should govern ECAD release.

