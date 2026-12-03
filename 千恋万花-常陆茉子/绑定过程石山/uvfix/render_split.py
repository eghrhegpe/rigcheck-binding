# 决定性判别：逐面按贴图采样分类，把「毛发色」面涂成亮绿、肤色面保留贴图，渲脸特写。
# 绿条纹 = 几何发丝穿插/穿透；棕色仍留 = 贴图串色落在肤色面上。
# 用法: blender -b --factory-startup -P .work/uvfix/render_split.py -- --obj x.obj --basecolor x.jpg --outdir d [--res 2000]
import bpy, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a = {}
i = 0
while i < len(argv):
    if argv[i].startswith("--"): a[argv[i][2:]] = argv[i+1]; i += 2
    else: i += 1
RES = int(a.get("res", 2000))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
try: bpy.ops.wm.obj_import(filepath=os.path.abspath(a["obj"]))
except (AttributeError, TypeError): bpy.ops.import_scene.obj(filepath=os.path.abspath(a["obj"]))

# 贴图降采样到 512 采样
tex = bpy.data.images.load(os.path.abspath(a["basecolor"]))
tex.scale(512, 512)
px = np.array(tex.pixels[:], dtype=np.float32).reshape(512, 512, 4)  # 行 0 = v=0
def sample(u, vv):
    x = min(511, max(0, int(u*512))); y = min(511, max(0, int(vv*512)))
    r, g, b = px[y, x, 0]*255, px[y, x, 1]*255, px[y, x, 2]*255
    return r, g, b

# 材质：0=贴图，1=亮绿(毛发面)
mat_tex = bpy.data.materials.new("tex"); mat_tex.use_nodes = True
nt = mat_tex.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
img = nt.nodes.new("ShaderNodeTexImage"); img.image = tex; img.image.colorspace_settings.name = "sRGB"
nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
mat_green = bpy.data.materials.new("green"); mat_green.use_nodes = True
g_nt = mat_green.node_tree; g_nt.nodes.clear()
g_out = g_nt.nodes.new("ShaderNodeOutputMaterial"); g_em = g_nt.nodes.new("ShaderNodeEmission")
g_em.inputs["Color"].default_value = (0.0, 1.0, 0.0, 1.0); g_em.inputs["Strength"].default_value = 1.0
g_nt.links.new(g_em.outputs["Emission"], g_out.inputs["Surface"])

n_hair = n_skin = 0
for ob in [o for o in sc.objects if o.type == "MESH"]:
    ob.data.materials.clear(); ob.data.materials.append(mat_tex); ob.data.materials.append(mat_green)
    me = ob.data; uvl = me.uv_layers.active
    for poly in me.polygons:
        us = [uvl.data[li].uv for li in poly.loop_indices]
        cu = sum(u.x for u in us)/len(us); cv = sum(u.y for u in us)/len(us)
        r, g, b = sample(cu, cv)
        # 毛发：暗暖棕（R 25-170, R>=G>=B, R-B>15），非亮肤
        if r < 175 and r >= g >= b and (r-b) > 15:
            poly.material_index = 1; n_hair += 1
        else:
            poly.material_index = 0; n_skin += 1
print(f"hair-face={n_hair} skin-face={n_skin}")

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
sc.render.resolution_x, sc.render.resolution_y = RES, RES
sc.render.filepath = os.path.join(outdir, "split_face.png")
bpy.ops.render.render(write_still=True)