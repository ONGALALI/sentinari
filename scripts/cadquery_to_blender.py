"""Blender-only importer for a Sentinari CadQuery artifact package.

Run with Blender's Python, for example:
  blender --background --python scripts/cadquery_to_blender.py -- \
    data/cadquery/pattern_257 animation.blend
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy  # type: ignore
from mathutils import Vector


def _args() -> tuple[Path, Path]:
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(args) != 2:
        raise SystemExit("Expected: <cad-package-directory> <output.blend>")
    return Path(args[0]).resolve(), Path(args[1]).resolve()


def main() -> None:
    package_dir, output_blend = _args()
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    objects = []
    for stl_path in sorted(package_dir.glob("*.stl")):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
        obj = bpy.context.object
        obj.name = stl_path.stem
        objects.append(obj)
    if not objects:
        raise SystemExit(f"No STL components found in {package_dir}")

    # A schematic sampling path makes the animation communicate function,
    # while remaining honest that the final fluid path still needs engineering
    # validation from the approved chamber and plumbing design.
    curve_data = bpy.data.curves.new("water_sampling_path", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 1.5
    curve_data.bevel_resolution = 3
    spline = curve_data.splines.new("POLY")
    spline.points.add(3)
    for point, co in zip(spline.points, [(-70, 0, 0, 1), (-35, 0, 0, 1), (0, 0, 0, 1), (45, 0, 0, 1)]):
        point.co = co
    water_path = bpy.data.objects.new("water_sampling_path_PROVISIONAL", curve_data)
    bpy.context.collection.objects.link(water_path)
    water_path["status"] = "schematic_provisional"
    water_path["description"] = "Water path from inlet through the sensor chamber to outlet"
    water_path.hide_viewport = True
    water_path.hide_render = True
    water_path.keyframe_insert(data_path="hide_viewport", frame=1)
    water_path.keyframe_insert(data_path="hide_render", frame=1)
    water_path.hide_viewport = False
    water_path.hide_render = False
    water_path.keyframe_insert(data_path="hide_viewport", frame=45)
    water_path.keyframe_insert(data_path="hide_render", frame=45)
    water_path.keyframe_insert(data_path="hide_viewport", frame=62)
    water_path.keyframe_insert(data_path="hide_render", frame=62)
    water_path.hide_viewport = True
    water_path.hide_render = True
    water_path.keyframe_insert(data_path="hide_viewport", frame=63)
    water_path.keyframe_insert(data_path="hide_render", frame=63)

    # Exploded-view animation: assembled at frame 1, exploded at frame 40,
    # returned to assembled at frame 80.
    for index, obj in enumerate(objects):
        obj["component_status"] = "provisional_envelope"
        origin = obj.location.copy()
        obj.location = origin
        obj.keyframe_insert(data_path="location", frame=1)
        offset = obj.matrix_world.to_quaternion() @ Vector((1, 0, 0))
        obj.location = origin + offset * ((index - len(objects) / 2) * obj.dimensions.x * 0.75)
        obj.keyframe_insert(data_path="location", frame=40)
        obj.location = origin
        obj.keyframe_insert(data_path="location", frame=80)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 80
    scene.render.fps = 24
    scene["animation_stages"] = "1-20 exploded view; 21-40 assembly; 41-62 water sampling and sensor sequence; 63-80 final assembled instrument"
    scene["engineering_status"] = "provisional conceptual animation"
    output_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_blend))


if __name__ == "__main__":
    main()
