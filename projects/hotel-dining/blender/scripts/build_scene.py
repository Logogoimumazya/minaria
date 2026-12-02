"""Parametric 1:1 (metres) shell for the hotel dining rooms.

Run headless:  blender -b -P build_scene.py   (or: python3 build_scene.py with pip bpy)
Edit ROOMS / OPENINGS below once real measurements arrive; all values in metres.
Outputs: ../out/dining.blend and ../out/preview_top.png, ../out/preview_persp.png
"""
import math
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "out"))

# PLACEHOLDER dimensions — replace with site measurements.
ROOMS = [
    # name, x, y, width(x), depth(y), ceiling height
    ("cafeteria", 0.0, 0.0, 14.0, 9.0, 2.8),
    ("breakfast", 14.2, 0.0, 10.0, 9.0, 2.8),
    ("multipurpose", 0.0, 9.2, 24.2, 7.0, 3.2),
]
WALL_T = 0.2


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m


def box(name, x, y, z, sx, sy, sz, material):
    bpy.ops.mesh.primitive_cube_add(location=(x + sx / 2, y + sy / 2, z + sz / 2))
    o = bpy.context.object
    o.name = name
    o.scale = (sx / 2, sy / 2, sz / 2)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    return o


def room(name, x, y, w, d, h, m_floor, m_wall):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    parts = [
        box(f"{name}_floor", x, y, -0.05, w, d, 0.05, m_floor),
        box(f"{name}_wall_S", x, y, 0, w, WALL_T, h, m_wall),
        box(f"{name}_wall_N", x, y + d - WALL_T, 0, w, WALL_T, h, m_wall),
        box(f"{name}_wall_W", x, y, 0, WALL_T, d, h, m_wall),
        box(f"{name}_wall_E", x + w - WALL_T, y, 0, WALL_T, d, h, m_wall),
    ]
    for p in parts:
        for c in p.users_collection:
            c.objects.unlink(p)
        coll.objects.link(p)


def camera(name, loc, rot, ortho=None):
    cam = bpy.data.cameras.new(name)
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    else:
        cam.lens = 18
    o = bpy.data.objects.new(name, cam)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    bpy.context.scene.collection.objects.link(o)
    return o


def main():
    clear()
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    floor = mat("floor", (0.55, 0.5, 0.45), 0.4)
    wall = mat("wall", (0.85, 0.83, 0.8))
    for r in ROOMS:
        room(*r, floor, wall)

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.rotation_euler = (math.radians(40), 0, math.radians(30))
    sun.data.energy = 3
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    sc.world = world

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    os.makedirs(OUT, exist_ok=True)
    cx = max(r[1] + r[3] for r in ROOMS) / 2
    cy = max(r[2] + r[4] for r in ROOMS) / 2
    for name, loc, rot, ortho in [
        ("top", (cx, cy, 30), (0, 0, 0), 30),
        ("persp", (cx - 14, cy - 22, 18), (55, 0, -30), None),
    ]:
        sc.camera = camera(name, loc, rot, ortho)
        sc.render.filepath = os.path.join(OUT, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "dining.blend"))


main()
