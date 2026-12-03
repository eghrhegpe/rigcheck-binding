"""搬小春三动作到对称骨架，导 GLB。同芳乃流程，只是骨架名不同。"""
import bpy
import os

NEW = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\stageB_sym.blend"
OLD = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\koharu_tripo_animated.blend"
OUT_BLEND = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\koharu_sym_animated.blend"
OUT_GLB = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\koharu_sym_animated.glb"
ACTIONS = ["idle", "walk_cycle", "afraid_retarget"]

bpy.ops.wm.open_mainfile(filepath=NEW)
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "Sym_Rig" in o.name][0]
print("[move] new rig:", rig.name)

for act_name in ACTIONS:
    bpy.ops.wm.append(
        filepath=os.path.join(OLD, "Action", act_name),
        directory=os.path.join(OLD, "Action"),
        filename=act_name)
print("[move] appended:", [a.name for a in bpy.data.actions if a.name in ACTIONS])

rig.animation_data_create()
for act_name in ACTIONS:
    act = bpy.data.actions.get(act_name)
    if not act:
        print("[move] MISS", act_name)
        continue
    act.use_fake_user = True
    track = rig.animation_data.nla_tracks.new()
    track.name = act_name
    fr = act.frame_range
    strip = track.strips.new(name=act_name, start=int(fr[0]), action=act)
    strip.action_frame_start = fr[0]
    strip.action_frame_end = fr[1]
    print("[move] strip:", act_name, int(fr[0]), "->", int(fr[1]))

rig.animation_data.action = None
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 121
bpy.context.scene.render.fps = 30
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

# 只导 rig + deform mesh（排除 WGT-*）
rig_meshes = [o for o in bpy.data.objects
              if o.type == "MESH"
              and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
bpy.ops.object.select_all(action="DESELECT")
for o in [rig] + rig_meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
print("[move] exporting:", [o.name for o in rig_meshes])
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
print("[move] GLB", OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
print("MOVE_DONE")
