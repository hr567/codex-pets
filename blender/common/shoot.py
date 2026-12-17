"""Background Blender worker. It only reads the open project, never resaves it."""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector


def audit(scene):
    rigs = [ob for ob in scene.objects if ob.type == "ARMATURE"]
    # Factory startup registers the built-in grease pencil brushes even in an empty scene.
    brushes = Path(bpy.utils.system_resource("DATAFILES")) / "assets" / "brushes"
    external = [p for p in bpy.utils.blend_paths(absolute=True, packed=False)
                if not Path(p).is_relative_to(brushes)]
    # A generated image or an internal render result does not need an external file.
    missing = [im.name for im in bpy.data.images
               if im.source == "FILE" and im.filepath and not im.packed_file]
    report = {
        "version": bpy.app.version_string,
        "fps": scene.render.fps / scene.render.fps_base,
        "meshes": len(bpy.data.meshes),
        "vertices": sum(len(m.vertices) for m in bpy.data.meshes),
        "curves": len(bpy.data.curves) + len(bpy.data.hair_curves),
        "materials": len(bpy.data.materials),
        "rigs": {ob.name: len(ob.data.bones) for ob in rigs},
        "actions": [a.name for a in bpy.data.actions],
        "external": external, "unpacked_images": missing,
        "camera": scene.camera.name if scene.camera else None,
    }
    if not rigs or not report["meshes"] or not report["actions"] or report["fps"] != 30:
        raise ValueError(f"Expected an animated 30 fps rig with real geometry: {report}")
    if not scene.camera or scene.camera.data.type != "ORTHO":
        raise ValueError("A default orthographic portrait camera is required")
    if missing or bpy.data.libraries or external:
        raise ValueError(f"Pack all external files in the blend before rendering: {report}")
    return report


def running_camera(scene, heading, camera):
    # The animal looks along -Y. Project each diagonal at 45 degrees on screen,
    # compensating for the foreshortening due to the elevated camera.
    target = Vector(scene["run_target"])
    tilt = scene.get("run_side", 12) if heading % 180 == 90 else scene.get("run_pitch", 48)
    pitch = math.radians(tilt)
    h = math.radians(heading)
    az = math.atan2(math.sin(h) * math.sin(pitch), math.cos(h))
    if heading % 180 == 90:
        # Slightly reveal the face on rigs with long sidelocks.
        az += math.copysign(math.radians(scene.get("run_reveal", 0)), az)
    offset = Vector((-math.sin(az) * math.cos(pitch), math.cos(az) * math.cos(pitch),
                     math.sin(pitch)))
    camera.location = target + offset * max(10.0, scene["run_scale"] * 4)
    camera.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = scene["run_scale"]


def main():
    task = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
    root = Path(task["root"])
    scene = bpy.context.scene
    report = audit(scene)
    (root / "scene.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if not task["shots"]:
        return

    portrait = scene.camera
    orbit = bpy.data.objects.new("Render · gait", bpy.data.cameras.new("Orthographic"))
    orbit.data.type = "ORTHO"
    scene.collection.objects.link(orbit)
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = task["size"]
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_border = False
    r.film_transparent = True
    r.use_motion_blur = False
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15
    scene.cycles.device = "CPU"
    scene.cycles.samples = task["samples"]
    scene.cycles.seed = 0
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = task["denoise"]
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.use_adaptive_sampling = task["samples"] >= 8
    scene.cycles.use_light_tree = False
    for i, (frame, heading, name) in enumerate(task["shots"], 1):
        t0 = time.monotonic()
        scene.frame_set(frame)
        if heading is None:
            scene.camera = portrait
        else:
            running_camera(scene, heading, orbit)
            scene.camera = orbit
        scene.render.filepath = str(root / ("pending-" + name))
        bpy.ops.render.render(write_still=True)
        Path(scene.render.filepath).replace(root / name)
        print(f"shot {i}/{len(task['shots'])} {name} f{frame} {time.monotonic()-t0:.2f}s",
              flush=True)


if __name__ == "__main__":
    main()
