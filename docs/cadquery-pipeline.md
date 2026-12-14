# Sentinari CadQuery pipeline

CadQuery is installed into Sentinari's existing `.venv` as an editable package
from `D:\sentinari\cadquery`. The local source checkout is intentionally kept
separate from the report renderer.

## Smoke test

```powershell
.\.venv\Scripts\python.exe -m app.cadquery_pipeline
```

This creates a provisional Pattern 257 package under
`data/cadquery/pattern_257/` containing:

- `pattern_257_assembly.step` for CAD inspection;
- one STEP and STL file per component for downstream animation/export;
- `manifest.json` containing the dimensions and limitations.

`app/cadquery_pipeline.py` accepts a typed `WaterDeviceSpec`, validates the
dimensions, and then builds the geometry. It does not treat report prose or an
LLM-generated drawing as an engineering specification.

## Report boundary

`rd_paper.py` currently contains the legacy theoretical/OpenSCAD workbench. The
new CadQuery bridge is deliberately independent until a report route and a
reviewed engineering-specification schema are agreed. The generated manifest is
the hand-off contract for that future report link and for a Blender/build-video
export step.

All dimensions shipped in the smoke test are provisional CAD assumptions, not
validated product requirements.

## Optional Blender animation

The portable Blender installation at `D:\sentinari\blender` is supported. Run:

```powershell
.\scripts\run_pattern_257_blender.bat
```

The resulting `data/cadquery/pattern_257/pattern_257_exploded.blend` contains
five imported components and an 80-frame assembled/exploded/assembled motion.
This is a presentation animation, not evidence of device operation.

## Technical manual

When a CAD manifest exists, the R&D report shows links for the cached technical
manual PDF and the Blender animation. The manual is generated on first request
at `/api/patterns/<pattern_id>/technical-manual.pdf` and saved beside the CAD
artifacts as `technical_manual.pdf`. If no device package exists, those links
are omitted from the report.
