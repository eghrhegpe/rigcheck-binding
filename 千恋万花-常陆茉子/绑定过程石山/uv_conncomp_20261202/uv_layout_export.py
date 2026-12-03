"""Export UV layout PNG for an OBJ (Blender 5.2)."""
import bpy, sys
from pathlib import Path
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = argv[argv.index("--src") + 1]
out = argv[argv.index("--out") + 1]
sys.path.insert(0, r"D:\GameDev\assets-3d-model\_rigcheck")
import riglib
meshes, _, _ = riglib.import_model(src)
meshes = [o for o in meshes if o.type == "MESH"]
ob = meshes[0]
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.export_layout(filepath=str(Path(out).resolve()), export_all=True, mode="PNG", size=(2048, 2048), opacity=0.15)
bpy.ops.object.mode_set(mode="OBJECT")
print("layout saved", out)
