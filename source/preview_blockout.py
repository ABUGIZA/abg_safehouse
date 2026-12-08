"""Renders a cut-away picture of the blockout (roof and near walls removed).
    blender -b --python preview_blockout.py -- <out.png>
"""
import os, sys, math
import bpy
sys.argv_backup = sys.argv
out = sys.argv[sys.argv.index("--") + 1]
sys.argv = sys.argv[:1] + ["--", "NONE", "NONE"]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_blockout.py"), encoding="utf-8").read()
src = src.rsplit("\nmain()", 1)[0]
exec(compile(src, "build_blockout.py", "exec"))
bpy.ops.wm.read_factory_settings(use_empty=True)
mats = {}
for k, c in COLOURS.items():
    m = bpy.data.materials.new(k); m.diffuse_color = (c[0] / 255, c[1] / 255, c[2] / 255, 1); mats[k] = m
for i, p in enumerate(build_parts()):
    zc = p.c[:, 2]
    if zc.min() >= L.CEIL - 0.01:            # roof / ceiling
        continue
    if p.c[:, 1].max() <= -L.HY + 0.21 and zc.max() > 0.5 and p.group != "base":   # front walls
        continue
    if p.group == "base" and zc.min() >= L.BASE_CEIL - 0.01:   # basement ceilings
        continue
    if p.group == "base" and p.c[:, 1].max() <= L.ROOM_Y0 + 0.01:   # basement front wall
        continue
    if p.group in ("ext",) and zc.max() <= 0.01 and zc.min() < -0.5:   # plinth hides basement
        continue
    me = bpy.data.meshes.new(f"p{i}")
    me.from_pydata([tuple(v) for v in p.c], [], [list(q) for q in Part.QUADS])
    ob = bpy.data.objects.new(f"p{i}", me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mats[p.colour])
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 17
co = bpy.data.objects.new("c", cam); bpy.context.scene.collection.objects.link(co)
co.location = (-9, -18, 12); 
import mathutils
d = mathutils.Vector((0, 0, -1.2)) - co.location
co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sc = bpy.context.scene; sc.camera = co
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_cavity = True; sc.display.shading.show_shadows = True
sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
sc.render.filepath = out; sc.render.film_transparent = False
bpy.ops.render.render(write_still=True)
print("PREVIEW_OK")
