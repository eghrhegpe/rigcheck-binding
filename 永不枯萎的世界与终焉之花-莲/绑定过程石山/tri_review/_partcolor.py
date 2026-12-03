import bpy, os, sys, json, numpy as np
from mathutils import Vector

def argv():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a = argv()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(a[0]))
meshes=[o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]
info=[]
for ob in meshes:
    bb=[ob.matrix_world @ Vector(v) for v in ob.bound_box]
    lo=[round(min(p[i] for p in bb),4) for i in range(3)]
    hi=[round(max(p[i] for p in bb),4) for i in range(3)]
    ctr=[round((lo[i]+hi[i])/2,4) for i in range(3)]
    # avg color of this part's texture
    avg=[0,0,0]; n=0
    try:
        m=ob.data.materials[0]
        if m and m.use_nodes:
            bsdf=m.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                t=bsdf.inputs.get("Base Color")
                if t and t.links and t.links[0].from_node.type=="TEX_IMAGE":
                    img=t.links[0].from_node.image
                    px=np.array(img.pixels[:]).reshape(-1,4)
                    step=max(1,len(px)//4000)
                    samp=px[::step]
                    avg=[round(float(samp[:,i].mean()),3) for i in range(3)]
                    n=len(samp)
                    info.append(dict(name=ob.name, lo=lo, hi=hi, ctr=ctr, avg=avg, size=[img.size[0],img.size[1]]))
                    continue
    except Exception as e:
        pass
    info.append(dict(name=ob.name, lo=lo, hi=hi, ctr=ctr, avg=None, size=None))
print("JSON_START"); print(json.dumps(info, ensure_ascii=False)); print("JSON_END")
