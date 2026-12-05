import bpy, sys, os
argv=sys.argv[sys.argv.index("--")+1:]
blend, out, key, val = argv[0], argv[1], argv[2], float(argv[3])
bpy.ops.wm.open_mainfile(filepath=blend)
sc=bpy.context.scene
sc.render.engine="BLENDER_EEVEE"; sc.render.resolution_x=640; sc.render.resolution_y=640
sc.view_settings.view_transform="Standard"
w = bpy.data.worlds[0] if bpy.data.worlds else bpy.data.worlds.new("W")
sc.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.66,0.66,0.68,1)
w.node_tree.nodes["Background"].inputs[1].default_value=1.3
camd=bpy.data.cameras.new("C"); cam=bpy.data.objects.new("C",camd); sc.collection.objects.link(cam); sc.camera=cam
camd.type="ORTHO"; camd.ortho_scale=0.30
t=bpy.data.objects.new("T",None); sc.collection.objects.link(t); t.location=(0,0,0.90)
c=cam.constraints.new("TRACK_TO"); c.target=t; c.track_axis="TRACK_NEGATIVE_Z"; c.up_axis="UP_Y"
cam.location=(0,-1.2,0.90)
for o in sc.objects:
    if o.type=="MESH" and o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks: kb.value = val if kb.name==key else 0.0
bpy.context.view_layer.update()
sc.render.filepath=out; bpy.ops.render.render(write_still=True)
print("ONE_OK")
