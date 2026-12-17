"""Photograph the neutral model from both sides without changing the saved camera."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def geometry():
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in bpy.context.scene.objects:
        if obj.hide_render or obj.type not in {"MESH", "CURVE", "CURVES"}:
            continue
        # Use the bounds after posing. Include the evaluated hair and clothing.
        model = obj.evaluated_get(graph)
        for corner in model.bound_box:
            points.append(model.matrix_world @ Vector(corner))
    return np.array(points)


def studio(folder, angles):
    scene = bpy.context.scene
    scene.frame_set(521)
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = 768, 832
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.film_transparent = True
    r.use_persistent_data = True
    r.use_motion_blur = False
    r.use_border = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 7
    scene.cycles.use_denoising = True
    scene.cycles.use_animated_seed = False
    scene.cycles.use_light_tree = False
    scene.cycles.seed = 0

    points = geometry()
    target = Vector((points.min(axis=0) + points.max(axis=0)) / 2)
    span = np.ptp(points, axis=0)
    scale = 1.09 * max(span[2], math.hypot(*span[:2]) * 832 / 768)
    camera = bpy.data.objects.new("Model views", bpy.data.cameras.new("Studio"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    scene.camera = camera
    for angle in angles:
        yaw = math.radians(angle)
        camera.location = target + Vector((math.sin(yaw), -math.cos(yaw), .034)) * 3 * scale
        camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
        r.filepath = str(folder / f"{angle:03}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    dest, *degrees = sys.argv[sys.argv.index("--") + 1:]
    studio(Path(dest), list(map(int, degrees)))
