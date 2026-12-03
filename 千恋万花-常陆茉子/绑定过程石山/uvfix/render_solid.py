# 纯色材质渲脸部特写：判别脸上的棕纹是贴图串色还是几何（发丝穿透/穿插）
# 用法: blender -b --factory-startup -P .work/uvfix/render_solid.py -- --obj x.obj --outdir d
import bpy, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a = {}
i = 0
while i < len(argv):
    if argv[i].startswith("--"): a[argv[i][2:]] = argv[i+1]; i += 2
    else: i += 1
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
try: bpy.ops.wm.obj_import(filepath=os.path.abspath(a["obj"]))
except (AttributeError, TypeError): bpy.ops.import_scene.obj(filepath=os.path.abspath(a["obj"]))
# 全部换成同一哑光肤色
mat = bpy.data.materials.new("flat"); mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.85, 0.72, 0.62, 1.0)
bsdf.inputs["Roughness"].default_value = 0.6
for ob in sc.objects:
    if ob.type == "MESH":
        ob.data.materials.clear(); ob.data.materials.append(mat)
meshes = [o for o in sc.objects if o.type == "MESH"]
lo = Vector([float("inf")]*3); hi = Vector([float("-inf")]*3)
for ob in meshes:
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c)
        for k in range(3):
            lo[k] = min(lo[k], w[k]); hi[k] = max(hi[k], w[k])
center = (lo+hi)/2; ext = hi-lo
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_percentage = 100
sc.render.film_transparent = True; sc.eevee.taa_render_samples = 32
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
sc.render.resolution_x, sc.render.resolution_y = 800, 800
sc.render.filepath = os.path.join(outdir, "solid_face.png")
bpy.ops.render.render(write_still=True)