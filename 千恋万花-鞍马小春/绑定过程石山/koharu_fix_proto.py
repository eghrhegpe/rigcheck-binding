"""小春 90° 错位的修复原型（只写到 .work/，不碰交付件）。

诊断：交付件 koharu_sym_animated.glb 的**网格**面朝 +X、肢体沿 ±Y，
      而**骨架/权重**在「面朝 +Y、肢体沿 ±X」的帧里；
      两者还差一个反射（det=-1）。

假设：网格顶点坐标被做过「交换 x/y」的变换（= 关于平面 x=y 的反射），
      而骨架与权重留在原帧。
      修复 = 对网格顶点再施加一次同样的交换（该变换是对合的），
              网格即回到骨架帧：面朝 +Y、肢体沿 ±X、.L 在解剖左手侧。

本脚本：做变换 → 导出 .work/koharu_sym_fixed.glb → 四视图渲染 → 转骨存活性复测。
"""
import bpy, os, sys, json
import numpy as np
from mathutils import Vector

ROOT = sys.argv[sys.argv.index("--") + 1:][0]
SRC = os.path.join(ROOT, "绑定成品/koharu_sym_animated.glb")
OUT = os.path.join(ROOT, ".work/koharu_sym_fixed.glb")
SHOTS = os.path.join(ROOT, ".work/koharu_fix_shots")
os.makedirs(SHOTS, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

# ---- 1. 网格顶点交换 x/y（关于平面 x=y 的反射）----
# 诊断：交付网格相对骨架帧差一个**反射**（det=-1）：
#       网格面朝 +X、.L 权重落在 -Y 臂；骨架脚趾骨指 +Y、.L 链在 -X。
#       要同时满足「脸对上脚趾骨」与「.L 权重落回 .L 链」，
#       唯一解是 T: x↔y 交换（面 +X→+Y，-Y 臂→-X 臂）。
#       该变换是对合的，再做一次即复位。
swapped = []
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    if len(o.data.vertices) <= 100:
        continue
    co = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    co2 = co.copy()
    co2[:, 0] = co[:, 1]
    co2[:, 1] = co[:, 0]
    flat = co2.reshape(-1)
    o.data.vertices.foreach_set("co", flat)
    o.data.flip_normals()          # 反射会翻法线，必须翻回来
    o.data.update()
    swapped.append(o.name)
bpy.context.view_layer.update()
print("SWAPPED", swapped)

bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB")
print("EXPORTED", OUT)

# ---- 2. 转骨存活性复测 ----
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mesh = max((o for o in bpy.context.scene.objects
            if o.type == "MESH" and len(o.data.vertices) > 100),
           key=lambda o: len(o.data.vertices))


def world_verts():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    out = co.reshape(-1, 3).copy()
    ev.to_mesh_clear()
    return out


rest = world_verts()
print("BBOX", [round(float(x), 4) for x in rest.min(axis=0)],
      [round(float(x), 4) for x in rest.max(axis=0)])
rep = {"bbox_min": [round(float(x), 4) for x in rest.min(axis=0)],
       "bbox_max": [round(float(x), 4) for x in rest.max(axis=0)], "probes": []}

for bname, axis in (("DEF-upper_arm.L", (0, 0, 1)), ("DEF-thigh.L", (1, 0, 0))):
    pb = arm.pose.bones.get(bname)
    if pb is None:
        continue
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = tuple(np.radians(45.0) * np.array(axis))
    bpy.context.view_layer.update()
    after = world_verts()
    d = np.linalg.norm(after - rest, axis=1)
    moved = d > 0.002
    rec = {"bone": bname, "n_moved": int(moved.sum()),
           "max_move": round(float(d.max()), 4)}
    if moved.sum():
        mv = rest[moved]
        rec["moved_bbox_min"] = [round(float(x), 4) for x in mv.min(axis=0)]
        rec["moved_bbox_max"] = [round(float(x), 4) for x in mv.max(axis=0)]
    rep["probes"].append(rec)
    pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()

# ---- 3. 四视图渲染 ----
bpy.ops.object.select_all(action="DESELECT")
for o in bpy.context.scene.objects:
    o.hide_render = o.type != "MESH" or len(o.data.vertices) <= 100
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.studio_light = "studio.sl"
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.9, 0.9, 0.9)
scene.render.resolution_x = 700
scene.render.resolution_y = 700

cam_data = bpy.data.cameras.new("C")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("C", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
zmin = float(rest[:, 2].min())
zmax = float(rest[:, 2].max())
center = rest[(rest[:, 2] > zmin + 0.6 * (zmax - zmin))].mean(axis=0)
cam_data.ortho_scale = (zmax - zmin) * 1.15
bpy.context.view_layer.update()
for tag, d in (("plusY", (0, 1, 0)), ("minusY", (0, -1, 0)),
               ("plusX", (1, 0, 0)), ("minusX", (-1, 0, 0))):
    cam.location = Vector(center) + Vector(d) * 4.0
    cam.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(SHOTS, tag + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)

with open(os.path.join(ROOT, ".work/koharu_fix_probe.json"), "w", encoding="utf-8") as f:
    json.dump(rep, f, ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False))
