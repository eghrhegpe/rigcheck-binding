# 带 4K PBR 贴图渲 4 视图 + 躯干特写，定位串色可见度
# 用法: blender -b --factory-startup -P .work/uvfix/render_tex.py -- \
#   --obj <带uv的obj> --basecolor <basecolor.jpg> --outdir <dir> [--tag 原图|fix1]
import bpy, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
a = {}
i = 0
while i < len(argv):
    if argv[i].startswith("--"):
        a[argv[i][2:]] = argv[i + 1]; i += 2
    else:
        i += 1
assert a.get("obj") and a.get("basecolor") and a.get("outdir"), "need --obj --basecolor --outdir"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def setup_materials(base_dir):
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        for slot in ob.material_slots:
            mat = slot.material
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bc = nt.nodes.new("ShaderNodeTexImage"); bc.location = (-600, 0)
            bc.image = bpy.data.images.load(os.path.join(base_dir, os.path.basename(a["basecolor"])))
            bc.image.colorspace_settings.name = "sRGB"
            nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            for prop, fn in (("Normal", "normal"), ("Roughness", "roughness"), ("Metallic", "metallic")):
                p = os.path.join(base_dir, os.path.basename(a["basecolor"]).replace("basecolor", fn))
                if os.path.exists(p):
                    node = nt.nodes.new("ShaderNodeTexImage"); node.location = (-600, -200 * len([q for q in ("n","r","m") if q == fn[0]]))
                    img = bpy.data.images.load(p)
                    if fn == "normal":
                        img.colorspace_settings.name = "Non-Color"
                    node.image = img
                    if prop == "Normal":
                        nm = nt.nodes.new("ShaderNodeNormalMap")
                        nt.links.new(node.outputs["Color"], nm.inputs["Color"])
                        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
                    else:
                        nt.links.new(node.outputs["Color"], bsdf.inputs[prop])

try:
    bpy.ops.wm.obj_import(filepath=os.path.abspath(a["obj"]))  # Blender 4.x/5.x
except (AttributeError, TypeError):
    bpy.ops.import_scene.obj(filepath=os.path.abspath(a["obj"]))  # 旧版
setup_materials(os.path.dirname(os.path.abspath(a["obj"])))

meshes = [o for o in sc.objects if o.type == "MESH"]
lo = Vector([float("inf")] * 3); hi = Vector([float("-inf")] * 3)
for ob in meshes:
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c)
        for i in range(3):
            lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
center = (lo + hi) / 2
ext = (hi - lo)
up = ext.z  # up 轴（Tripo 源 90°X 导入后 z 为身高向）

sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.eevee.taa_render_samples = 32
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.0
sc.collection.objects.link(sun)
sun.rotation_euler = (0.6, -0.3, 0.8)
world = sc.world or bpy.data.worlds.new("w"); sc.world = world
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.9, 0.92, 1.0)

outdir = os.path.abspath(a["outdir"]); os.makedirs(outdir, exist_ok=True)
tag = a.get("tag", "tex")

def render(name, cam_loc, ortho, res, look=None):
    sc.render.resolution_x, sc.render.resolution_y = res
    cd = bpy.data.cameras.new(name); cd.type = "ORTHO"; cd.ortho_scale = ortho
    cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
    cam.location = Vector(cam_loc)
    fwd = ((Vector(look) if look else center) - Vector(cam_loc)).normalized()
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = os.path.join(outdir, f"{tag}_{name}.png")
    bpy.ops.render.render(write_still=True)

F, B, L = (center.x + 1.5 * ext.z, center.y, center.z * 0.7), (center.x - 1.5 * ext.z, center.y, center.z * 0.7), (center.x, center.y - 1.5 * ext.z, center.z * 0.7)
render("front", F, ext.z * 1.15, (700, 900))
render("back", B, ext.z * 1.15, (700, 900))
render("left", L, ext.z * 1.15, (700, 900))
# 躯干特写（串色高发区：腿侧/腰胯）—— look-at 盯躯干中心
cz = (lo.z + hi.z) * 0.35
render("torso", (center.x + ext.z, center.y, cz), ext.z * 0.42, (700, 560), look=(center.x, center.y, cz))
# 脸部特写（串色高发区：五官，uv-layout 顶部小发岛区对应）—— look-at 盯头中心
hz = (lo.z + hi.z) * 0.86
render("face", (center.x + ext.z * 1.4, center.y, hz), ext.z * 0.18, (2000, 2000), look=(center.x, center.y, hz))
print("done:", outdir)
