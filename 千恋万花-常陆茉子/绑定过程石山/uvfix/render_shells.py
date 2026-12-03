# 按 3D 连通壳（共享顶点）随机上色渲脸：判别脸部棕纹是「独立发丝壳穿插」(多色条)
# 还是「同一皮肤壳上的贴图」(整脸单色)。用法同其他渲染脚本。
import bpy, os, sys, random
import numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a = {}
i = 0
while i < len(argv):
    if argv[i].startswith("--"): a[argv[i][2:]] = argv[i+1]; i += 2
    else: i += 1
try: bpy.ops.wm.obj_import(filepath=os.path.abspath(a["obj"]))
except (AttributeError, TypeError): bpy.ops.import_scene.obj(filepath=os.path.abspath(a["obj"]))

random.seed(7)
for ob in [o for o in sc.objects if o.type == "MESH"]:
    me = ob.data
    # 顶点连通并查集
    parent = list(range(len(me.vertices)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry: parent[rx] = ry
    for e in me.edges:
        union(e.vertices[0], e.vertices[1])
    comp = {}
    colors = []
    for poly in me.polygons:
        r = find(poly.vertices[0])
        if r not in comp:
            comp[r] = len(colors)
            colors.append((random.random()*0.8+0.2, random.random()*0.8+0.2, random.random()*0.8+0.2, 1))
    print(f"mesh {ob.name}: shells={len(comp)}")
    me.materials.clear()
    for c in colors:
        m = bpy.data.materials.new("s"); m.use_nodes = True
        m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = c
        me.materials.append(m)
    for poly in me.polygons:
        poly.material_index = comp[find(poly.vertices[0])]

meshes = [o for o in sc.objects if o.type == "MESH"]
lo = Vector([float("inf")]*3); hi = Vector([float("-inf")]*3)
for ob in meshes:
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c)
        for k in range(3):
            lo[k] = min(lo[k], w[k]); hi[k] = max(hi[k], w[k])
center = (lo+hi)/2; ext = hi-lo
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_percentage = 100
sc.render.film_transparent = True; sc.eevee.taa_render_samples = 16
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.0
sc.collection.objects.link(sun); sun.rotation_euler = (0.6, -0.3, 0.8)
world = sc.world or bpy.data.worlds.new("w"); sc.world = world
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.9, 0.92, 1.0)
outdir = os.path.abspath(a.get("outdir", ".")); os.makedirs(outdir, exist_ok=True)
hz = (lo.z+hi.z)*0.86
cd = bpy.data.cameras.new("face"); cd.type = "ORTHO"; cd.ortho_scale = ext.z*0.18
cam = bpy.data.objects.new("face", cd); sc.collection.objects.link(cam)
cam.location = Vector((center.x+ext.z*1.4, center.y, hz))
fwd = (Vector((center.x, center.y, hz)) - cam.location).normalized()
cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 1200, 1200
sc.render.filepath = os.path.join(outdir, "shells_face.png")
bpy.ops.render.render(write_still=True)