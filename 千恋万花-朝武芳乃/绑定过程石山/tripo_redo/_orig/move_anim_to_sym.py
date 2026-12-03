"""把旧 fangnai_tripo_animated 的三个动作（idle/walk_cycle/afraid_retarget）
搬到修好的对称骨架 stageB_sym，导出 GLB + 存 blend。
DEF 骨名两版完全一致（73 个，0 差异），故 action 可直接复用，无需真 retarget。
"""
import bpy
import os

NEW_BLEND = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\stageB_sym.blend"
OLD_BLEND = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\绑定成品\fangnai_tripo_animated.blend"
OUT_BLEND = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\fangnai_sym_animated.blend"
OUT_GLB = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\fangnai_sym_animated.glb"

ACTIONS = ["idle", "walk_cycle", "afraid_retarget"]
CYC = {"idle": 120, "walk_cycle": 60, "afraid_retarget": 63}

bpy.ops.wm.open_mainfile(filepath=NEW_BLEND)
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "Sym" in o.name][0]
print("[anim] new rig:", rig.name)

# append 旧动作（跨文件）
for act_name in ACTIONS:
    bpy.ops.wm.append(
        filepath=os.path.join(OLD_BLEND, "Action", act_name),
        directory=os.path.join(OLD_BLEND, "Action"),
        filename=act_name,
    )
print("[anim] appended:", [a.name for a in bpy.data.actions if a.name in ACTIONS])

# 挂 NLA
rig.animation_data_create()
scn = bpy.context.scene
for act_name in ACTIONS:
    act = bpy.data.actions.get(act_name)
    if not act:
        print("[anim] MISS action", act_name)
        continue
    act.use_fake_user = True
    track = rig.animation_data.nla_tracks.new()
    track.name = act_name
    fr = act.frame_range
    strip = track.strips.new(name=act_name, start=int(fr[0]), action=act)
    strip.action_frame_start = fr[0]
    strip.action_frame_end = fr[1]
    print("[anim] NLA strip:", act_name, "frames", int(fr[0]), "->", int(fr[1]))

rig.animation_data.action = None
scn.frame_start = 1
scn.frame_end = max(CYC.values()) + 1
scn.render.fps = 30
bpy.context.view_layer.update()

# 导出 GLB（只导 rig + 它 deform 的 mesh；排除 rigify 的 WGT-* 控制网格，
# 它们不在 ViewLayer 会报 cannot be selected）
rig_meshes = [o for o in bpy.data.objects
              if o.type == "MESH"
              and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
bpy.ops.object.select_all(action="DESELECT")
for o in [rig] + rig_meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
print("[anim] exporting rig + meshes:", [o.name for o in rig_meshes])
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False,
)
print("[anim] GLB", OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
print("ANIM_MOVED")
