"""1) 从 贴图.glb 抠内嵌纹理 2) blend 里按材质名回接 BaseColor 3) 删 Tripo 源动作 4) 重导 GLB"""
import bpy, sys, json, struct, os
ARGS = sys.argv[sys.argv.index("--") + 1:]
SRCGLB, BLEND, OUTGLB = ARGS[0], ARGS[1], ARGS[2]
TEXDIR = ARGS[3]

with open(SRCGLB, "rb") as f: data = f.read()
clen, _ = struct.unpack_from("<II", data, 12)
js = json.loads(data[20:20 + clen])
off = 20 + clen; binb = b""
while off < len(data):
    l, t = struct.unpack_from("<II", data, off); off += 8
    if t == 0x004E4942: binb = data[off:off + l]
    off += l
os.makedirs(TEXDIR, exist_ok=True)
matimg = {}
for mi, m in enumerate(js.get("materials", [])):
    bt = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
    if bt is None: continue
    src = js["textures"][bt["index"]]["source"]
    im = js["images"][src]
    bv = js["bufferViews"][im.get("bufferView", 0)]
    blob = binb[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv.get("byteLength", 0)]
    ext = ".png" if blob[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg"
    mname = m.get("name", f"mat{mi}")
    fp = os.path.join(TEXDIR, mname + ext)
    with open(fp, "wb") as g: g.write(blob)
    matimg[mname] = fp
print("TEX|extracted", len(matimg))

bpy.ops.wm.open_mainfile(filepath=BLEND)
mesh = bpy.data.objects["LianBody"]
n_ok = 0
for slot in mesh.material_slots:
    mt = slot.material
    if mt and mt.name in matimg:
        mt.use_nodes = True
        nt = mt.node_tree
        img = bpy.data.images.load(matimg[mt.name], check_existing=True)
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf: nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        n_ok += 1
print("TEX|linked", n_ok, "/", len(mesh.material_slots))
# 删 Tripo 源动作 (无 _retarget 后缀)
for a in [a for a in bpy.data.actions if not a.name.endswith("_retarget")]:
    bpy.data.actions.remove(a)
print("ACT|kept", [a.name for a in bpy.data.actions])
rig = bpy.data.objects["Lian_Rig"]
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUTGLB, export_format="GLB", use_selection=True,
                          export_def_bones=True, export_apply=False, export_skins=True,
                          export_yup=True, export_animation_mode="ACTIONS")
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("EXPORTED", OUTGLB)
print("SAVED", BLEND)
