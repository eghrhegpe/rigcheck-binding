"""FBX -> OBJ 转换（用于白模等价性对照，不改归档原件）

用法:
  blender -b --factory-startup -P fbx_to_obj.py -- <in.fbx> <out.obj>

只做一件事：导入 FBX 的全部 MESH，导出为单个 OBJ。导出时保留四边面
（不三角化），关闭 UV/法线/材质写作，确保拿到的是「纯白模几何」。
"""
import bpy
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    raise SystemExit("need <in.fbx> <out.obj>")
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
print("IMPORT meshes=%d polys=%d verts=%d" % (
    len(meshes),
    sum(len(m.data.polygons) for m in meshes),
    sum(len(m.data.vertices) for m in meshes)))

os.makedirs(os.path.dirname(dst), exist_ok=True)
bpy.ops.wm.obj_export(
    filepath=dst,
    export_selected_objects=False,
    export_uv=False,
    export_normals=False,
    export_materials=False,
    export_triangulated_mesh=False,   # 保留四边面，与原 OBJ 同口径
    apply_modifiers=False,
    global_scale=1.0,
    forward_axis="NEGATIVE_Z",        # Blender -> OBJ 标准轴，抵消 FBX 导入轴变换
    up_axis="Y",
)
print("EXPORT", dst, os.path.getsize(dst))
