"""把现交付件的 5 段动作搬到新腿骨 rig 上（骨名完全一致 → action 可直接复用）。

沿用 move_anim_to_sym.py 的做法，但动作列表改成 asset.json 里登记的 5 段，
并且用 NLA track 挂（GLB 导出需要 action 在 NLA 里）。
"""
import bpy
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NEW_BLEND = argv[0]
OLD_BLEND = argv[1]
OUT_BLEND = argv[2]
OUT_GLB = argv[3]
ACTIONS = ["idle", "walk_cycle", "afraid_retarget", "agree_retarget", "angry_01_retarget"]

bpy.ops.wm.open_mainfile(filepath=NEW_BLEND)
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "RIG" in o.name][0]
print("[anim] new rig:", rig.name)

for act_name in ACTIONS:
    bpy.ops.wm.append(filepath=os.path.join(OLD_BLEND, "Action", act_name),
                      directory=os.path.join(OLD_BLEND, "Action"), filename=act_name)
print("[anim] appended:", [a.name for a in bpy.data.actions if a.name in ACTIONS])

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
    print("[anim] NLA strip:", act_name, int(fr[0]), "->", int(fr[1]))
rig.animation_data.action = None
scn.frame_start = 1
scn.frame_end = 130
scn.render.fps = 30
bpy.context.view_layer.update()

rig_meshes = [o for o in bpy.data.objects
              if o.type == "MESH"
              and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
bpy.ops.object.select_all(action="DESELECT")
for o in [rig] + rig_meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
print("[anim] exporting:", [o.name for o in rig_meshes])
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False,
)
print("[anim] GLB", OUT_GLB, os.path.getsize(OUT_GLB))
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("[anim] saved", OUT_BLEND)
