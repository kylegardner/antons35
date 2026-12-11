"""Render the X-Plane menu icons from the exported OBJ8 itself.

Run headless from the repo root, after export_xplane_obj.py:
    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
        --python tools/make_xplane_icon.py

Reads model/xplane/antons35.obj back in (X-Plane axes -> Blender), textures it
with the palette, and writes model/xplane/Antons35_icon11.png (800x450) and
Antons35_icon11_thumb.png (174x107), the sizes Laminar's own aircraft use.
Because it draws the exported file, the icon also checks the export: geometry,
axes and palette mapping are what X-Plane will load. Static pose (no animation).
"""

import math
import os

import bpy
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "model", "xplane")


def read_obj8(path):
    verts, idx, tris = [], [], []
    hidden_depth = []          # skip the prop disc (only shown when spinning)
    in_disc = False
    for line in open(path):
        w = line.split()
        if not w:
            continue
        if w[0] == "VT":
            verts.append([float(x) for x in w[1:9]])
        elif w[0] == "IDX10":
            idx += [int(x) for x in w[1:]]
        elif w[0] == "IDX":
            idx.append(int(w[1]))
        elif w[0] == "ANIM_show":
            in_disc = True
        elif w[0] == "ANIM_end":
            in_disc = False
        elif w[0] == "TRIS" and not in_disc:
            o, n = int(w[1]), int(w[2])
            tris += [tuple(idx[o + i:o + i + 3]) for i in range(0, n, 3)]
    return verts, tris


def build_mesh(verts, tris):
    # X-Plane (x, y up, z aft) -> Blender (x, y fwd, z up); restore Blender winding
    co = [(v[0], -v[2], v[1]) for v in verts]
    faces = [tuple(reversed(t)) for t in tris]
    me = bpy.data.meshes.new("Antons35_xp")
    me.from_pydata(co, [], faces)
    uvl = me.uv_layers.new()
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            v = verts[me.loops[li].vertex_index]
            uvl.data[li].uv = (v[6], v[7])
    me.normals_split_custom_set_from_vertices([(v[3], -v[5], v[4]) for v in verts])
    obj = bpy.data.objects.new("Antons35_xp", me)
    bpy.context.scene.collection.objects.link(obj)

    mat = bpy.data.materials.new("palette")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(SRC, "antons35_palette.png"))
    tex.interpolation = "Closest"
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.4
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(mat)
    return obj


def scene_setup():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 96
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    sky = nt.nodes.new("ShaderNodeTexGradient")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapn = nt.nodes.new("ShaderNodeMapping")
    mapn.inputs["Rotation"].default_value = (0, math.radians(-90), 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.70, 0.80, 0.92, 1)
    ramp.color_ramp.elements[1].color = (0.22, 0.42, 0.75, 1)
    nt.links.new(coord.outputs["Generated"], mapn.inputs["Vector"])
    nt.links.new(mapn.outputs["Vector"], sky.inputs["Vector"])
    nt.links.new(sky.outputs["Fac"], ramp.inputs["Fac"])
    bg = nt.nodes["Background"]
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0

    # grass ground with the aircraft's shadow
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -0.275))
    g = bpy.context.object
    gm = bpy.data.materials.new("grass")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.22, 0.07, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    g.data.materials.append(gm)

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.0
    sun.angle = math.radians(3)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(35), math.radians(10), math.radians(-40))
    sc.collection.objects.link(so)

    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 50
    cam.location = (-3.0, 2.1, 0.50)
    target = Vector((-0.10, -0.40, 0.05))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    return sc


def render(sc, w, h, out, scale=1.0):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.camera.data.sensor_fit = "HORIZONTAL"
    sc.camera.data.lens = 50 * scale
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("wrote", out)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    verts, tris = read_obj8(os.path.join(SRC, "antons35.obj"))
    build_mesh(verts, tris)
    sc = scene_setup()
    render(sc, 800, 450, os.path.join(SRC, "Antons35_icon11.png"), 0.68)
    # thumb is a little taller (174x107): zoom out slightly so nothing is cut
    render(sc, 174, 107, os.path.join(SRC, "Antons35_icon11_thumb.png"), 0.64)


main()
