"""茉子版：查 walk_cycle 关键骨 rotation 轨道逐帧变化幅度"""
import json, struct, sys, math
P = sys.argv[sys.argv.index("--") + 1]
data = open(P,"rb").read()
jl = struct.unpack_from("<I",data,12)[0]
g = json.loads(data[20:20+jl]); bin_off = 20+8+jl
def acc(idx):
    a=g["accessors"][idx]; bv=g["bufferViews"][a["bufferView"]]
    st=bin_off+bv.get("byteOffset",0)+a.get("byteOffset",0)
    fmt={5126:"f",5125:"I",5123:"H",5121:"B"}[a["componentType"]]
    nc={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
    v=struct.unpack_from(f"<{a['count']*nc}{fmt}",data,st)
    return [list(v[i*nc:(i+1)*nc]) for i in range(a["count"])]
def ang(q): return math.degrees(2*math.acos(min(1.0,abs(q[3]))))
want = {"DEF-thigh.L","DEF-thigh.R","DEF-shin.L","DEF-upper_arm.L","DEF-spine"}
for an in g["animations"]:
    print(f"anim '{an['name']}':")
    for ch in an["channels"]:
        if ch["target"]["path"]!="rotation": continue
        node=g["nodes"][ch["target"]["node"]]["name"]
        if node not in want: continue
        out=acc(an["samplers"][ch["sampler"]]["output"])
        angs=[ang(q) for q in out]
        span=max(angs)-min(angs)
        print(f"  {node:16s} keys={len(out)} min={min(angs):6.1f} max={max(angs):6.1f} span={span:6.1f}deg {'ANIMATED' if span>5 else 'CONSTANT'}")
